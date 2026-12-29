from psycopg2 import IntegrityError

from odoo import api, fields, models
from odoo.exceptions import AccessError, ConcurrencyError, ValidationError


class AccountMoveInvoice(models.Model):
    _inherit = "account.move"

    x_source_invoice_id = fields.Char(
        string="Mã hóa đơn nguồn", copy=False, index=True
    )
    x_source_invoice_version = fields.Integer(
        string="Phiên bản hóa đơn nguồn", default=1, copy=False
    )

    _unique_source_invoice_version = models.Constraint(
        "UNIQUE(company_id, x_source_invoice_id, x_source_invoice_version)",
        "Cặp (source_invoice_id, version) đã tồn tại trong công ty này.",
    )

    @api.model
    def action_ingest_invoice_debt(
        self, source_invoice_id, version, vals=None, company_id=None
    ):
        """Tiếp nhận yêu cầu hạch toán hóa đơn, gửi lại trả về bút toán cũ."""
        self._check_is_accounting_staff()
        source_id = (source_invoice_id or "").strip()
        if not source_id:
            raise ValidationError("Thiếu mã hóa đơn nguồn.")

        try:
            version_int = int(version)
        except (TypeError, ValueError):
            raise ValidationError("Phiên bản hóa đơn nguồn không hợp lệ.")

        company = (
            self.env["res.company"].browse(company_id)
            if company_id
            else self.env.company
        )
        if company.id not in self.env.user.company_ids.ids:
            raise AccessError("Bạn không có quyền thao tác trên công ty này.")

        # Bỏ default_* trong context để không tự đặt được trạng thái duyệt
        clean = {
            k: v for k, v in self.env.context.items()
            if not k.startswith("default_")
        }
        model = self.with_context(clean).with_company(company)
        key = {
            "company_id": company.id,
            "x_source_invoice_id": source_id,
            "x_source_invoice_version": version_int,
        }
        domain = [(name, "=", value) for name, value in key.items()]

        existing = model.search(domain, limit=1)
        if existing:
            return existing

        safe_vals = {
            k: v for k, v in (vals or {}).items()
            if k not in self._WORKFLOW_PROTECTED_FIELDS
        }

        try:
            with self.env.cr.savepoint():
                return model._workflow_create(dict(safe_vals, **key))
        except IntegrityError as err:
            constraint_name = getattr(
                getattr(err, "diag", None), "constraint_name", None
            )
            if constraint_name != "account_move_unique_source_invoice_version":
                raise
            # Hai request cùng lúc: Odoo chạy lại, lần sau trả về bản đã có
            raise ConcurrencyError("Hóa đơn đang được ghi đồng thời.") from err