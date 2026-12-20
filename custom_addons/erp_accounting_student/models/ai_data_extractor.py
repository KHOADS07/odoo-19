# -*- coding: utf-8 -*-
import hashlib
import json
from odoo import api, fields, models
from odoo.exceptions import AccessError, ValidationError


class ErpAccountingAiExtractor(models.AbstractModel):
    _name = 'erp.accounting.ai.extractor'
    _description = 'Trích xuất snapshot bút toán phục vụ ACC-AI-01 (Anti-Leakage)'

    @api.model
    def extract_open_ledger_candidates(self, company_id, cutoff_date, account_types=None):
        """
        Trích xuất danh sách dòng bút toán còn mở từ account.move.line tại thời điểm cutoff_date.
        Tuân thủ nghiêm ngặt:
        - Kiểm tra quyền đọc thực tế của user hiện tại (không dùng sudo).
        - Cô lập theo company_id.
        - Chỉ lấy chứng từ đã ghi sổ (parent_state = 'posted') và date <= cutoff_date.
        """
        if not cutoff_date:
            raise ValidationError("Bắt buộc cung cấp cutoff_date để chống rò rỉ dữ liệu tương lai.")

        cutoff_dt = fields.Date.to_date(cutoff_date)

        # Kiểm tra quyền truy cập model account.move.line của user gọi hàm
        MoveLine = self.env['account.move.line']
        MoveLine.check_access('read')

        if company_id not in self.env.user.company_ids.ids:
            raise AccessError("Bạn không có quyền trích xuất dữ liệu của công ty này.")

        target_types = account_types or [
            'asset_cash',
            'asset_receivable',
            'liability_payable',
        ]

        domain = [
            ('company_id', '=', company_id),
            ('parent_state', '=', 'posted'),
            ('date', '<=', cutoff_dt),
            ('reconciled', '=', False),
            ('account_id.account_type', 'in', target_types),
            ('amount_residual', '!=', 0.0),
        ]

        # Sắp xếp cố định theo ngày và ID để đảm bảo tính xác định (deterministic) của snapshot
        lines = MoveLine.search(domain, order='date asc, id asc')

        candidates = []
        for line in lines:
            currency = line.currency_id or line.company_currency_id
            raw_desc = f"{line.move_id.ref or ''} {line.name or ''}".strip()

            candidates.append({
                'ledger_id': line.id,
                'move_id': line.move_id.id,
                'move_name': line.move_id.name,
                'company_id': line.company_id.id,
                'ledger_date': fields.Date.to_string(line.date),
                'account_code': line.account_id.code,
                'account_type': line.account_id.account_type,
                'partner_id': line.partner_id.id or None,
                'partner_name': line.partner_id.name or '',
                'currency': currency.name,
                'debit': float(line.debit),
                'credit': float(line.credit),
                'amount_residual': float(line.amount_residual),
                'description': raw_desc,
                'write_date': fields.Datetime.to_string(line.write_date) if line.write_date else None,
            })

        # Tính mã băm SHA-256 cho snapshot để khóa phiên bản dữ liệu (source_version)
        payload_str = json.dumps(candidates, sort_keys=True, ensure_ascii=False)
        snapshot_hash = hashlib.sha256(payload_str.encode('utf-8')).hexdigest()

        return {
            'schema_version': '1.0.0',
            'task': 'ACC-AI-01',
            'company_id': company_id,
            'cutoff_date': fields.Date.to_string(cutoff_dt),
            'record_count': len(candidates),
            'source_hash': snapshot_hash,
            'candidates': candidates,
        }