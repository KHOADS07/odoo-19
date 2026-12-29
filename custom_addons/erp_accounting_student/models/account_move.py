import hashlib
import json
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import float_compare
from odoo import _, api, fields, models

class AccountMove(models.Model):
    _inherit = "account.move"

    x_review_state = fields.Selection(
        selection=[
            ("draft", "Nháp"),
            ("submitted", "Chờ duyệt"),
            ("approved", "Đã duyệt & Ghi sổ"),
            ("rejected", "Từ chối duyệt"),
        ],
        string="Trạng thái duyệt",
        default="draft",
        copy=False,
        tracking=True,
    )
    x_snapshot_version = fields.Integer(
        string="Phiên bản snapshot",
        default=1,
        copy=False,
        tracking=True,
    )
    x_adjustment_origin_id = fields.Many2one(
        comodel_name="account.move",
        string="Bút toán gốc",
        readonly=True,
        copy=False,
        ondelete="restrict",
    )
    x_approved_by = fields.Many2one(
        comodel_name="res.users",
        string="Người phê duyệt",
        readonly=True,
        copy=False,
        tracking=True,
    )

    review_snapshot_hash = fields.Char(copy=False, index=True)
    review_snapshot_data = fields.Text(copy=False)
    approval_idempotency_key = fields.Char(copy=False, index=True)
    review_hold_reason = fields.Char(copy=False)

    adjustment_move_ids = fields.One2many(
        comodel_name="account.move",
        inverse_name="x_adjustment_origin_id",
        string="Bút toán điều chỉnh",
    )

    _sql_constraints = [
        (
            "uniq_approval_idempotency_key",
            "unique(approval_idempotency_key)",
            "Khóa chống duyệt trùng đã tồn tại cho bút toán này.",
        ),
    ]

    _WORKFLOW_PROTECTED_FIELDS = {
        "x_review_state",
        "x_snapshot_version",
        "x_approved_by",
        "review_snapshot_hash",
        "review_snapshot_data",
        "approval_idempotency_key",
        "review_hold_reason",
        "x_adjustment_origin_id",
    }

    def _is_accounting_staff(self):
        return self.env.user.has_group(
            "erp_accounting_student.group_accounting_staff"
        )

    def _is_accounting_manager(self):
        return self.env.user.has_group(
            "erp_accounting_student.group_accounting_manager"
        )

    def _check_is_accounting_staff(self):
        if not self.env.user.has_group(
            "erp_accounting_student.group_accounting_staff"
        ):
            raise AccessError(_("Bạn không có quyền thực hiện chức năng này."))

    def _check_is_accounting_manager(self):
        if not self.env.user.has_group(
            "erp_accounting_student.group_accounting_manager"
        ):
            raise AccessError(_("Chỉ Kế toán trưởng mới được thực hiện chức năng này."))


    def _build_snapshot(self):
        self.ensure_one()
        currency = self.currency_id or self.company_id.currency_id
        lines = sorted(
            [
                {
                    "account_id": line.account_id.id,
                    "partner_id": line.partner_id.id,
                    "debit": currency.round(line.debit),
                    "credit": currency.round(line.credit),
                    "name": line.name or "",
                }
                for line in self.line_ids
            ],
            key=lambda x: (x["account_id"], x["debit"], x["credit"], x["name"]),
        )
        payload = {
            "company_id": self.company_id.id,
            "journal_id": self.journal_id.id,
            "currency_id": currency.id,
            "date": str(self.date or ""),
            "lines": lines,
        }
        raw = json.dumps(payload, sort_keys=True)
        digest = hashlib.sha256(raw.encode("utf-8")).hexdigest()
        return raw, digest

    def _check_balanced_server(self):
        for move in self:
            currency = move.currency_id or move.company_id.currency_id
            rounding = currency.rounding
            total_debit = sum(currency.round(line.debit) for line in move.line_ids)
            total_credit = sum(currency.round(line.credit) for line in move.line_ids)
            if float_compare(total_debit, total_credit, precision_rounding=rounding) != 0:
                diff = currency.round(total_debit - total_credit)
                raise ValidationError(
                    _(
                        "Bút toán không cân đối Nợ/Có (Nợ: %(debit)s, Có: %(credit)s, lệch: %(diff)s)."
                    )
                    % {"debit": total_debit, "credit": total_credit, "diff": diff}
                )

    def _check_period_open(self):
        for move in self:
            if not move.date:
                raise ValidationError(_("Vui lòng nhập ngày hạch toán."))
            company = move.company_id
            lock_dates = [
                dt
                for dt in (
                    getattr(company, "fiscalyear_lock_date", False),
                    getattr(company, "tax_lock_date", False),
                    getattr(company, "hard_lock_date", False),
                )
                if dt
            ]
            if any(move.date <= dt for dt in lock_dates):
                raise UserError(_("Kỳ kế toán đã khóa; bút toán được giữ chờ xử lý."))

    def action_submit_review(self):
        self._check_is_accounting_staff()
        for move in self:
            if move.state != "draft" or move.x_review_state not in ("draft", "rejected"):
                raise UserError(_("Chỉ có thể gửi duyệt bút toán nháp hoặc bị từ chối."))
            move._check_period_open()
            move._check_balanced_server()
            raw, digest = move._build_snapshot()
            next_version = (
                move.x_snapshot_version + 1
                if move.review_snapshot_hash
                else max(move.x_snapshot_version, 1)
            )
            move._workflow_write(
                {
                    "x_review_state": "submitted",
                    "x_snapshot_version": next_version,
                    "review_snapshot_data": raw,
                    "review_snapshot_hash": digest,
                    "review_hold_reason": False,
                }
            )

    def action_approve_and_post(self):
        self._check_is_accounting_manager()
        for move in self:
            self.env.cr.execute(
                "SELECT id FROM account_move WHERE id = %s FOR UPDATE",
                (move.id,),
            )
            if move.state == "posted" and move.x_review_state == "approved":
                continue
            if move.x_review_state != "submitted":
                raise UserError(_("Bút toán phải ở trạng thái Chờ duyệt trước khi ghi sổ."))
            if move.create_uid == self.env.user:
                raise UserError(_("Người lập chứng từ không được tự phê duyệt."))

            raw, digest = move._build_snapshot()
            if move.review_snapshot_hash and digest != move.review_snapshot_hash:
                raise UserError(
                    _("Dữ liệu đã thay đổi sau khi gửi duyệt; cần gửi duyệt lại.")
                )

            move._check_period_open()
            move._check_balanced_server()

            idem_key = f"move:{move.id}:v{move.x_snapshot_version}:{digest[:16]}"
            if move.approval_idempotency_key == idem_key and move.state == "posted":
                continue

            super(AccountMove, move).action_post()
            move._workflow_write(
                {
                    "x_review_state": "approved",
                    "x_approved_by": self.env.user.id,
                    "approval_idempotency_key": idem_key,
                    "review_hold_reason": False,
                }
            )

    def action_reject_review(self):
        self._check_is_accounting_manager()
        for move in self:
            if move.state == "posted":
                raise UserError(_("Không thể từ chối bút toán đã ghi sổ."))
            if move.x_review_state != "submitted":
                raise UserError(_("Chỉ có thể từ chối bút toán đang Chờ duyệt."))
            move._workflow_write(
                {
                    "x_review_state": "rejected",
                    "x_approved_by": False,
                }
            )

    def action_reopen_draft(self):
        is_manager = self.env.user.has_group(
            "erp_accounting_student.group_accounting_manager"
        )

        is_staff = self.env.user.has_group(
            "erp_accounting_student.group_accounting_staff"
        )

        if not is_manager and not is_staff:
            raise AccessError(_("Bạn không có quyền mở lại chứng từ."))
        
        for move in self:
            if not is_manager and move.create_uid != self.env.user:
                raise AccessError(_("Bạn chỉ được mở lại chứng từ do mình tạo."))
            if move.state == "posted":
                raise UserError(_("Không thể đưa bút toán đã ghi sổ về Nháp."))
            if move.x_review_state != "rejected":
                raise UserError(_("Chỉ có thể chuyển về Nháp từ trạng thái Từ chối duyệt."))
            move._workflow_write({"x_review_state": "draft"})

    def action_create_adjustment_entry(self):
        self._check_is_accounting_staff()
        self.ensure_one()
        if self.state != "posted":
            raise UserError(_("Chỉ có thể tạo bút toán điều chỉnh cho bút toán đã ghi sổ."))
        adj_lines = [
            (
                0,
                0,
                {
                    "account_id": line.account_id.id,
                    "partner_id": line.partner_id.id,
                    "name": _("Điều chỉnh: %s") % (line.name or self.name or ""),
                    "debit": line.credit,
                    "credit": line.debit,
                },
            )
            for line in self.line_ids
        ]
        adj_move = self._workflow_create(
            {
                "move_type": self.move_type,
                "journal_id": self.journal_id.id,
                "date": fields.Date.context_today(self),
                "ref": _("Điều chỉnh cho %s") % (self.name or ""),
                "x_adjustment_origin_id": self.id,
                "x_review_state": "draft",
                "line_ids": adj_lines,
            }
        )
        return {
            "type": "ir.actions.act_window",
            "res_model": "account.move",
            "res_id": adj_move.id,
            "view_mode": "form",
        }

    def write(self, vals):
        if not self.env.context.get("skip_workflow_guard"):
            forbidden_fields = self._WORKFLOW_PROTECTED_FIELDS.intersection(
                vals.keys()
            )

            if forbidden_fields:
                raise AccessError(
                    _("Không được phép trực tiếp thay đổi các trường quản lý workflow.")
                )

        protected = {
            "line_ids",
            "move_type",
            "journal_id",
            "date",
            "currency_id",
            "partner_id",
        }

        for move in self:
            if move.state == "posted" and protected.intersection(vals.keys()):
                raise UserError(
                    _(
                        "Không thể sửa trực tiếp bút toán đã ghi sổ; "
                        "hãy tạo bút toán điều chỉnh."
                    )
                )

        return super().write(vals)

    def unlink(self):
        for move in self:
            if move.state == "posted" or move.x_review_state in ("submitted", "approved"):
                raise UserError(
                    _("Không thể xóa bút toán đã ghi sổ hoặc đang trong luồng duyệt.")
                )
        return super().unlink()


    _WORKFLOW_DEFAULT_VALUES = {
        "x_review_state": "draft",
        "x_snapshot_version": 1,
        "x_approved_by": False,
        "review_snapshot_hash": False,
        "review_snapshot_data": False,
        "approval_idempotency_key": False,
        "review_hold_reason": False,
        "x_adjustment_origin_id": False,
    }

    def _workflow_write(self, vals):
        """Chỉ dùng nội bộ trong các nghiệp vụ workflow."""
        return super(AccountMove, self.with_context(skip_workflow_guard=True)).write(vals)

    @api.model
    def _workflow_create(self, vals):
        """Tạo chứng từ với dữ liệu workflow do backend kiểm soát."""
        return super(AccountMove, self.with_context(skip_workflow_guard=True)).create(vals)

    @api.model_create_multi
    def create(self, vals_list):
        if not self.env.context.get("skip_workflow_guard"):
            for vals in vals_list:
                for field_name in list(vals.keys()):
                    if field_name in self._WORKFLOW_PROTECTED_FIELDS:
                        # Cho phép Web UI gửi kèm giá trị mặc định ban đầu khi tạo nháp
                        if vals[field_name] == self._WORKFLOW_DEFAULT_VALUES.get(field_name):
                            vals.pop(field_name)
                        else:
                            raise AccessError(
                                _("Không được phép tự thiết lập các trường quản lý workflow.")
                            )

        return super().create(vals_list)