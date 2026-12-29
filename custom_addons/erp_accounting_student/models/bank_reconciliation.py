# -*- coding: utf-8 -*-
import base64
import csv
import hashlib
import io
from datetime import datetime

from psycopg2 import IntegrityError

from odoo import _, api, fields, models
from odoo.exceptions import AccessError, UserError


class ErpBankReconciliation(models.Model):
    _name = "erp.bank.reconciliation"
    _description = "Phiên đối soát sao kê ngân hàng (ACC-FR-04 / PM-36)"
    _order = "date_to desc, id desc"

    name = fields.Char(
        string="Mã phiên đối soát",
        required=True,
        default=lambda self: _("New"),
    )
    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Tiền tệ",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )
    date_from = fields.Date(string="Từ ngày", required=True, default=fields.Date.context_today)
    date_to = fields.Date(string="Đến ngày", required=True, default=fields.Date.context_today)

    state = fields.Selection(
        [
            ("draft", "Nháp"),
            ("in_progress", "Đang đối soát"),
            ("reconciled", "Đã chốt"),
        ],
        string="Trạng thái",
        default="draft",
        required=True,
        index=True,
    )

    csv_file = fields.Binary(string="File sao kê (CSV)", attachment=False)
    csv_filename = fields.Char(string="Tên file CSV")

    line_ids = fields.One2many(
        "erp.bank.statement.line",
        "reconciliation_id",
        string="Dòng sao kê",
    )
    candidate_move_line_ids = fields.Many2many(
        "account.move.line",
        "erp_bank_recon_candidate_aml_rel",
        "reconciliation_id",
        "move_line_id",
        string="Bút toán mở đủ điều kiện đối chiếu",
        readonly=True,
    )

    imported_count = fields.Integer(string="Số dòng mới đã nhập", readonly=True, default=0)
    skipped_duplicate_count = fields.Integer(
        string="Số dòng trùng đã bỏ qua (nhánh a)",
        readonly=True,
        default=0,
    )
    total_statement_amount = fields.Monetary(
        string="Tổng tiền sao kê",
        currency_field="currency_id",
        compute="_compute_totals",
        store=True,
    )

    @api.depends("line_ids.amount")
    def _compute_totals(self):
        for rec in self:
            rec.total_statement_amount = sum(rec.line_ids.mapped("amount"))

    def _build_tx_key(self, tx_ref, tx_date, amount, description):
        ref_clean = (tx_ref or "").strip()
        if ref_clean:
            raw = f"REF|{ref_clean}"
        else:
            raw = f"FALLBACK|{tx_date}|{float(amount):.2f}|{(description or '').strip().lower()}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def _parse_csv_date(self, value):
        val = (value or "").strip()
        for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%d-%m-%Y"):
            try:
                return datetime.strptime(val, fmt).date()
            except ValueError:
                continue
        raise UserError(_("Định dạng ngày không hợp lệ: %s (dùng YYYY-MM-DD hoặc DD/MM/YYYY).") % val)

    def _parse_csv_rows(self, csv_bytes):
        try:
            text = csv_bytes.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise UserError(_("File CSV phải dùng bảng mã UTF-8.")) from exc

        reader = csv.DictReader(io.StringIO(text))
        required_cols = {"date", "amount"}
        headers = {h.strip().lower() for h in (reader.fieldnames or [])}
        if not required_cols.issubset(headers):
            raise UserError(
                _("File CSV thiếu cột bắt buộc. Cần tối thiểu: date, amount (tùy chọn: ref, description, partner_name).")
            )

        rows = []
        for idx, raw_row in enumerate(reader, start=2):
            row = {(k or "").strip().lower(): (v or "").strip() for k, v in raw_row.items()}
            if not row.get("date") and not row.get("amount"):
                continue
            try:
                amount = float(row["amount"].replace(",", ""))
            except ValueError as exc:
                raise UserError(_("Dòng %s: số tiền không hợp lệ (%s).") % (idx, row.get("amount"))) from exc
            tx_date = self._parse_csv_date(row["date"])
            rows.append(
                {
                    "date": tx_date,
                    "amount": amount,
                    "bank_ref": row.get("ref", ""),
                    "description": row.get("description", ""),
                    "partner_name": row.get("partner_name", ""),
                }
            )
        return rows

    def action_import_csv(self):
        self.ensure_one()
        if self.state == "reconciled":
            raise UserError(_("Phiên đối soát đã chốt, không thể nhập thêm dữ liệu."))
        if not self.csv_file:
            raise UserError(_("Vui lòng chọn file CSV sao kê trước khi nhập."))

        csv_bytes = base64.b64decode(self.csv_file)
        parsed_rows = self._parse_csv_rows(csv_bytes)
        return self._import_statement_rows(parsed_rows)

    def _import_statement_rows(self, rows):
        self.ensure_one()
        StatementLine = self.env["erp.bank.statement.line"]

        existing_keys = set(
            StatementLine.search([("company_id", "=", self.company_id.id)]).mapped("tx_key")
        )

        created_count = 0
        skipped = 0

        for row in rows:
            tx_key = self._build_tx_key(
                tx_ref=row.get("bank_ref"),
                tx_date=row["date"],
                amount=row["amount"],
                description=row.get("description"),
            )
            if tx_key in existing_keys:
                skipped += 1
                continue

            vals_line = {
                "reconciliation_id": self.id,
                "company_id": self.company_id.id,
                "currency_id": self.currency_id.id,
                "date": row["date"],
                "amount": row["amount"],
                "bank_ref": row.get("bank_ref") or False,
                "tx_key": tx_key,
                "description": row.get("description") or False,
                "partner_name": row.get("partner_name") or False,
                "match_state": "unmatched",
            }
            try:
                with self.env.cr.savepoint():
                    StatementLine.create(vals_line)
                existing_keys.add(tx_key)
                created_count += 1
            except IntegrityError:
                skipped += 1

        vals = {
            "imported_count": self.imported_count + created_count,
            "skipped_duplicate_count": self.skipped_duplicate_count + skipped,
        }
        if self.state == "draft" and (created_count or self.line_ids):
            vals["state"] = "in_progress"
        self.write(vals)

        return {
            "imported": created_count,
            "skipped": skipped,
        }

    def _get_open_ledger_domain(self):
        self.ensure_one()
        return [
            ("company_id", "=", self.company_id.id),
            ("parent_state", "=", "posted"),
            ("reconciled", "=", False),
            ("amount_residual", "!=", 0.0),
            ("account_id.account_type", "in", ("asset_receivable", "liability_payable", "asset_cash")),
            ("date", "<=", self.date_to),
        ]

    def action_load_open_ledger_lines(self):
        self.ensure_one()
        if not (
            self.env.user.has_group("erp_accounting_student.group_accounting_staff")
            or self.env.user.has_group("erp_accounting_student.group_accounting_manager")
        ):
            raise AccessError(
                _("Chỉ Kế toán viên hoặc Kế toán trưởng mới có quyền tải danh sách bút toán mở.")
            )
        MoveLine = self.env["account.move.line"]
        MoveLine.check_access("read")
        candidates = MoveLine.search(self._get_open_ledger_domain(), order="date asc, id asc")
        self.candidate_move_line_ids = [(6, 0, candidates.ids)]
        return candidates


class ErpBankStatementLine(models.Model):
    _name = "erp.bank.statement.line"
    _description = "Chi tiết dòng sao kê ngân hàng (ACC-FR-04 / PM-36)"
    _order = "date asc, id asc"

    reconciliation_id = fields.Many2one(
        "erp.bank.reconciliation",
        string="Phiên đối soát",
        required=True,
        ondelete="cascade",
        index=True,
    )
    company_id = fields.Many2one(
        "res.company",
        string="Công ty",
        required=True,
        default=lambda self: self.env.company,
        index=True,
    )
    currency_id = fields.Many2one(
        "res.currency",
        string="Tiền tệ",
        required=True,
        default=lambda self: self.env.company.currency_id,
    )

    date = fields.Date(string="Ngày giao dịch", required=True, index=True)
    amount = fields.Monetary(string="Số tiền", currency_field="currency_id", required=True)
    bank_ref = fields.Char(string="Mã tham chiếu NH", index=True)
    tx_key = fields.Char(
        string="Khóa định danh chống trùng",
        required=True,
        readonly=True,
        copy=False,
        index=True,
    )
    description = fields.Char(string="Diễn giải")
    partner_name = fields.Char(string="Tên đối tác (từ sao kê)")

    match_state = fields.Selection(
        [
            ("unmatched", "Chưa ghép"),
            ("matched", "Đã ghép"),
            ("fee", "Phí ngân hàng"),
        ],
        string="Trạng thái đối soát",
        default="unmatched",
        required=True,
        index=True,
    )
    note = fields.Text(string="Ghi chú")

    _uniq_company_tx_key = models.Constraint(
        "UNIQUE(company_id, tx_key)",
        "Dòng sao kê ngân hàng này đã được ghi nhận trước đó trong cùng công ty.",
    )