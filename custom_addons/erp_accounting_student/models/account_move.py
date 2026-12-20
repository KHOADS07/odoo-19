import hashlib
import json
from odoo import _, fields, models
from odoo.exceptions import UserError, ValidationError
from odoo.tools import float_compare


class AccountMove(models.Model):
    _inherit = "account.move"

    review_state = fields.Selection(
        selection=[
            ("draft", "Nháp"),
            ("submitted", "Chờ duyệt"),
            ("approved", "Đã duyệt & Ghi sổ"),
        ],
        string="Trạng thái duyệt",
        default="draft",
        copy=False,
        tracking=True,
    )
    review_version = fields.Integer(default=1, copy=False)
    review_snapshot_hash = fields.Char(copy=False, index=True)
    review_snapshot_data = fields.Text(copy=False)
    approval_idempotency_key = fields.Char(copy=False, index=True)
    review_hold_reason = fields.Char(copy=False)

    adjustment_origin_move_id = fields.Many2one(
        comodel_name="account.move",
        string="Bút toán gốc",
        readonly=True,
        copy=False,
        ondelete="restrict",
    )
    adjustment_move_ids = fields.One2many(
        comodel_name="account.move",
        inverse_name="adjustment_origin_move_id",
        string="Bút toán điều chỉnh",
    )

    _sql_constraints = [
        (
            "uniq_approval_idempotency_key",
            "unique(approval_idempotency_key)",
            "Khóa chống duyệt trùng đã tồn tại cho bút toán này.",
        ),
    ]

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
                move.sudo().write({"review_hold_reason": _("Kỳ kế toán đã khóa tại thời điểm xử lý.")})
                raise UserError(_("Kỳ kế toán đã khóa; bút toán được giữ chờ xử lý."))

    def action_submit_review(self):
        for move in self:
            if move.state != "draft" or move.review_state != "draft":
                raise UserError(_("Chỉ có thể gửi duyệt bút toán nháp chưa gửi."))
            move._check_period_open()
            move._check_balanced_server()
            raw, digest = move._build_snapshot()
            move.write(
                {
                    "review_state": "submitted",
                    "review_version": move.review_version + 1,
                    "review_snapshot_data": raw,
                    "review_snapshot_hash": digest,
                    "review_hold_reason": False,
                }
            )

    def action_approve_and_post(self):
        for move in self:
            self.env.cr.execute(
                "SELECT id FROM account_move WHERE id = %s FOR UPDATE",
                (move.id,),
            )
            if move.state == "posted" and move.review_state == "approved":
                continue
            if move.review_state != "submitted":
                raise UserError(_("Bút toán phải ở trạng thái Chờ duyệt trước khi ghi sổ."))

            raw, digest = move._build_snapshot()
            if move.review_snapshot_hash and digest != move.review_snapshot_hash:
                raise UserError(
                    _("Dữ liệu đã thay đổi sau khi gửi duyệt; cần gửi duyệt lại.")
                )

            move._check_period_open()
            move._check_balanced_server()

            idem_key = f"move:{move.id}:v{move.review_version}:{digest[:16]}"
            if move.approval_idempotency_key == idem_key and move.state == "posted":
                continue

            super(AccountMove, move).action_post()
            move.write(
                {
                    "review_state": "approved",
                    "approval_idempotency_key": idem_key,
                    "review_hold_reason": False,
                }
            )

    def action_create_adjustment_entry(self):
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
        adj_move = self.create(
            {
                "move_type": self.move_type,
                "journal_id": self.journal_id.id,
                "date": fields.Date.context_today(self),
                "ref": _("Điều chỉnh cho %s") % (self.name or ""),
                "adjustment_origin_move_id": self.id,
                "review_state": "draft",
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
        protected = {"line_ids", "move_type", "journal_id", "date", "currency_id", "partner_id"}
        for move in self:
            if move.state == "posted":
                if protected.intersection(vals.keys()):
                    raise UserError(
                        _("Không được sửa trực tiếp bút toán đã ghi sổ; hãy tạo bút toán điều chỉnh.")
                    )
                if "review_state" in vals and vals["review_state"] != "approved":
                    raise UserError(_("Không thể đưa bút toán đã ghi sổ về trạng thái nháp/chờ duyệt."))
        return super().write(vals)

    def unlink(self):
        if any(move.state == "posted" for move in self):
            raise UserError(_("Không được xóa bút toán đã ghi sổ."))
        return super().unlink()
