# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tools import float_compare


class AccountPayment(models.Model):
    _inherit = "account.payment"

    x_review_state = fields.Selection(
        selection=[
            ("draft", "Nháp"),
            ("submitted", "Chờ duyệt"),
            ("waiting_payment", "Chờ chi"),
            ("approved", "Đã duyệt"),
            ("rejected", "Từ chối"),
        ],
        string="Trạng thái đề nghị chi",
        default="draft",
        copy=False,
        tracking=True,
    )
    x_is_prepayment = fields.Boolean(
        string="Khoản trả trước NCC (luồng riêng)",
        default=False,
        copy=False,
        tracking=True,
        help="Đánh dấu nếu là khoản trả trước cho nhà cung cấp để tách riêng khỏi phân bổ hóa đơn còn mở.",
    )
    x_vendor_bill_id = fields.Many2one(
        comodel_name="account.move",
        string="Hóa đơn mua hàng (TK 331)",
        domain="[('move_type', '=', 'in_invoice'), ('state', '=', 'posted'), "
               "('payment_state', 'in', ('not_paid', 'partial')), "
               "('company_id', '=', company_id)]",
        copy=False,
        tracking=True,
    )
    x_bill_amount_residual = fields.Monetary(
        string="Dư nợ còn mở",
        related="x_vendor_bill_id.amount_residual",
        currency_field="currency_id",
        readonly=True,
    )
    x_disbursement_account_id = fields.Many2one(
        comodel_name="account.account",
        string="Tài khoản chi (111/112)",
        domain="[('account_type', '=', 'asset_cash'), ('company_ids', 'in', [company_id])]",
        copy=False,
        tracking=True,
    )
    x_payment_evidence_ref = fields.Char(
        string="Mã bằng chứng chi ngân hàng",
        copy=False,
        index=True,
        tracking=True,
        help="Mã giao dịch/ủy nhiệm chi ngân hàng dùng làm bằng chứng chi và chống phân bổ trùng.",
    )
    x_approved_by = fields.Many2one(
        comodel_name="res.users",
        string="Người phê duyệt",
        readonly=True,
        copy=False,
        tracking=True,
    )

    def _check_supplier_bill_and_residual(self):
        """Kiểm tra hóa đơn mua hàng TK 331 và chặn phân bổ vượt dư nợ (tolerance 0.01)."""
        for payment in self:
            if payment.x_is_prepayment:
                if payment.x_vendor_bill_id:
                    raise ValidationError(
                        _(
                            "Khoản trả trước nhà cung cấp phải tách thành luồng riêng, "
                            "không được gắn trực tiếp vào hóa đơn mua hàng còn nợ mở."
                        )
                    )
                continue

            bill = payment.x_vendor_bill_id
            if not bill:
                continue

            if bill.move_type != "in_invoice" or bill.state != "posted":
                raise ValidationError(
                    _(
                        "Chỉ được liên kết đề nghị chi với hóa đơn mua hàng đã ghi sổ "
                        "(move_type='in_invoice', state='posted')."
                    )
                )

            if payment.company_id and bill.company_id != payment.company_id:
                raise ValidationError(
                    _("Hóa đơn mua hàng phải thuộc cùng công ty với đề nghị chi.")
                )

            if payment.partner_id and bill.partner_id != payment.partner_id:
                raise ValidationError(
                    _("Nhà cung cấp trên đề nghị chi phải trùng với nhà cung cấp trên hóa đơn.")
                )

            # Xác nhận hóa đơn có dòng công nợ phải trả (TK 331 / liability_payable)
            payable_lines = bill.line_ids.filtered(
                lambda line: line.account_id.account_type == "liability_payable"
                or (line.account_id.code or "").startswith("331")
            )
            if not payable_lines:
                raise ValidationError(
                    _(
                        "Hóa đơn %s không có dòng công nợ phải trả nhà cung cấp (TK 331)."
                    )
                    % (bill.name or bill.display_name)
                )

            # Chặn số tiền đề nghị chi vượt dư nợ còn mở ở tầng server (tolerance = 0.01)
            residual = bill.amount_residual
            if float_compare(residual, 0.0, precision_rounding=0.01) <= 0:
                raise ValidationError(
                    _(
                        "Hóa đơn %s không còn dư nợ mở để phân bổ."
                    )
                    % (bill.name or bill.display_name)
                )

            if float_compare(payment.amount, residual, precision_rounding=0.01) > 0:
                raise ValidationError(
                    _(
                        "Số tiền đề nghị chi (%.2f) vượt quá dư nợ còn mở (%.2f) "
                        "của hóa đơn %s (tolerance 0.01). "
                        "Vui lòng giảm số tiền hoặc tách khoản trả trước thành luồng riêng."
                    )
                    % (payment.amount, residual, bill.name or bill.display_name)
                )

    @api.constrains(
        "amount",
        "x_vendor_bill_id",
        "x_is_prepayment",
        "company_id",
        "partner_id",
    )
    def _constrains_vendor_bill_residual(self):
        self._check_supplier_bill_and_residual()

    def action_submit_review(self):
        if not (
            self.env.user.has_group("erp_accounting_student.group_accounting_staff")
            or self.env.user.has_group("erp_accounting_student.group_accounting_manager")
        ):
            raise AccessError(_("Bạn không có quyền gửi duyệt đề nghị chi."))

        for payment in self:
            if payment.x_review_state != "draft":
                raise UserError(_("Chỉ có thể gửi duyệt đề nghị chi ở trạng thái Nháp."))
            if float_compare(payment.amount, 0.0, precision_rounding=0.01) <= 0:
                raise ValidationError(_("Số tiền đề nghị chi phải lớn hơn 0."))
            if not payment.x_is_prepayment and not payment.x_vendor_bill_id:
                raise ValidationError(
                    _(
                        "Vui lòng chọn hóa đơn mua hàng còn nợ mở (TK 331) hoặc đánh dấu "
                        "'Khoản trả trước NCC (luồng riêng)'."
                    )
                )
            payment._check_supplier_bill_and_residual()
            payment.x_review_state = "submitted"

    def action_mark_waiting_payment(self):
        if not self.env.user.has_group("erp_accounting_student.group_accounting_manager"):
            raise AccessError(_("Chỉ Kế toán trưởng mới được chuyển sang trạng thái Chờ chi."))

        for payment in self:
            if payment.x_review_state != "submitted":
                raise UserError(
                    _("Chỉ đề nghị chi đang Chờ duyệt mới được chuyển sang Chờ chi.")
                )
            payment.x_review_state = "waiting_payment"

    def action_reject_review(self):
        if not self.env.user.has_group("erp_accounting_student.group_accounting_manager"):
            raise AccessError(_("Chỉ Kế toán trưởng mới có quyền từ chối đề nghị chi."))

        for payment in self:
            if payment.x_review_state not in ("submitted", "waiting_payment"):
                raise UserError(
                    _("Chỉ có thể từ chối đề nghị chi đang Chờ duyệt hoặc Chờ chi.")
                )
            payment.x_review_state = "rejected"

    def action_reset_review_draft(self):
        if not (
            self.env.user.has_group("erp_accounting_student.group_accounting_staff")
            or self.env.user.has_group("erp_accounting_student.group_accounting_manager")
        ):
            raise AccessError(_("Bạn không có quyền đưa đề nghị chi về nháp."))

        for payment in self:
            if payment.state == "posted":
                raise UserError(_("Không thể đưa đề nghị chi đã ghi sổ về nháp."))
            payment.x_review_state = "draft"