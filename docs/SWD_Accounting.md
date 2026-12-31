# SWD — Đặc tả Phân quyền Security (G0) & UI/ACL (`ACC-FR-01`)

- **Phạm vi:** Thiết kế nhóm quyền, Record Rules (`security/`) và giao diện kế thừa `account.move` (`views/account_move_views.xml`) cho module `erp_accounting_student` (không sửa core Odoo).
- **Truy vết:** `PM-16` (Security G0) & `PM-21` (`ACC-FR-01` UI/ACL), đồng bộ tên kỹ thuật với `custom_addons/erp_accounting_student/models/account_move.py`.

---

## 1. Ma trận phân quyền Security (G0 — `PM-16`)

### 1.1. Danh sách nhóm quyền (`security/groups.xml`)

| Tên vai trò            | XML ID                                              | Mô tả & Phạm vi                                                                                   |
| :----------------------- | :-------------------------------------------------- | :--------------------------------------------------------------------------------------------------- |
| Sinh viên / Nền tảng  | `erp_accounting_student.group_student`            | Nhóm nền tảng để hiển thị các trường/giao diện mở rộng của module                      |
| Kế toán viên (KTV)    | `erp_accounting_student.group_accounting_staff`   | Lập, sửa, xóa và gửi duyệt bút toán nháp; xem bút toán `posted` để tạo điều chỉnh |
| Kế toán trưởng (KTT) | `erp_accounting_student.group_accounting_manager` | Duyệt & ghi sổ, từ chối duyệt bút toán chờ duyệt; tạo bút toán điều chỉnh             |
| Kiểm soát viên (KSV)  | `erp_accounting_student.group_accounting_auditor` | Chỉ đọc chứng từ kế toán để kiểm tra/đối soát, không được thêm/sửa/xóa           |

### 1.2. Record Rules & Chặn truy cập tầng Server (`security/rules.xml`)

Các quy tắc được thực thi ở tầng ORM/Server nên tự động chặn mọi truy cập trái quyền kể cả qua URL trực tiếp hoặc JSON-RPC/XML-RPC.

| Mã Rule (`id`)                      | Nhóm áp dụng              | `domain_force`                        | Quyền (`R / W / C / D`)       | Mục đích                                                                                          |
| :------------------------------------- | :--------------------------- | :-------------------------------------- | :------------------------------- | :--------------------------------------------------------------------------------------------------- |
| `rule_account_move_auditor_readonly` | `group_accounting_auditor` | `[(1, '=', 1)]`                       | `True / False / False / False` | KSV chỉ đọc trên `account.move`                                                                |
| `rule_account_move_staff_read_all`   | `group_accounting_staff`   | `[('company_id', 'in', company_ids)]` | `True / False / False / False` | KTV đọc toàn bộ bút toán trong công ty (gồm cả `posted` để mở form tạo điều chỉnh) |
| `rule_account_move_staff_draft_only` | `group_accounting_staff`   | `[('state', '=', 'draft')]`           | `False / True / True / True`   | KTV chỉ được tạo/sửa/xóa bút toán nháp, chặn sửa/xóa bản `posted`                    |
| `rule_account_move_multi_company`    | Toàn bộ                    | `[('company_id', 'in', company_ids)]` | Mặc định theo model           | Cô lập dữ liệu đa công ty (`multi-company`)                                                  |

---

## 2. Đặc tả Giao diện UI/ACL của `ACC-FR-01` (`PM-21`)

- **File cài đặt:** `custom_addons/erp_accounting_student/views/account_move_views.xml`
- **Cơ chế:** Kế thừa `account.view_move_form` trên model `account.move` bằng `xpath`, khai báo sau các file `security/` trong `__manifest__.py`.

### 2.1. Trường hiển thị bổ sung

| Tên trường              | Vị trí hiển thị              | Chế độ        | Mô tả & Ràng buộc                                                                     |
| :------------------------- | :------------------------------- | :--------------- | :---------------------------------------------------------------------------------------- |
| `x_review_state`         | `//header` (trước `state`) | `statusbar`    | Hiển thị 4 trạng thái `draft,submitted,approved,rejected` (nhóm `group_student`) |
| `x_approved_by`          | `//sheet/group`                | `readonly="1"` | Người phê duyệt bút toán (do backend gán khi duyệt)                               |
| `x_adjustment_origin_id` | `//sheet/group`                | `readonly="1"` | Liên kết về bút toán gốc khi tạo bút toán điều chỉnh                          |

### 2.2. Các nút hành động trên Header

| Nhãn nút                        | Hàm Python (`type="object"`)    | Nhóm được phép (`groups`) | Điều kiện hiển thị (`invisible`)               |
| :-------------------------------- | :--------------------------------- | :------------------------------- | :---------------------------------------------------- |
| `Gửi duyệt`                   | `action_submit_review`           | KTV, KTT                         | `state != 'draft' or x_review_state != 'draft'`     |
| `Duyệt & Ghi sổ`              | `action_approve_and_post`        | Chỉ KTT                         | `state != 'draft' or x_review_state != 'submitted'` |
| `Từ chối duyệt`              | `action_reject_review`           | Chỉ KTT                         | `state != 'draft' or x_review_state != 'submitted'` |
| `Tạo bút toán điều chỉnh` | `action_create_adjustment_entry` | KTV, KTT                         | `state != 'posted'`                                 |

---

# SWD — Đặc tả Dữ liệu & Pipeline AI (`ACC-AI-01` & `ACC-AI-02`)

- **Phạm vi:** Phân hệ AI nội bộ cho `erp_accounting_student` (không dùng API cloud bên thứ ba).
- **Nguồn chứng từ đối chiếu:** Sao kê ngân hàng & dòng bút toán mở (`account.move.line`), hóa đơn phải thu/phải trả (`account.move`).

## 1. ACC-AI-01 — Xếp hạng phương án đối soát ngân hàng

- **Truy vết:** `ACC-FR-06` $\rightarrow$ `ACC-MF-06` $\rightarrow$ `ACC-AC-06` (`ACC-AI-01-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 600 contexts (102 contexts tập test $\ge$ 100), 6.000 cặp có nhãn ($\ge$ 5.000), tỷ lệ hard negatives = 30% ($\ge$ 30%). Chia tập bằng `GroupSplit` theo `group_entity` và `context_id` (0% trùng thực thể giữa Train/Val/Test).
- **Quy tắc Cutoff:** Chỉ lấy bút toán mở phát sinh trước thời điểm đối soát `cutoff_ts` (`ledger_date <= cutoff_ts`).

| Nhóm trường            | Tên cột                                                                                | Kiểu dữ liệu                                         | Mô tả & Ràng buộc                                       |
| :------------------------ | :--------------------------------------------------------------------------------------- | :------------------------------------------------------ | :---------------------------------------------------------- |
| Khóa & Định danh       | `context_id`, `candidate_id`                                                         | `string`                                              | Mã dòng sao kê và mã ứng viên đối soát            |
| Phân nhóm & Cutoff      | `group_entity`, `cutoff_ts`                                                          | `string` / `ISO-8601`                               | Khóa GroupSplit (khách hàng) và mốc chốt dữ liệu    |
| Sao kê (Input)           | `stmt_date`, `stmt_currency`, `stmt_amount`, `stmt_desc`                         | `date`, `string`, `float`, `string`             | Dữ liệu dòng sao kê ngân hàng                         |
| Bút toán (Input)        | `ledger_ids`, `ledger_date`, `ledger_currency`, `ledger_amount`, `ledger_desc` | `string`, `date`, `string`, `float`, `string` | Hỗ trợ ghép 1–1 (`ID_A`) và 1–N (`ID_A,ID_B`)     |
| Đặc trưng chênh lệch | `amt_diff`, `day_diff`, `currency_match`                                           | `float`, `int`, `int (0/1)`                       | Chênh lệch tiền, chênh lệch ngày, cờ khớp tiền tệ |
| Nhãn & Ca khó           | `label`, `neg_type`, `scenario`                                                    | `int (0/1)`, `string`, `string`                   | Nhãn xác nhận và 5 nhóm ca khó + tổ hợp ca khó     |

## 2. ACC-AI-02 — Dự báo dòng tiền theo đơn vị và kịch bản

- **Truy vết:** `ACC-FR-07` $\rightarrow$ `ACC-MF-07` $\rightarrow$ `ACC-AC-07` (`ACC-AI-02-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 24 chuỗi đơn vị ($\ge$ 20) x 116 mốc tuần ($\ge$ 104). Giữ 12 mốc tuần cuối làm tập Test (`Chronological Holdout`) và 3 `rolling-origin folds` trên tập Train; không dùng random split.
- **Quy tắc Cutoff (`as-of`):** Biến ngoại sinh (`open_ar_due_asof`, `open_ap_due_asof`) chỉ tính từ hóa đơn mở đã có tại ngày chốt dự báo, tuyệt đối không dùng hóa đơn tạo sau ngày dự báo.

| Nhóm trường           | Tên cột                                                                        | Kiểu dữ liệu               | Mô tả & Ràng buộc                                                      |
| :----------------------- | :------------------------------------------------------------------------------- | :---------------------------- | :------------------------------------------------------------------------- |
| Định danh & Thời gian | `unit_id`, `week_idx`, `week_start`                                        | `string`, `int`, `date` | Mã đơn vị kế toán và mốc tuần                                     |
| Ngoại sinh tại cutoff  | `is_holiday`, `is_period_change`, `open_ar_due_asof`, `open_ap_due_asof` | `int (0/1)`, `float`      | Cờ kỳ nghỉ/đổi kỳ và công nợ đến hạn chốt tại `as_of_date` |
| Target tương lai       | `actual_inflow`, `actual_outflow`, `closing_balance`                       | `float`                     | Tổng thu, chi và số dư thực tế các tuần t+1 ... t+12               |
| Phân tách kiểm thử   | `rolling_fold`                                                                 | `int (0..3)`                | Nhãn 3 rolling-origin folds trong `cashflow_train.csv`                  |

## 3. Dịch vụ Trích xuất Snapshot Sổ cái từ Odoo 19 (`PM-23` / `FR-01 AI`)

- **Truy vết:** `ACC-FR-01` $\rightarrow$ `ACC-AI-01` (`custom_addons/erp_accounting_student/models/ai_data_extractor.py`).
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

---

# ACC-FR-01: Thiết kế mở rộng `account.move` / `account.move.line` & Vòng đời bút toán

### 1. Đối chiếu thực tế Odoo 19.0

- **Model gốc:** `account.move` (Journal Entry), `account.move.line` (Journal Item).
- **Nguyên tắc:** Không ghi đè `state` core của Odoo; không tạo bảng song song thay thế chứng từ native.
- **Sơ đồ hoạt động:** `docs/Analysis/FR-01-activity-diagram.md`.
- **XML ID tham chiếu:**
  - Form view `account.move`: `account.view_move_form`
  - List/Tree view: `account.view_move_tree`
- **Các field native quan trọng đã đối chiếu:**
  - `account.move`: `state` (Selection: `draft`, `posted`, `cancel`), `name`, `date`, `journal_id`, `company_id`, `currency_id`, `line_ids`, `reversed_entry_id`.
  - `account.move.line`: `move_id`, `account_id`, `debit`, `credit`, `balance`, `amount_currency`, `currency_id`, `date`.

### 2. Thiết kế field mở rộng (trên `account.move`)

| Field Name                 | Type                        | Mô tả & Ràng buộc                                                                                                          |
| :------------------------- | :-------------------------- | :----------------------------------------------------------------------------------------------------------------------------- |
| `x_review_state`         | Selection                   | Trạng thái duyệt riêng (`draft`, `submitted`, `approved`, `rejected`), chạy song song với `state` core.        |
| `x_approved_by`          | Many2one (`res.users`)    | Người duyệt bút toán (`readonly`, `tracking`).                                                                        |
| `x_snapshot_version`     | Integer                     | Mặc định `1`. Tăng version mỗi khi gửi duyệt lại / kiểm soát đồng thời (optimistic lock).                       |
| `x_adjustment_origin_id` | Many2one (`account.move`) | Liên kết bút toán điều chỉnh mới về bút toán gốc đã `posted` (kết hợp hoặc bổ trợ `reversed_entry_id`). |

### 3. Sơ đồ chuyển trạng thái (Song song `state` core vs `x_review_state`)

- **Tạo nháp:** `state = draft` | `x_review_state = draft`
- **Gửi duyệt:** `state = draft` | `x_review_state = submitted` (kiểm tra Nợ/Có cân đối + kỳ chưa khóa)
- **Từ chối:** `state = draft` | `x_review_state = rejected` $\rightarrow$ sửa lại $\rightarrow$ quay về `draft` (tăng `x_snapshot_version`)
- **Duyệt & Ghi sổ:** `x_review_state = approved` + gọi `action_post()` $\rightarrow$ `state = posted` (trong 1 transaction, khóa dòng chống 2 request duyệt trùng)
- **Điều chỉnh sau ghi sổ:** Cấm sửa/xóa bản `posted`; tạo bút toán mới liên kết về bản gốc qua `x_adjustment_origin_id` / `reversed_entry_id`

### 4. Ràng buộc tầng server & kiểm soát đồng thời (theo `ACC-AC-01`)

- **Cân đối Nợ/Có:** Kiểm tra tổng `debit == credit` theo `currency.rounding` ở tầng server khi gửi duyệt/ghi sổ; lệch `0.01` vượt tolerance bị chặn (`ValidationError`), không chỉ chặn ở `onchange` UI.
- **Idempotency & đồng thời:** Khóa dòng bản ghi (`SELECT ... FOR UPDATE`) và kiểm tra `x_snapshot_version` khi duyệt. Hai request duyệt cùng lúc chỉ 1 request ghi sổ và cấp số bút toán thành công trong cùng 1 transaction.
- **Bảo vệ bản đã ghi sổ:** Chặn `write()`/`unlink()` trực tiếp trên bản `state = posted`; điều chỉnh phải tạo bút toán mới có liên kết bản gốc.
- **Khóa kỳ (`locked`):** Chặn tạo mới/sửa ngày/ghi sổ vào kỳ kế toán đã khóa.
- **Maker–Checker:** Chặn người lập tự duyệt chứng từ của mình (`create_uid != env.user`).

---

# ACC-FR-02: Thiết kế Ghi nhận Công nợ từ Hóa đơn (`PM-28`, `PM-32`)

- **Truy vết:** `ACC-FR-02` $\rightarrow$ `ACC-MF-02` $\rightarrow$ `ACC-AC-02` (`PM-28` Design, `PM-32` Dev Subtask 1).
- **Sơ đồ hoạt động:** `docs/Analysis/FR-02-activity-diagram.md`, `FR-02-activity-diagram.png`.
- **Tệp mã nguồn:** `custom_addons/erp_accounting_student/models/account_move_invoice.py`.

### 1. Thiết kế mở rộng trên `account.move`

| Field Name                   | Type             | Mô tả & Ràng buộc                                                                  |
| :--------------------------- | :--------------- | :------------------------------------------------------------------------------------- |
| `x_source_invoice_id`      | Char / Reference | Mã định danh hóa đơn nguồn từ phân hệ bán hàng/mua hàng (`index=True`). |
| `x_source_invoice_version` | Integer / Char   | Phiên bản sự kiện hạch toán của hóa đơn nguồn (mặc định `1`).          |

### 2. Ràng buộc Idempotency & Xử lý ngoại lệ

- **Ràng buộc duy nhất (Unique Constraint):** Khóa duy nhất bộ `(company_id, x_source_invoice_id, x_source_invoice_version)` ở tầng cơ sở dữ liệu theo chuẩn Odoo 19 (`models.Constraint`).
- **Xử lý sự kiện gửi lặp (Idempotent Handler):** Khi tiếp nhận yêu cầu ghi nhận công nợ với cặp `(source_invoice_id, version)` đã tồn tại trong cùng `company_id`, hệ thống không tạo bút toán công nợ mới và không báo lỗi hệ thống mà truy xuất và trả về mã bút toán (`move_id` / `name`) đã ghi nhận trước đó.
- **Ngoại lệ nghiệp vụ (Subtask 2 — Sprint 3):** Khi thiếu sơ đồ tài khoản công nợ (TK 131/331) hoặc kỳ kế toán đã khóa, hệ thống giữ trạng thái treo chờ xử lý (`review_hold_reason`) thay vì tự suy đoán tài khoản; chặn sửa trực tiếp hóa đơn đã `posted` và điều hướng sang bút toán điều chỉnh.

---

# ACC-FR-03: Thiết kế Duyệt chi trả Công nợ Nhà cung cấp (`PM-29`, `PM-34`, `PM-35`)

- **Truy vết:** `ACC-FR-03` $\rightarrow$ `ACC-MF-03` $\rightarrow$ `ACC-AC-03` (`PM-29` Design, `PM-34` Dev Subtask 1, `PM-35` Dev Subtask 2).
- **Sơ đồ hoạt động:** `docs/Analysis/FR-03-activity-diagram.md`, `docs/Diagrams/FR-03-activity-diagram.png` (PR #19).
- **Tệp mã nguồn:** `custom_addons/erp_accounting_student/models/account_payment.py`, `views/account_payment_views.xml` (kế thừa `account.view_account_payment_form`).

### 1. Thiết kế mở rộng trên `account.payment`

| Field Name                    | Type                           | Mô tả & Ràng buộc                                                                                                                                                               |
| :---------------------------- | :----------------------------- | :---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `x_vendor_bill_id`          | Many2one (`account.move`)    | Liên kết hóa đơn mua hàng còn dư nợ mở trên TK 331 (`move_type='in_invoice'`, `state='posted'`, `payment_state in ('not_paid', 'partial')`, cùng `company_id`). |
| `x_bill_amount_residual`    | Monetary (Related/Computed)    | Số dư nợ còn phải trả của hóa đơn mua hàng được chọn.                                                                                                                |
| `x_disbursement_account_id` | Many2one (`account.account`) | Tài khoản chi tiền tương ứng TK 111 (Tiền mặt) hoặc TK 112 (Tiền gửi ngân hàng).                                                                                       |
| `x_payment_evidence_ref`    | Char                           | Mã bằng chứng chi / ủy nhiệm chi ngân hàng (`copy=False`).                                                                                                                 |
| `x_is_prepayment`           | Boolean                        | Cờ tách luồng khoản trả trước nhà cung cấp (không gắn trực tiếp vào hóa đơn mở).                                                                                  |
| `x_approved_by`             | Many2one (`res.users`)       | Kế toán trưởng / Người duyệt chi xác nhận lệnh chi (`readonly=True`).                                                                                                   |
| `x_review_state`            | Selection                      | Vòng đời phê duyệt chi: `draft`, `submitted`, `waiting_payment`, `approved`, `rejected`.                                                                             |

### 2. Ràng buộc Server & Kiểm soát đồng thời

- **Chặn phân bổ vượt dư nợ (`PM-34`):** Sử dụng `float_compare(amount, x_bill_amount_residual, precision_rounding=0.01) > 0` ở tầng server để ném `ValidationError` nếu số tiền đề nghị chi vượt dư nợ còn lại; đồng thời chặn việc gắn hóa đơn vào phiếu đánh dấu `x_is_prepayment = True`.
- **Maker–Checker & Hạn mức duyệt chi (`PM-35` — Sprint 3):** Chỉ Kế toán trưởng (`group_accounting_manager`) mới có quyền phê duyệt lệnh chi, kiểm tra `create_uid != env.user` và đối chiếu hạn mức duyệt chi đã cấu hình.
- **Trạng thái chờ chi (`waiting_payment`):** Nếu đã duyệt nhưng chưa có mã bằng chứng chi / xác nhận ngân hàng (`x_payment_evidence_ref`), chứng từ giữ trạng thái `waiting_payment` và chưa thực hiện đối trừ làm giảm dư nợ TK 331.
- **Chống phân bổ trùng & Race Condition:** Áp dụng ràng buộc duy nhất cho `x_payment_evidence_ref` theo công ty và khóa dòng `SELECT ... FOR UPDATE` trên dòng công nợ khi phân bổ thanh toán để đảm bảo chỉ 1 giao dịch thành công khi có 2 yêu cầu đồng thời.

---

# ACC-FR-04: Thiết kế Đối soát Sao kê Ngân hàng (`PM-30`, `PM-36`)

- **Truy vết:** `ACC-FR-04` $\rightarrow$ `ACC-MF-04` $\rightarrow$ `ACC-AC-04` (`PM-30` Design, `PM-36` Dev Subtask 1).
- **Sơ đồ hoạt động:** `FR-04-activity-diagram.png` (Mermaid spec).
- **Tệp mã nguồn:** `custom_addons/erp_accounting_student/models/bank_reconciliation.py`.

### 1. Kiến trúc Model Custom

| Model Name                  | Vai trò                                                   | Các trường & Phương thức trọng yếu                                                                                                                                                                   |
| :-------------------------- | :--------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `erp.bank.reconciliation` | Phiên / Kỳ đối soát sao kê ngân hàng theo công ty | `company_id`, `journal_id`, `date_from`, `date_to`, `skipped_duplicate_count`, `line_ids`; các hàm `action_import_csv()`, `_import_statement_rows()`, `action_load_open_ledger_lines()`. |
| `erp.bank.statement.line` | Chi tiết từng dòng giao dịch sao kê nhập từ CSV     | `reconciliation_id`, `company_id`, `date`, `amount`, `currency_id`, `reference`, `tx_key` (SHA-256), `state` (`unmatched`, `matched`).                                                   |

### 2. Ràng buộc kỹ thuật & Chuẩn Odoo 19 (`PM-36`)

- **Lọc trùng giao dịch (Idempotent Import):** Sinh khóa băm SHA-256 `tx_key` từ tổ hợp thuộc tính giao dịch sao kê; khai báo ràng buộc duy nhất `UNIQUE(company_id, tx_key)` bằng cú pháp `models.Constraint` chuẩn Odoo 19.
- **An toàn giao dịch theo từng dòng (Savepoint):** Trong vòng lặp `_import_statement_rows()`, bọc thao tác `StatementLine.create()` trong `with self.env.cr.savepoint():` và bắt `psycopg2.IntegrityError` để bỏ qua dòng trùng mà không làm sập toàn bộ batch import; tự động cộng dồn vào `skipped_duplicate_count`.
- **Kiểm soát quyền tầng Server:** Hàm `action_load_open_ledger_lines()` kiểm tra trực tiếp nhóm quyền `group_accounting_staff` hoặc `group_accounting_manager` ngay đầu phương thức (ném `AccessError` nếu trái quyền), sau đó truy vấn `account.move.line` đã `posted`, `reconciled = False` và còn số dư mở thuộc đúng `company_id`.
- **Ghép cặp & Bất biến đối soát (Subtask 2 — Sprint 3):** Hỗ trợ ghép cặp 1–1 và 1–N kèm hạch toán phí ngân hàng; kiểm tra bất biến `Tổng đã ghép + Tổng chưa ghép == Tổng sao kê` và rollback toàn bộ transaction nếu sai lệch vượt tolerance `0.01`.

---

# ACC-FR-05: Thiết kế Khóa kỳ & Lập Báo cáo Tài chính Nội bộ

- **Truy vết:** `ACC-FR-05` $\rightarrow$ `ACC-MF-05` $\rightarrow$ `ACC-AC-05`.
- **Sơ đồ hoạt động:** Đã hoàn thành Activity Diagram (TV5) trong Sprint 2; phần backend đang triển khai.

### 1. Kiến trúc thiết kế mục tiêu

- **Khóa kỳ kế toán có kiểm soát:** Quản lý kỳ kế toán theo `company_id` và khoảng thời gian; sử dụng khóa dòng `SELECT ... FOR UPDATE` khi chốt khóa kỳ để ngăn xung đột với các giao dịch đang ghi sổ dở dang.
- **Snapshot báo cáo bất biến:** Khi khóa kỳ thành công, hệ thống tổng hợp số liệu từ sổ cái đã ghi sổ (`account.move.line` với `parent_state = 'posted'`) và lưu thành bản ghi snapshot bất biến kèm mã băm SHA-256 (`report_version = 1`).
- **Mở lại kỳ có truy vết:** Chỉ Kế toán trưởng (`group_accounting_manager`) mới được mở lại kỳ đã khóa và bắt buộc nhập lý do mở kỳ; khi khóa lại sau điều chỉnh, hệ thống sinh phiên bản snapshot mới (`report_version + 1`), tuyệt đối không ghi đè dữ liệu snapshot cũ.

---

# SWD — Hạ tầng Nền tảng (`PM-15`)

### [PM-15] [G0][Infra] Dựng hạ tầng Odoo 19 + Postgres 15 & khung module `erp_accounting_student`

* **Metadata thẻ:**
  * Jira Issue: `PM-15` (Parent: `PM-13 [Gate G0] Dựng hạ tầng, khung module & chốt policy`)
  * Sprint: `PM Sprint 1` | Label: `SWD`
  * Assignee: Khánh Phạm | Reporter: Đăng Khoa Phan
  * Branch / PR nguồn: `feat/PM-15-module-skeleton` (PR `#1`)
  * Trạng thái: Done (install & upgrade không lỗi trên Odoo 19.0)

#### 1. Hạ tầng triển khai (`compose.yaml`)

* **Service `web` / Odoo:** `19.0`, mount `./custom_addons` chứa `erp_accounting_student`.
* **Service `db` / PostgreSQL:** `15`, lưu trữ dữ liệu & filestore tách biệt.
* **Nguyên tắc vận hành & bảo mật:** Không đưa mật khẩu/token/khóa thật vào repo; kiểm tra quyền tại máy chủ; các tác vụ nền/AI không gọi API cloud ngoài để thay phần tự huấn luyện.

#### 2. Cấu trúc khung module (`custom_addons/erp_accounting_student/`)

* **Manifest (`__manifest__.py`):** `'version': '19.0.1.0.0'`, `'license': 'LGPL-3'`, `'depends': ['base', 'account']`.
* **Thứ tự nạp `data`:**
  1. `security/groups.xml`
  2. `security/ir.model.access.csv`
  3. `security/rules.xml`
  4. `views/...`
