# -*- coding: utf-8 -*-
from odoo import _, api, fields, models
from odoo.exceptions import UserError


class ErpAccountingPeriodClose(models.Model):
    _name = 'erp.accounting.period.close'
    _description = 'Khóa kỳ kế toán'
    _order = 'date_end desc, id desc'

    name = fields.Char(
        string='Tên kỳ kế toán',
        compute='_compute_name',
        store=True,
    )
    company_id = fields.Many2one(
        'res.company',
        string='Đơn vị',
        required=True,
        default=lambda self: self.env.company,
    )
    date_start = fields.Date(string='Từ ngày', required=True)
    date_end = fields.Date(string='Đến ngày', required=True)
    state = fields.Selection(
        [
            ('open', 'Mở'),
            ('reconciling', 'Đang đối soát'),
            ('locked', 'Đã khóa'),
            ('reopened', 'Mở lại'),
        ],
        string='Trạng thái',
        default='open',
        required=True,
    )
    version = fields.Integer(string='Phiên bản', default=1, readonly=True)
    locked_by = fields.Many2one('res.users', string='Người khóa', readonly=True)
    locked_at = fields.Datetime(string='Thời điểm khóa', readonly=True)

    # Ghi nhận ngoại lệ được Kế toán trưởng phê duyệt (bước 3b trong sơ đồ)
    exception_approved = fields.Boolean(string='Kế toán trưởng duyệt ngoại lệ')
    exception_reason = fields.Text(string='Lý do phê duyệt ngoại lệ')

    # Nhật ký thao tác - TODO: đổi comodel_name nếu team bạn đặt tên model log khác
    audit_log_ids = fields.One2many(
        'erp.accounting.period.close.log',
        'period_close_id',
        string='Nhật ký thao tác',
        readonly=True,
    )

    _sql_constraints = [
        (
            'check_date_range',
            'CHECK(date_end >= date_start)',
            'Ngày kết thúc phải lớn hơn hoặc bằng ngày bắt đầu!',
        ),
    ]

    @api.depends('company_id', 'date_start', 'date_end')
    def _compute_name(self):
        for rec in self:
            if rec.date_start and rec.date_end:
                rec.name = f"Khóa kỳ {rec.date_start.strftime('%d/%m/%Y')} - {rec.date_end.strftime('%d/%m/%Y')}"
            else:
                rec.name = 'Khóa kỳ mới'

    def _check_prerequisite_checklist(self):
        """
        Kiểm tra 3 điều kiện tiên quyết trước khi khóa kỳ:
        (1) Đã hoàn tất các phiên đối soát ngân hàng bắt buộc trong kỳ
        (2) Không còn chứng từ account.move ở trạng thái draft hoặc submitted
        (3) Quét số dư bất thường (tài khoản tiền âm, công nợ vượt hạn mức)
        Trả về list chuỗi mô tả các lỗi phát hiện được.
        """
        self.ensure_one()
        errors = []

        # (1) Kiểm tra phiên đối soát ngân hàng bắt buộc trong kỳ
        # TODO: Thay thế bằng model/trạng thái đối soát thực tế trong repo của bạn
        # Ví dụ nếu có model bank statement line chưa đối soát:
        unreconciled_lines = self.env['account.bank.statement.line'].search([
            ('company_id', '=', self.company_id.id),
            ('date', '>=', self.date_start),
            ('date', '<=', self.date_end),
            ('is_reconciled', '=', False),
        ])
        if unreconciled_lines:
            errors.append(
                f"• [Đối soát ngân hàng] Còn {len(unreconciled_lines)} dòng sao kê "
                f"chưa hoàn tất đối soát trong kỳ."
            )

        # (2) Kiểm tra chứng từ account.move ở trạng thái draft hoặc submitted
        # (Mặc định Odoo có state='draft', nếu team bạn custom thêm 'submitted' thì giữ nguyên domain này)
        pending_moves = self.env['account.move'].search([
            ('company_id', '=', self.company_id.id),
            ('date', '>=', self.date_start),
            ('date', '<=', self.date_end),
            ('state', 'in', ['draft', 'submitted']),
        ])
        if pending_moves:
            move_names = ', '.join(pending_moves.mapped(lambda m: f"{m.name or 'Mới'} ({m.state})"))
            errors.append(
                f"• [Chứng từ chờ xử lý] Còn {len(pending_moves)} chứng từ chưa ghi sổ: {move_names}"
            )

        # (3a) Quét số dư bất thường: tài khoản tiền (cash/bank) bị âm
        cash_accounts = self.env['account.account'].search([
            ('company_id', '=', self.company_id.id),
            ('account_type', '=', 'asset_cash'),
        ])
        if cash_accounts:
            aml_groups = self.env['account.move.line'].read_group(
                domain=[
                    ('company_id', '=', self.company_id.id),
                    ('account_id', 'in', cash_accounts.ids),
                    ('date', '<=', self.date_end),
                    ('parent_state', '=', 'posted'),
                ],
                fields=['account_id', 'balance:sum'],
                groupby=['account_id'],
            )
            for grp in aml_groups:
                if grp['balance'] < 0:
                    acc_name = grp['account_id'][1]
                    errors.append(
                        f"• [Tài khoản tiền âm] {acc_name} đang có số dư {grp['balance']:,.2f}"
                    )

        # (3b) Quét công nợ vượt hạn mức (credit_limit trên res.partner nếu có bật)
        partners = self.env['res.partner'].search([
            ('credit_limit', '>', 0),
        ])
        for partner in partners:
            if partner.credit > partner.credit_limit:
                errors.append(
                    f"• [Công nợ vượt hạn mức] {partner.name}: "
                    f"công nợ {partner.credit:,.2f} > hạn mức {partner.credit_limit:,.2f}"
                )

        return errors

    def action_check_checklist(self):
        """Nút chạy kiểm tra checklist điều kiện tiên quyết."""
        for rec in self:
            errors = rec._check_prerequisite_checklist()
            if errors:
                raise UserError(
                    _("Phát hiện lỗi điều kiện tiên quyết khi kiểm tra khóa kỳ:\n\n%s")
                    % '\n'.join(errors)
                )
        return {
            'type': 'ir.actions.client',
            'tag': 'display_notification',
            'params': {
                'title': _('Kiểm tra hoàn tất'),
                'message': _('Tất cả điều kiện tiên quyết đều hợp lệ, sẵn sàng khóa kỳ.'),
                'type': 'success',
                'sticky': False,
            },
        }

    def action_lock_period(self):
        """Khóa kỳ kế toán: kiểm tra checklist, xử lý ngoại lệ và ghi nhận người/thời điểm khóa."""
        for rec in self:
            if rec.state == 'locked':
                raise UserError(_('Kỳ kế toán này đã được khóa trước đó!'))

            errors = rec._check_prerequisite_checklist()
            if errors:
                # Chỉ cho qua nếu Kế toán trưởng đã tick duyệt ngoại lệ VÀ có nhập lý do
                if not (rec.exception_approved and (rec.exception_reason or '').strip()):
                    raise UserError(
                        _(
                            "Không thể khóa kỳ do còn lỗi bắt buộc chưa được xử lý hoặc "
                            "chưa có phê duyệt ngoại lệ kèm lý do của Kế toán trưởng:\n\n%s"
                        )
                        % '\n'.join(errors)
                    )

            rec.write({
                'state': 'locked',
                'locked_by': self.env.user.id,
                'locked_at': fields.Datetime.now(),
            })
            rec._create_audit_log('lock', 'Đã khóa kỳ kế toán.')

    def _create_audit_log(self, action, message):
        self.ensure_one()
        self.env['erp.accounting.period.close.log'].create({
            'period_close_id': self.id,
            'action': action,
            'message': message,
            'user_id': self.env.user.id,
        })


class ErpAccountingPeriodCloseLog(models.Model):
    _name = 'erp.accounting.period.close.log'
    _description = 'Nhật ký thao tác khóa kỳ kế toán'
    _order = 'create_date desc'

    period_close_id = fields.Many2one(
        'erp.accounting.period.close',
        string='Kỳ khóa',
        required=True,
        ondelete='cascade',
    )
    action = fields.Char(string='Hành động', required=True)
    message = fields.Text(string='Chi tiết')
    user_id = fields.Many2one('res.users', string='Người thực hiện', default=lambda self: self.env.user)