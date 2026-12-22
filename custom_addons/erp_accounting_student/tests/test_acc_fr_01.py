# -*- coding: utf-8 -*-
from odoo.exceptions import AccessError, UserError, ValidationError
from odoo.tests.common import TransactionCase, tagged


@tagged('post_install', '-at_install', 'erp_accounting_student')
class TestAccFr01ManualJournal(TransactionCase):
    """Kiểm thử tự động ACC-FR-01 (Jira PM-22) trên code thực tế PM-20/PM-21:
    1. Bút toán cân đối 200.00 / 200.00: gửi duyệt (draft -> submitted) & duyệt ghi sổ (approved/posted).
    2. Chặn lệch Nợ/Có > 0.01 (200.00 / 199.99) ở tầng server & giữ nguyên trạng thái/dữ liệu.
    3. Duyệt trùng (SELECT ... FOR UPDATE + approval_idempotency_key) chỉ ghi sổ 1 lần.
    4. Chặn sửa/xóa bút toán đã ghi sổ & chặn ghi sổ vào kỳ đã khóa.
    5. Maker/Checker (người lập không tự duyệt) & cô lập đa công ty (không dùng sudo()).
    """

    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.company_a = cls.env.ref('erp_accounting_student.demo_company_a')
        cls.company_b = cls.env.ref('erp_accounting_student.demo_company_b')

        cls.acc_cash_a = cls.env.ref('erp_accounting_student.demo_acc_cash_a')
        cls.acc_receivable_a = cls.env.ref('erp_accounting_student.demo_acc_receivable_a')
        cls.acc_cash_b = cls.env.ref('erp_accounting_student.demo_acc_cash_b')

        cls.partner_a = cls.env.ref('erp_accounting_student.demo_partner_a')
        cls.partner_b = cls.env.ref('erp_accounting_student.demo_partner_b')

        # Maker Công ty A (KTV), KTT Công ty B, Kiểm soát viên Công ty A
        cls.user_a = cls.env.ref('erp_accounting_student.demo_user_a')
        cls.user_b = cls.env.ref('erp_accounting_student.demo_user_b')
        cls.user_auditor = cls.env.ref('erp_accounting_student.demo_user_auditor')

        # Tạo Checker (Kế toán trưởng) riêng cho Công ty A để test luồng Maker/Checker
        group_manager = cls.env.ref('erp_accounting_student.group_accounting_manager')
        group_user = cls.env.ref('base.group_user')
        cls.checker_a = cls.env['res.users'].sudo().create({
            'name': 'Checker A - Kế toán trưởng (QA)',
            'login': 'qa_checker_a_pm22',
            'company_id': cls.company_a.id,
            'company_ids': [(6, 0, [cls.company_a.id])],
            'group_ids': [(6, 0, [group_user.id, group_manager.id])],
        })

        # Đảm bảo 2 công ty demo có sổ nhật ký chung (type='general')
        Journal = cls.env['account.journal'].sudo()
        cls.journal_a = Journal.search([
            ('company_id', '=', cls.company_a.id),
            ('type', '=', 'general'),
        ], limit=1) or Journal.create({
            'name': 'QA General Journal A',
            'code': 'QAJA',
            'type': 'general',
            'company_id': cls.company_a.id,
        })

        cls.journal_b = Journal.search([
            ('company_id', '=', cls.company_b.id),
            ('type', '=', 'general'),
        ], limit=1) or Journal.create({
            'name': 'QA General Journal B',
            'code': 'QAJB',
            'type': 'general',
            'company_id': cls.company_b.id,
        })

        # Tài khoản đối ứng cho Công ty B (Odoo 19 dùng company_ids M2M)
        Account = cls.env['account.account'].sudo()
        cls.acc_receivable_b = Account.search([
            ('code', '=', '131299'),
            ('company_ids', 'in', [cls.company_b.id]),
        ], limit=1) or Account.create({
            'name': 'QA Receivable B',
            'code': '131299',
            'account_type': 'asset_receivable',
            'reconcile': True,
            'company_ids': [(4, cls.company_b.id)],
        })

    def _assert_raises_any(self, exceptions, fn):
        """Thay cho self.assertRaises((...)) vì Odoo 19 chỉ nhận 1 class."""
        try:
            with self.cr.savepoint():
                fn()
        except exceptions:
            return
        self.fail(f"Expected one of {exceptions} to be raised.")

    def _create_entry(
        self,
        user,
        company,
        debit_amt,
        credit_amt,
        move_date='2026-12-10',
        ref='FR01-TEST',
    ):
        if company == self.company_a:
            journal = self.journal_a
            acc_debit = self.acc_cash_a
            acc_credit = self.acc_receivable_a
            partner = self.partner_a
        else:
            journal = self.journal_b
            acc_debit = self.acc_cash_b
            acc_credit = self.acc_receivable_b
            partner = self.partner_b

        return (
            self.env['account.move']
            .with_user(user)
            .with_company(company)
            .create({
                'move_type': 'entry',
                'company_id': company.id,
                'journal_id': journal.id,
                'date': move_date,
                'ref': ref,
                'line_ids': [
                    (0, 0, {
                        'account_id': acc_debit.id,
                        'partner_id': partner.id,
                        'debit': debit_amt,
                        'credit': 0.0,
                        'name': 'Dòng Nợ test FR-01',
                    }),
                    (0, 0, {
                        'account_id': acc_credit.id,
                        'partner_id': partner.id,
                        'debit': 0.0,
                        'credit': credit_amt,
                        'name': 'Dòng Có test FR-01',
                    }),
                ],
            })
        )

    def test_01_balanced_entry_submit_and_approve_post(self):
        """1. Bút toán cân đối 200.00 / 200.00: gửi duyệt và phê duyệt ghi sổ."""
        move = self._create_entry(
            user=self.user_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            ref='FR01-VALID-200',
        )
        self.assertEqual(move.state, 'draft')
        self.assertEqual(move.x_review_state, 'draft')

        move.with_user(self.user_a).action_submit_review()
        self.assertEqual(move.state, 'draft')
        self.assertEqual(move.x_review_state, 'submitted')
        self.assertTrue(move.review_snapshot_hash)

        move.with_user(self.checker_a).action_approve_and_post()
        self.assertEqual(move.state, 'posted')
        self.assertEqual(move.x_review_state, 'approved')
        self.assertEqual(move.x_approved_by, self.checker_a)
        self.assertTrue(move.approval_idempotency_key)
        self.assertAlmostEqual(sum(move.line_ids.mapped('debit')), 200.00, places=2)
        self.assertAlmostEqual(sum(move.line_ids.mapped('credit')), 200.00, places=2)

    def test_02_block_unbalanced_001_and_preserve_state(self):
        """2. Chặn lệch Nợ/Có 0.01 (200.00 / 199.99) ở tầng server và không đổi dữ liệu."""
        before_count = self.env['account.move'].search_count([
            ('ref', '=', 'FR01-UNBALANCED-001'),
            ('company_id', '=', self.company_a.id),
        ])

        def _create_submit_and_post_unbalanced():
            move = self._create_entry(
                user=self.user_a,
                company=self.company_a,
                debit_amt=200.00,
                credit_amt=199.99,
                ref='FR01-UNBALANCED-001',
            )
            move.with_user(self.user_a).action_submit_review()
            move.with_user(self.checker_a).action_approve_and_post()

        self._assert_raises_any((UserError, ValidationError), _create_submit_and_post_unbalanced)

        after_count = self.env['account.move'].search_count([
            ('ref', '=', 'FR01-UNBALANCED-001'),
            ('company_id', '=', self.company_a.id),
        ])
        self.assertEqual(after_count, before_count)

    def test_03_idempotent_double_approval(self):
        """3. Duyệt trùng lặp (idempotency) chỉ ghi sổ 1 lần và giữ nguyên key."""
        move = self._create_entry(
            user=self.user_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            ref='FR01-IDEMPOTENT-200',
        )
        move.with_user(self.user_a).action_submit_review()

        # Lần duyệt 1
        move.with_user(self.checker_a).action_approve_and_post()
        first_key = move.approval_idempotency_key
        self.assertEqual(move.state, 'posted')
        self.assertEqual(move.x_review_state, 'approved')
        self.assertTrue(first_key)

        # Lần duyệt 2 (trùng lặp) phải idempotent, không tạo thêm bút toán hay đổi key
        move.with_user(self.checker_a).action_approve_and_post()
        self.assertEqual(move.approval_idempotency_key, first_key)

        posted_moves = self.env['account.move'].search([
            ('ref', '=', 'FR01-IDEMPOTENT-200'),
            ('company_id', '=', self.company_a.id),
            ('state', '=', 'posted'),
        ])
        self.assertEqual(len(posted_moves), 1)
        self.assertAlmostEqual(sum(posted_moves.line_ids.mapped('debit')), 200.00, places=2)
        self.assertAlmostEqual(sum(posted_moves.line_ids.mapped('credit')), 200.00, places=2)

    def test_04_block_edit_delete_posted_and_locked_period(self):
        """4. Chặn sửa/xóa bút toán đã ghi sổ và chặn gửi duyệt/ghi sổ vào kỳ đã khóa."""
        move = self._create_entry(
            user=self.user_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            move_date='2026-12-10',
            ref='FR01-POSTED-LOCK',
        )
        move.with_user(self.user_a).action_submit_review()
        move.with_user(self.checker_a).action_approve_and_post()
        self.assertEqual(move.state, 'posted')

        # Chặn sửa trường được bảo vệ sau khi đã posted
        self._assert_raises_any(
            (UserError, ValidationError, AccessError),
            lambda: move.with_user(self.checker_a).write({'date': '2026-12-11'}),
        )
        # Chặn hạ trạng thái duyệt sau khi đã posted
        self._assert_raises_any(
            (UserError, ValidationError, AccessError),
            lambda: move.with_user(self.checker_a).write({'x_review_state': 'draft'}),
        )
        # Chặn xóa bút toán đã posted
        self._assert_raises_any(
            (UserError, ValidationError, AccessError),
            lambda: move.with_user(self.checker_a).unlink(),
        )

        # Khóa kỳ kế toán và kiểm tra PM-20 chặn gửi duyệt ngày nằm trong kỳ khóa
        self.company_a.sudo().write({'fiscalyear_lock_date': '2026-12-31'})
        locked_move = self._create_entry(
            user=self.user_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            move_date='2026-12-05',
            ref='FR01-LOCKED-PERIOD',
        )
        self._assert_raises_any(
            (UserError, ValidationError),
            lambda: locked_move.with_user(self.user_a).action_submit_review(),
        )
        self.assertEqual(locked_move.state, 'draft')
        self.assertEqual(locked_move.x_review_state, 'draft')

    def test_05_maker_checker_and_multi_company_isolation(self):
        """5. Maker không tự duyệt & cô lập đa công ty (không dùng sudo())."""
        # KTT (checker_a) tự lập rồi tự duyệt -> PHẢI bị chặn theo Maker/Checker
        self_move = self._create_entry(
            user=self.checker_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            ref='FR01-SELF-APPROVE',
        )
        self_move.with_user(self.checker_a).action_submit_review()
        self._assert_raises_any(
            (UserError, ValidationError, AccessError),
            lambda: self_move.with_user(self.checker_a).action_approve_and_post(),
        )
        self.assertEqual(self_move.state, 'draft')
        self.assertEqual(self_move.x_review_state, 'submitted')

        # Cô lập đa công ty: user_b (Công ty B) không được đọc/sửa/duyệt bút toán của Công ty A
        move_a = self._create_entry(
            user=self.user_a,
            company=self.company_a,
            debit_amt=200.00,
            credit_amt=200.00,
            ref='FR01-COMPANY-A-ISO',
        )
        move_a.with_user(self.user_a).action_submit_review()
        self._assert_raises_any(
            (AccessError, UserError, ValidationError),
            lambda: move_a.with_user(self.user_b).read(['name']),
        )
        self._assert_raises_any(
            (AccessError, UserError, ValidationError),
            lambda: move_a.with_user(self.user_b).action_approve_and_post(),
        )