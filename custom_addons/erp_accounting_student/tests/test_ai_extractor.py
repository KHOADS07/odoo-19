# -*- coding: utf-8 -*-
from odoo.tests.common import TransactionCase, tagged
from odoo.exceptions import AccessError, ValidationError


@tagged('post_install', '-at_install', 'erp_accounting_student')
class TestAiLedgerExtractor(TransactionCase):
    """
    Bộ kiểm thử đơn vị (Unit Test) cho service `erp.accounting.ai.extractor` (Task PM-23 / FR-01 AI).
    Kiểm tra các nguyên tắc cốt lõi:
    1. Chống rò rỉ dữ liệu tương lai (Anti-Leakage via cutoff_date).
    2. Chỉ lấy chứng từ đã ghi sổ (posted) và chưa đối soát hết (reconciled=False, amount_residual != 0).
    3. Khóa toàn vẹn dữ liệu bằng mã băm SHA-256 (source_hash) và tính xác định (deterministic).
    4. Cô lập dữ liệu đa công ty (Multi-company security - không bypass bằng sudo).
    5. Kiểm tra ngoại lệ đầu vào khi thiếu cutoff_date.
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Lấy dữ liệu mẫu (Master/Demo data) đã khai báo từ Gate G0
        cls.company_a = cls.env.ref('erp_accounting_student.demo_company_a')
        cls.company_b = cls.env.ref('erp_accounting_student.demo_company_b')
        cls.user_a = cls.env.ref('erp_accounting_student.demo_user_a')
        cls.acc_cash_a = cls.env.ref('erp_accounting_student.demo_acc_cash_a')
        cls.acc_rec_a = cls.env.ref('erp_accounting_student.demo_acc_receivable_a')
        cls.partner_a = cls.env.ref('erp_accounting_student.demo_partner_a')

        # Kịch bản dữ liệu 1: Bút toán hợp lệ (đã ghi sổ TRƯỚC mốc cutoff_date 2026-12-10)
        # Cả 2 tài khoản (asset_receivable và asset_cash) đều thuộc target_types mặc định
        cls.move_valid = cls.env['account.move'].create({
            'move_type': 'entry',
            'company_id': cls.company_a.id,
            'date': '2026-12-05',
            'ref': 'INV-001',
            'line_ids': [
                (0, 0, {
                    'account_id': cls.acc_rec_a.id,
                    'partner_id': cls.partner_a.id,
                    'debit': 500.0,
                    'credit': 0.0,
                    'name': 'Thu tien khach A',
                }),
                (0, 0, {
                    'account_id': cls.acc_cash_a.id,
                    'debit': 0.0,
                    'credit': 500.0,
                    'name': 'Doi ung',
                }),
            ],
        })
        cls.move_valid.action_post()

        # Kịch bản dữ liệu 2: Bút toán tương lai (đã ghi sổ SAU mốc cutoff_date 2026-12-10)
        # Bắt buộc phải bị loại bỏ để ngăn ngừa rò rỉ dữ liệu tương lai (Data Leakage)
        cls.move_future = cls.env['account.move'].create({
            'move_type': 'entry',
            'company_id': cls.company_a.id,
            'date': '2026-12-15',
            'ref': 'INV-FUTURE',
            'line_ids': [
                (0, 0, {
                    'account_id': cls.acc_rec_a.id,
                    'partner_id': cls.partner_a.id,
                    'debit': 900.0,
                    'credit': 0.0,
                    'name': 'Tuong lai',
                }),
                (0, 0, {
                    'account_id': cls.acc_cash_a.id,
                    'debit': 0.0,
                    'credit': 900.0,
                    'name': 'Doi ung',
                }),
            ],
        })
        cls.move_future.action_post()

        # Kịch bản dữ liệu 3: Bút toán nháp (state = 'draft') trước mốc cutoff_date
        # Bắt buộc phải bị loại bỏ vì chỉ lấy chứng từ đã ghi sổ (parent_state = 'posted')
        cls.move_draft = cls.env['account.move'].create({
            'move_type': 'entry',
            'company_id': cls.company_a.id,
            'date': '2026-12-06',
            'ref': 'INV-DRAFT',
            'line_ids': [
                (0, 0, {
                    'account_id': cls.acc_rec_a.id,
                    'partner_id': cls.partner_a.id,
                    'debit': 300.0,
                    'credit': 0.0,
                    'name': 'Chung tu nhap',
                }),
                (0, 0, {
                    'account_id': cls.acc_cash_a.id,
                    'debit': 0.0,
                    'credit': 300.0,
                    'name': 'Doi ung nhap',
                }),
            ],
        })
        # Không gọi action_post() để giữ nguyên trạng thái draft

    def test_01_extract_respects_cutoff_state_and_hash(self):
        """Kiểm tra lọc đúng mốc thời gian cutoff_date, trạng thái posted và cấu trúc snapshot trả về."""
        # Gọi service dưới danh nghĩa User A (kiểm tra quyền thực tế, không sudo)
        extractor = self.env['erp.accounting.ai.extractor'].with_user(self.user_a)

        res = extractor.extract_open_ledger_candidates(
            company_id=self.company_a.id,
            cutoff_date='2026-12-10',
        )

        # Kiểm tra metadata của gói snapshot
        self.assertEqual(res['schema_version'], '1.0.0')
        self.assertEqual(res['task'], 'ACC-AI-01')
        self.assertEqual(res['company_id'], self.company_a.id)
        self.assertEqual(res['cutoff_date'], '2026-12-10')
        self.assertEqual(res['record_count'], len(res['candidates']))

        extracted_move_ids = {item['move_id'] for item in res['candidates']}

        # 1. Phải trích xuất được bút toán đã ghi sổ trước cutoff_date
        self.assertIn(self.move_valid.id, extracted_move_ids)

        # 2. Tuyệt đối không rò rỉ bút toán tương lai (sau cutoff_date)
        self.assertNotIn(self.move_future.id, extracted_move_ids)

        # 3. Không lấy bút toán nháp (chưa ghi sổ)
        self.assertNotIn(self.move_draft.id, extracted_move_ids)

        # 4. Kiểm tra mã băm SHA-256 (chuỗi hex 64 ký tự) và tính lặp lại (deterministic)
        self.assertEqual(len(res['source_hash']), 64)
        res_repeat = extractor.extract_open_ledger_candidates(
            company_id=self.company_a.id,
            cutoff_date='2026-12-10',
        )
        self.assertEqual(res['source_hash'], res_repeat['source_hash'])

    def test_02_security_and_validation_guards(self):
        """Kiểm tra chặn truy cập chéo công ty (Multi-company) và bắt buộc có cutoff_date."""
        extractor = self.env['erp.accounting.ai.extractor'].with_user(self.user_a)

        # 1. User A thuộc Công ty A không được phép trích xuất dữ liệu của Công ty B
        with self.assertRaises(AccessError):
            extractor.extract_open_ledger_candidates(
                company_id=self.company_b.id,
                cutoff_date='2026-12-10',
            )

        # 2. Bắt buộc truyền cutoff_date; nếu truyền None hoặc rỗng phải ném ValidationError
        with self.assertRaises(ValidationError):
            extractor.extract_open_ledger_candidates(
                company_id=self.company_a.id,
                cutoff_date=None,
            )