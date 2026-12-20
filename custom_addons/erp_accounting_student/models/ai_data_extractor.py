# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError

@tagged('post_install', '-at_install')
class TestAiLedgerExtractor(TransactionCase):

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.ref('erp_accounting_student.demo_company_a')
        cls.company_b = cls.env.ref('erp_accounting_student.demo_company_b')
        cls.user_a = cls.env.ref('erp_accounting_student.demo_user_a')
        cls.acc_cash_a = cls.env.ref('erp_accounting_student.demo_acc_cash_a')
        cls.acc_rec_a = cls.env.ref('erp_accounting_student.demo_acc_receivable_a')
        cls.partner_a = cls.env.ref('erp_accounting_student.demo_partner_a')

        # Tạo 1 bút toán đã ghi sổ TRƯỚC cutoff_date (2026-12-10) -> Hợp lệ
        cls.move_valid = cls.env['account.move'].create({
            'move_type': 'entry',
            'company_id': cls.company_a.id,
            'date': '2026-12-05',
            'ref': 'INV-001',
            'line_ids': [
                (0, 0, {'account_id': cls.acc_rec_a.id, 'partner_id': cls.partner_a.id, 'debit': 500.0, 'credit': 0.0, 'name': 'Thu tien khach A'}),
                (0, 0, {'account_id': cls.acc_cash_a.id, 'debit': 0.0, 'credit': 500.0, 'name': 'Doi ung'}),
            ],
        })
        cls.move_valid.action_post()

        # Tạo 1 bút toán đã ghi sổ SAU cutoff_date (2026-12-15) -> Phải bị chặn (Anti-leakage)
        cls.move_future = cls.env['account.move'].create({
            'move_type': 'entry',
            'company_id': cls.company_a.id,
            'date': '2026-12-15',
            'ref': 'INV-FUTURE',
            'line_ids': [
                (0, 0, {'account_id': cls.acc_rec_a.id, 'partner_id': cls.partner_a.id, 'debit': 900.0, 'credit': 0.0, 'name': 'Tuong lai'}),
                (0, 0, {'account_id': cls.acc_cash_a.id, 'debit': 0.0, 'credit': 900.0, 'name': 'Doi ung'}),
            ],
        })
        cls.move_future.action_post()

    def test_extract_respects_cutoff_and_company(self):
        extractor = self.env['erp.accounting.ai.extractor'].with_user(self.user_a)
        res = extractor.extract_open_ledger_candidates(
            company_id=self.company_a.id,
            cutoff_date='2026-12-10',
        )
        extracted_move_ids = {item['move_id'] for item in res['candidates']}

        # 1. Phải lấy được bút toán trước cutoff
        self.assertIn(self.move_valid.id, extracted_move_ids)
        # 2. Tuyệt đối KHÔNG rò rỉ bút toán tương lai sau cutoff
        self.assertNotIn(self.move_future.id, extracted_move_ids)
        # 3. Phải sinh mã băm SHA-256 cho snapshot
        self.assertEqual(len(res['source_hash']), 64)

        # 4. User A không được trích xuất dữ liệu của Công ty B
        with self.assertRaises(AccessError):
            extractor.extract_open_ledger_candidates(
                company_id=self.company_b.id,
                cutoff_date='2026-12-10',
            )