# TV4_SWD — Đặc tả Dữ liệu & Pipeline AI (`ACC-AI-01` & `ACC-AI-02`)

- **Phạm vi:** Phân hệ AI nội bộ cho `erp_accounting_student` (không dùng API cloud bên thứ ba).
- **Nguồn chứng từ đối chiếu:** Sao kê ngân hàng & dòng bút toán mở (`account.move.line`), hóa đơn phải thu/phải trả (`account.move`).

---

## 1. ACC-AI-01 — Xếp hạng phương án đối soát ngân hàng

- **Truy vết:** `ACC-FR-06` → `ACC-MF-06` → `ACC-AC-06` (`ACC-AI-01-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 600 contexts (102 contexts tập test >= 100), 6.000 cặp có nhãn (>= 5.000), tỷ lệ hard negatives = 30% (>= 30%). Chia tập bằng `GroupSplit` theo `group_entity` và `context_id` (0% trùng thực thể giữa Train/Val/Test).
- **Quy tắc Cutoff:** Chỉ lấy bút toán mở phát sinh trước thời điểm đối soát `cutoff_ts` (`ledger_date <= cutoff_ts`).

| Nhóm trường            | Tên cột                                                                                | Kiểu dữ liệu                                         | Mô tả & Ràng buộc                                       |
| :------------------------ | :--------------------------------------------------------------------------------------- | :------------------------------------------------------ | :---------------------------------------------------------- |
| Khóa & Định danh       | `context_id`, `candidate_id`                                                         | `string`                                              | Mã dòng sao kê và mã ứng viên đối soát            |
| Phân nhóm & Cutoff      | `group_entity`, `cutoff_ts`                                                          | `string` / `ISO-8601`                               | Khóa GroupSplit (khách hàng) và mốc chốt dữ liệu    |
| Sao kê (Input)           | `stmt_date`, `stmt_currency`, `stmt_amount`, `stmt_desc`                         | `date`, `string`, `float`, `string`             | Dữ liệu dòng sao kê ngân hàng                         |
| Bút toán (Input)        | `ledger_ids`, `ledger_date`, `ledger_currency`, `ledger_amount`, `ledger_desc` | `string`, `date`, `string`, `float`, `string` | Hỗ trợ ghép 1–1 (`ID_A`) và 1–N (`ID_A,ID_B`)     |
| Đặc trưng chênh lệch | `amt_diff`, `day_diff`, `currency_match`                                           | `float`, `int`, `int (0/1)`                       | Chênh lệch tiền, chênh lệch ngày, cờ khớp tiền tệ |
| Nhãn & Ca khó           | `label`, `neg_type`, `scenario`                                                    | `int (0/1)`, `string`, `string`                   | Nhãn xác nhận và 5 nhóm ca khó + tổ hợp ca khó     |

---

## 2. ACC-AI-02 — Dự báo dòng tiền theo đơn vị và kịch bản

- **Truy vết:** `ACC-FR-07` → `ACC-MF-07` → `ACC-AC-07` (`ACC-AI-02-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 24 chuỗi đơn vị (>= 20) x 116 mốc tuần (>= 104). Giữ 12 mốc tuần cuối làm tập Test (`Chronological Holdout`) và 3 `rolling-origin folds` trên tập Train; không dùng random split.
- **Quy tắc Cutoff (`as-of`):** Biến ngoại sinh (`open_ar_due_asof`, `open_ap_due_asof`) chỉ tính từ hóa đơn mở đã có tại ngày chốt dự báo, tuyệt đối không dùng hóa đơn tạo sau ngày dự báo.

| Nhóm trường           | Tên cột                                                                        | Kiểu dữ liệu               | Mô tả & Ràng buộc                                                      |
| :----------------------- | :------------------------------------------------------------------------------- | :---------------------------- | :------------------------------------------------------------------------- |
| Định danh & Thời gian | `unit_id`, `week_idx`, `week_start`                                        | `string`, `int`, `date` | Mã đơn vị kế toán và mốc tuần                                     |
| Ngoại sinh tại cutoff  | `is_holiday`, `is_period_change`, `open_ar_due_asof`, `open_ap_due_asof` | `int (0/1)`, `float`      | Cờ kỳ nghỉ/đổi kỳ và công nợ đến hạn chốt tại `as_of_date` |
| Target tương lai       | `actual_inflow`, `actual_outflow`, `closing_balance`                       | `float`                     | Tổng thu, chi và số dư thực tế các tuần t+1 ... t+12               |
| Phân tách kiểm thử   | `rolling_fold`                                                                 | `int (0..3)`                | Nhãn 3 rolling-origin folds trong `cashflow_train.csv`                  |

---

## 3. Dịch vụ Trích xuất Snapshot Sổ cái từ Odoo 19 (`PM-23` / `FR-01 AI`)

- **Truy vết:** `ACC-FR-01` → `ACC-AI-01` (`custom_addons/erp_accounting_student/models/ai_data_extractor.py`).
- **Odoo Service:** `erp.accounting.ai.extractor.extract_open_ledger_candidates(company_id, cutoff_date, account_types=None)`.
- **Bảo mật & Chống Leakage:** Kiểm tra quyền đọc thực tế của user gọi hàm (`MoveLine.check_access('read')`, không dùng `sudo()`), cô lập theo `company_id`, chỉ lấy bút toán đã ghi sổ (`parent_state = 'posted'`), chưa đối soát (`reconciled = False`, `amount_residual != 0.0`) và có ngày hạch toán `date <= cutoff_date`.
- **Khóa phiên bản Snapshot:** Sắp xếp xác định (`date asc, id asc`) và sinh mã băm **SHA-256** (`source_hash`) trên toàn bộ danh sách `candidates`.

| Nhóm trường           | Tên cột / Khóa JSON                                                                           | Kiểu dữ liệu                           | Mô tả & Ràng buộc                                                                                                       |
| :----------------------- | :----------------------------------------------------------------------------------------------- | :---------------------------------------- | :-------------------------------------------------------------------------------------------------------------------------- |
| Metadata gói tin        | `schema_version`, `task`, `company_id`, `cutoff_date`, `record_count`, `source_hash` | `string`, `int`, `date`, `string` | Phiên bản schema (`1.0.0`), mã công ty, mốc khóa sổ và mã băm SHA-256 toàn vẹn                                |
| Định danh bút toán   | `ledger_id`, `move_id`, `move_name`, `company_id`                                        | `int`, `string`                       | ID dòng bút toán (`account.move.line`), ID và số hiệu chứng từ (`account.move`)                                 |
| Thời gian & Tài khoản | `ledger_date`, `account_code`, `account_type`                                              | `date`, `string`                      | Ngày ghi sổ (`<= cutoff_date`), mã và nhóm tài khoản (`asset_cash`, `asset_receivable`, `liability_payable`) |
| Đối tác & Giá trị   | `partner_id`, `partner_name`, `currency`, `debit`, `credit`, `amount_residual`       | `int`, `string`, `float`            | Thông tin đối tác, loại tiền tệ, số phát sinh Nợ/Có và số dư mở chưa đối soát                            |
| Diễn giải & Audit      | `description`, `write_date`                                                                  | `string`, `datetime`                  | Diễn giải gộp từ chứng từ/dòng bút toán và dấu vết cập nhật cuối cùng                                       |

### FR-01 Backend Validation & Approval Contract (custom_addons/erp_accounting_student/models/account_move.py)
- Fields chuan hoa: x_review_state (draft, submitted, approved, rejected), x_snapshot_version, x_adjustment_origin_id, x_approved_by.
- Maker-Checker va luong duyet: action_approve_and_post() chan tu phe duyet (move.create_uid == self.env.user), khoa FOR UPDATE, kiem tra hash snapshot, gan x_approved_by; ho tro action_reject_review() va action_reopen_draft().
- Kiem tra ky va can doi: _check_period_open() khong dung sudo(), _check_balanced_server() theo currency.rounding.
- Chan sua/xoa ban ghi posted: write() chan sua truong khoa va ha trang thai duyet; unlink() chan xoa posted, submitted, approved.
