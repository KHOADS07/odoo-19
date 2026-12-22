# TV3_SWD — Đặc tả Phân quyền Security (G0) & UI/ACL (`ACC-FR-01`)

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

## ACC-FR-01: Thiết kế mở rộng account.move / account.move.line & vòng đời bút toán

### 1. Đối chiếu thực tế Odoo 19.0

- **Model gốc:** `account.move` (Journal Entry), `account.move.line` (Journal Item)
- **Nguyên tắc:** Không ghi đè `state` core của Odoo; không tạo bảng song song thay thế chứng từ native.
- **XML ID tham chiếu:**
  - Form view `account.move`- "account.view_move_form"
  - List/Tree view: account.move.list - "account.view_move_tree"
- **Các field native quan trọng đã đối chiếu:**
  - `account.move`: `state` (Selection: `draft`, `posted`, `cancel`), `name`, `date`, `journal_id`, `company_id`, `currency_id`, `line_ids`, `reversed_entry_id`
  - `account.move.line`: `move_id`, `account_id`, `debit`, `credit`, `balance`, `amount_currency`, `currency_id`, `date`

### 2. Thiết kế field mở rộng (trên `account.move`):

| Field Name                 | Type                        | Mô tả & Ràng buộc                                                                                                                                                                                                              |
| :------------------------- | :-------------------------- | :--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `x_review_state`         | Selection                   | Trạng thái duyệt riêng (`draft`, `submitted`, `approved`, `rejected`), chạy song song với `state` core.                                                                                                            |
| `x_approved_by`          | Many2one (`res.users`)    | Người duyệt bút toán (readonly, tracking).                                                                                                                                                                                    |
| `x_snapshot_version`     | Integer                     | Mặc định `1`. Tăng version mỗi khi gửi duyệt lại / kiểm soát đồng thời (optimistic lock).                                                                                                                           |
| `x_adjustment_origin_id` | Many2one (`account.move`) | Liên kết bút toán điều chỉnh mới về bút toán gốc đã `posted`<br />Đề xuất dùng mới hoặc tái sử dụng reversed_entry_id của Odoo để liên kết bút toán điều chỉnh về bút toán gốc đã posted. |

### 3. Sơ đồ chuyển trạng thái (Song song `state` core vs `x_review_state`):

- **Tạo nháp:** `state = draft` | `x_review_state = draft`
- **Gửi duyệt:** `state = draft` | `x_review_state = submitted` (kiểm tra Nợ/Có cân đối + kỳ chưa khóa)
- **Từ chối:** `state = draft` | `x_review_state = rejected` -> sửa lại -> quay về `draft` (tăng `x_snapshot_version`)
- **Duyệt & Ghi sổ:** `x_review_state = approved` + gọi `action_post()` -> `state = posted` (trong 1 transaction, khóa dòng chống 2 request duyệt trùng)
- **Điều chỉnh sau ghi sổ:** Cấm sửa/xóa bản `posted`; tạo bút toán mới liên kết về bản gốc qua `x_adjustment_origin_id` / `reversed_entry_id`

### 4. Ràng buộc tầng server & kiểm soát đồng thời (theo ACC-AC-01):

- **Cân đối Nợ/Có:** Kiểm tra tổng `debit == credit` theo `currency.rounding` ở tầng server khi gửi duyệt/ghi sổ; lệch `0.01` vượt tolerance bị chặn (`UserError`), không chỉ chặn ở `onchange` UI.
- **Idempotency & đồng thời:** Khóa dòng bản ghi (`SELECT ... FOR UPDATE`) và kiểm tra `x_snapshot_version` khi duyệt. Hai request duyệt cùng lúc chỉ 1 request ghi sổ và cấp số bút toán thành công trong cùng 1 transaction.
- **Bảo vệ bản đã ghi sổ:** Chặn `write()`/`unlink()` trực tiếp trên bản `state = posted`; điều chỉnh phải tạo bút toán mới có liên kết bản gốc.
- **Khóa kỳ (`locked`):** Chặn tạo mới/sửa ngày/ghi sổ vào kỳ kế toán đã khóa.
- Chặn người lập tự duyệt chứng từ của mình: (VD: create_uid != x_approved_by)

## SWD — Thiết kế chi tiết phân hệ Kế toán (Accounting)

### [PM-15] [G0][Infra] Dựng hạ tầng Odoo 19 + Postgres 15 & khung module `erp_accounting_student`

* **Metadata thẻ:**
  * Jira Issue: `PM-15` (Parent: `PM-13 [Gate G0] Dựng hạ tầng, khung module & chốt policy`)
  * Sprint: `PM Sprint 1` | Label: `SWD`
  * Assignee: Khánh Phạm | Reporter: Đăng Khoa Phan
  * Branch / PR nguồn: `feat/PM-15-module-skeleton` (PR `#1`)
  * Trạng thái: Done (install & upgrade không lỗi trên Odoo 19.0)

#### 1. Phạm vi & ranh giới kiến trúc (theo `REQUIREMENTS.md` & `README.md`)

* **Baseline:** Odoo `19.0` + `PostgreSQL 15` (đặc tả ngày `16/12/2026`).
* **Add-on custom:** `erp_accounting_student` (chỉ là khung hạ tầng/đặc tả; chưa thay thế việc chốt edition, model/field/state/XML ID thực tế hoặc hoàn tất 5 luồng `ACC-FR-01..05` & 2 luồng AI `ACC-AI-01..02`).
* **Dependencies public:** `account` (cùng `base` ở manifest khung theo `CUSTOMIZATION.md` Mục 2).
* **Đối tượng native dự kiến:** `account.move`, `account.move.line` (không tạo bản shadow của chứng từ native; không tự tuyên bố đủ kế toán/thuế chỉ vì cài `account`).
* **Chính sách G0 bắt buộc xác nhận trước khi mở rộng nghiệp vụ:** sơ đồ tài khoản, chuẩn kế toán/thuế, hạn mức & tách người lập–duyệt, precision/tolerance, quyền mở lại kỳ.

#### 2. Hạ tầng triển khai (`compose.yaml`)

* **Service `web` / Odoo:** `19.0`, mount `./custom_addons` chứa `erp_accounting_student`.
* **Service `db` / PostgreSQL:** `15`, lưu trữ dữ liệu & filestore tách biệt, tránh giữ lock thư mục khi chuyển nhánh/đồng bộ.
* **Nguyên tắc vận hành & bảo mật:** không đưa mật khẩu/token/khóa vào repo hay bản xuất; kiểm tra quyền tại máy chủ; các tác vụ nền/AI không gọi API cloud ngoài để thay phần tự huấn luyện.

#### 3. Cấu trúc khung module (`custom_addons/erp_accounting_student/`)

* **Manifest (`__manifest__.py`):**
  * `'version'`: `'19.0.1.0.0'`
  * `'license'`: `'LGPL-3'`
  * `'depends'`: `['base', 'account']`
* **Thứ tự nạp `data` (khớp `CUSTOMIZATION.md` Mục 2):**
  1. `security/groups.xml` *(đối chiếu đường dẫn thực tế nếu đặt ở gốc/thư mục con)*
  2. `security/ir.model.access.csv`
  3. `security/rules.xml`
  4. `views/...`

#### 4. Truy vết yêu cầu & kiểm thử (DoD)

* **Truy vết:** `PM-15` → `PM-13` → nền tảng G0 cho `ACC-FR-01..05` (`ACC-MF-01..05`) và ranh giới hạ tầng cho `ACC-AI-01..02` (`ACC-MF-06..07`).
* **Checklist đã đạt:**
  * [X] Dựng `compose.yaml` (Odoo 19.0 + PostgreSQL 15) và khung `custom_addons/erp_accounting_student/`.
  * [X] `install` và `upgrade` module trên Odoo 19.0 không lỗi.
  * [X] Đối chiếu/cập nhật ngược tên field, XML ID, tham số model nếu phát sinh lệch trong PR triển khai tiếp theo.
