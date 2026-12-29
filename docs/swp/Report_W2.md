# SPRINT 2 REPORT — ERP ACCOUNTING STUDENT

**Dự án:** ERP Accounting Student
**Phân hệ:** Accounting
**Nền tảng:** Odoo 19.0
**Database:** PostgreSQL 15
**Custom Addon:** `erp_accounting_student`
**Báo cáo:** Sprint 2 — Week 2

## 1. Tổng quan Sprint 2

### 1.1. Mục tiêu

Trong Sprint 2, nhóm tổ chức chia mỗi luồng nghiệp vụ chính (`Main Flow`) thành **1 task thiết kế Activity Diagram** và **2 subtask phát triển (Dev Subtask 1 & Dev Subtask 2)**. Mục tiêu trọng tâm của Sprint 2 là hoàn thành toàn bộ phần thiết kế Activity Diagram cho 5 luồng nghiệp vụ và hoàn tất **Dev Subtask 1** (xây dựng khung dữ liệu, giao diện cơ bản và các ràng buộc lõi) trước khi chuyển giao **Dev Subtask 2** (xử lý đồng thời nâng cao, đối chiếu phức tạp và hoàn thiện tích hợp) sang Sprint 3.

Các mục tiêu cụ thể:

* Hoàn thiện bộ Activity Diagram cho cả 5 luồng nghiệp vụ (`ACC-FR-01` đến `ACC-FR-05`).
* Củng cố và rà soát luồng lập, phê duyệt và điều chỉnh bút toán thủ công (`ACC-FR-01`).
* Hoàn thành Dev Subtask 1 cho `ACC-FR-02` (ràng buộc idempotent chống nhân đôi công nợ), `ACC-FR-03` (đề nghị chi TK 331 & chặn vượt dư nợ) và `ACC-FR-04` (model phiên đối soát & import CSV lọc trùng).
* Theo dõi tiến độ triển khai Dev Subtask 1 của `ACC-FR-05` sau khi đã hoàn tất phần thiết kế Activity Diagram.
* Chuẩn hóa quy trình review PR kỹ thuật theo tiêu chuẩn Odoo 19 (`models.Constraint`, `savepoint()`, kiểm tra quyền tầng server).

### 1.2. Phạm vi yêu cầu của dự án

Theo `REQUIREMENTS.md`, dự án gồm 7 yêu cầu chức năng chính:

| Mã       | Chức năng                                                 | Trạng thái trọng tâm Sprint 2                                                                                      |
| --------- | ----------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------- |
| ACC-FR-01 | Lập và duyệt bút toán thủ công                       | Hoàn thành thiết kế & luồng lõi                                                                                  |
| ACC-FR-02 | Ghi nhận công nợ từ hóa đơn                          | Hoàn thành Activity Diagram (`PM-28`) & Dev Subtask 1 (`PM-32`)                                                  |
| ACC-FR-03 | Duyệt chi trả công nợ nhà cung cấp                    | Hoàn thành Activity Diagram (`PM-29`) & Dev Subtask 1 (`PM-34`); chuyển Dev Subtask 2 (`PM-35`) sang Sprint 3 |
| ACC-FR-04 | Đối soát sao kê ngân hàng                             | Hoàn thành Activity Diagram (`PM-30`) & Dev Subtask 1 (`PM-36`); chuyển Dev Subtask 2 sang Sprint 3             |
| ACC-FR-05 | Khóa kỳ và lập báo cáo tài chính nội bộ           | Hoàn thành Activity Diagram; đang triển khai phần Dev                                                             |
| ACC-FR-06 | Xếp hạng phương án đối soát ngân hàng bằng AI    | Duy trì dữ liệu & extractor đã dựng ở Sprint 1; ưu tiên vẽ Activity Diagram đầu Sprint 3                   |
| ACC-FR-07 | Dự báo dòng tiền theo đơn vị và kịch bản bằng AI | Duy trì pipeline dữ liệu đã dựng ở Sprint 1; ưu tiên vẽ Activity Diagram đầu Sprint 3                      |

## 2. Các công việc đã thực hiện trong Tuần 2

### 2.1. ACC-FR-01 — Lập, duyệt và điều chỉnh bút toán thủ công

* **Hiện trạng mã nguồn & thiết kế (đối chiếu từ `README.md`):**
  * Đã hoàn thiện Activity Diagram (`docs/Analysis/FR-01-activity-diagram.md`) và mở rộng model `account.move` với quy trình duyệt (`draft` $\rightarrow$ `submitted` $\rightarrow$ `approved` / `rejected`), kiểm tra cân bằng Nợ/Có ở tầng server, tách bạch người lập và người duyệt (Maker–Checker), khóa dòng `SELECT ... FOR UPDATE`, lưu snapshot kèm mã băm SHA-256, chặn sửa/xóa trực tiếp bút toán đã ghi sổ (`posted`) và tạo bút toán điều chỉnh liên kết chứng từ gốc.
  * Đã có bộ kiểm thử đơn vị nền `tests/test_acc_fr_01.py` và `tests/test_ai_extractor.py`.

### 2.2. ACC-FR-02 — Ghi nhận công nợ từ hóa đơn (`PM-28`, `PM-32`)

* **Thiết kế Activity Diagram (`PM-28` — Done):**
  * Thiết kế sơ đồ hoạt động giữa 2 swimlanes (*Kế toán viên* và *Hệ thống Odoo*), mô tả luồng hạch toán công nợ từ hóa đơn và 3 nhánh ngoại lệ: kiểm tra trùng lặp `(source_invoice_id + version)`, treo chờ xử lý khi thiếu tài khoản/khóa kỳ, và chặn sửa trực tiếp hóa đơn đã ghi sổ.
  * *Sản phẩm bàn giao:* `docs/Analysis/FR-02-activity-diagram.md`, `FR-02-activity-diagram.png`.
* **Dev Subtask 1 — Khóa duy nhất & chống nhân đôi công nợ (`PM-32` — Done):**
  * Kế thừa `account.move` (`models/account_move_invoice.py`), bổ sung cặp trường `x_source_invoice_id`, `x_source_invoice_version` kèm ràng buộc duy nhất theo `company_id`.
  * Cài đặt hàm tiếp nhận yêu cầu hạch toán đảm bảo tính idempotent (gửi lặp cùng cặp `source_invoice_id + version` trả về mã bút toán cũ, không tạo trùng và không crash).
* **Dev Subtask 2 (Chuyển sang Sprint 3):** Xử lý trạng thái treo chờ duyệt (`review_hold_reason`) khi thiếu sơ đồ tài khoản 131/331 hoặc kỳ bị khóa và điều hướng bút toán điều chỉnh.

### 2.3. ACC-FR-03 — Duyệt chi trả công nợ nhà cung cấp (`PM-29`, `PM-34`, `PM-35`)

* **Thiết kế Activity Diagram (`PM-29` — Done):**
  * Xây dựng sơ đồ 3 swimlanes (*Kế toán viên*, *Hệ thống Odoo 19*, *Người duyệt chi / Kế toán trưởng*) bao phủ đầy đủ luồng chi trả TK 331 và 4 nhánh ngoại lệ bắt buộc.
  * *Sản phẩm bàn giao:* `docs/Analysis/FR-03-activity-diagram.md`, `docs/Diagrams/FR-03-activity-diagram.png` 
* **Dev Subtask 1 — Đề nghị chi TK 331 & chặn vượt dư nợ (`PM-34` — Done):**
  * Mở rộng `account.payment` (`models/account_payment.py`) và giao diện `views/account_payment_views.xml` với các trường quản lý đề nghị chi (`x_vendor_bill_id`, `x_bill_amount_residual`, `x_disbursement_account_id`, `x_payment_evidence_ref`, `x_is_prepayment`, `x_approved_by`, `x_review_state`).
  * Cài đặt kiểm tra ở tầng server bằng `float_compare(..., precision_rounding=0.01)` chặn chi vượt dư nợ hoặc gắn hóa đơn vào khoản trả trước; kiểm chứng cài đặt sạch trên Docker Odoo 19 (0 lỗi).
* **Dev Subtask 2 (`PM-35` — Chuyển sang Sprint 3):** Hoàn thiện luồng phê duyệt Maker–Checker theo hạn mức cho Kế toán trưởng, trạng thái chờ chi (`waiting_payment`), ràng buộc duy nhất bằng chứng chi và khóa dòng `SELECT ... FOR UPDATE`.

### 2.4. ACC-FR-04 — Đối soát sao kê ngân hàng (`PM-30`, `PM-36`)

* **Thiết kế Activity Diagram (`PM-30` — Done):**
  * Thiết kế sơ đồ 2 swimlanes (*Kế toán viên*, *Hệ thống Odoo*) bao gồm toàn bộ quy trình đối soát và 3 nhánh ngoại lệ (lọc trùng sao kê, ghép nhóm 1–N kèm phí ngân hàng, kiểm tra bất biến tổng sao kê và rollback).
  * *Sản phẩm bàn giao:* Mã nguồn Mermaid và ảnh `FR-04-activity-diagram.png`.
* **Dev Subtask 1 — Model phiên đối soát & tự động lọc dòng trùng (`PM-36` — Done / Đã chỉnh sửa theo Review PR #27):**
  * Xây dựng 2 model `erp.bank.reconciliation` và `erp.bank.statement.line`, cài đặt import CSV (`action_import_csv`), lọc bỏ giao dịch trùng qua mã băm SHA-256 (`tx_key`) và truy vấn bút toán mở (`action_load_open_ledger_lines`).
  * **Hoàn thiện các chỉnh sửa sau vòng review của Nhóm trưởng:** xử lý conflict tại `models/__init__.py`, chuyển `_sql_constraints` sang `models.Constraint` chuẩn Odoo 19, thêm kiểm tra quyền ngay đầu hàm `action_load_open_ledger_lines()` và bọc `StatementLine.create()` trong `savepoint()` kèm bắt `IntegrityError` theo từng dòng.
* **Dev Subtask 2 (Chuyển sang Sprint 3):** Xác nhận ghép cặp đối soát 1–1 / 1–N kèm phí ngân hàng, kiểm tra bất biến tổng sao kê và xuất danh sách giao dịch tồn chưa ghép.

### 2.5. ACC-FR-05 — Khóa kỳ và lập báo cáo tài chính nội bộ

* **Thiết kế Activity Diagram (Done):** Thành viên phụ trách (TV5) đã hoàn thiện và gửi sơ đồ Activity Diagram mô tả luồng khóa kỳ kế toán, mở lại kỳ có kiểm soát và tổng hợp báo cáo tài chính nội bộ.
* **Phát triển Backend (In Progress):** Đang trong quá trình triển khai code backend cho Dev Subtask 1 (model quản lý kỳ khóa và kiểm tra điều kiện khóa kỳ); phần snapshot báo cáo bất biến và mở lại kỳ tạo version mới sẽ được hoàn thiện tiếp trong Sprint 3.

## 3. Đánh giá tiến độ hoàn thành

### 3.1. Tiến độ Sprint 2 (Tuần 2 — Theo kế hoạch chia 1 Design + 2 Dev Subtasks/luồng)

| Hạng mục                    |   Thiết kế (Activity Diagram)   |      Dev Subtask 1 (Lõi & Chống trùng)      |     Dev Subtask 2 (Nâng cao & Tích hợp)     | Mức độ đạt mục tiêu Sprint 2 |
| ----------------------------- | :-------------------------------: | :--------------------------------------------: | :---------------------------------------------: | :---------------------------------: |
| **ACC-FR-01**           |               Done               |                      Done                      |                chuyển Sprint 3                |                100%                |
| **ACC-FR-02**           |         Done (`PM-28`)         |                Done (`PM-32`)                |                Chuyển Sprint 3                |                100%                |
| **ACC-FR-03**           |         Done (`PM-29`)         |                Done (`PM-34`)                |          Chuyển Sprint 3 (`PM-35`)          |                100%                |
| **ACC-FR-04**           |         Done (`PM-30`)         |                Done (`PM-36`)                |                Chuyển Sprint 3                |                100%                |
| **ACC-FR-05**           |               Done               |        Đang triển khai (In Progress)        |                Chuyển Sprint 3                |                 60%                 |
| **Tổng kết Sprint 2** | **5/5 luồng hoàn thành** | **4/5 luồng hoàn thành, 1 đang dev** | **Chuyển sang Sprint 3 theo kế hoạch** | **~92% mục tiêu Sprint 2** |

### 3.2. Tiến độ toàn bộ dự án (Cập nhật lũy kế)

| Yêu cầu | Tình trạng hiện tại                                                                              | Ước lượng |
| --------- | ---------------------------------------------------------------------------------------------------- | ------------: |
| ACC-FR-01 | Hoàn thành Design, Dev Subtask 1 & bộ test nền; hoàn thiện nốt phần bổ sung                 |           80% |
| ACC-FR-02 | Hoàn thành Design (`PM-28`) & Dev Subtask 1 (`PM-32`); Dev Subtask 2 sang Sprint 3             |           65% |
| ACC-FR-03 | Hoàn thành Design (`PM-29`) & Dev Subtask 1 (`PM-34`); Dev Subtask 2 (`PM-35`) sang Sprint 3 |           65% |
| ACC-FR-04 | Hoàn thành Design (`PM-30`) & Dev Subtask 1 (`PM-36`); Dev Subtask 2 sang Sprint 3             |           65% |
| ACC-FR-05 | Hoàn thành Design; đang triển khai Dev Subtask 1                                                 |           30% |
| ACC-FR-06 | Có dữ liệu và extractor hỗ trợ (`ai_data_extractor.py`), chưa vẽ Diagram & train model     |           25% |
| ACC-FR-07 | Có dữ liệu và pipeline ban đầu, chưa vẽ Diagram & train model                                |           20% |

**Tiến độ toàn bộ dự án ước lượng: khoảng 50%.**

## 4. Những vấn đề còn tồn tại & Rủi ro

1. **Độ trễ phần Dev Subtask 1 của `ACC-FR-05` và cập nhật từ `ACC-FR-01`:** `ACC-FR-05` đã xong phần thiết kế nhưng phần code backend đang triển khai chậm hơn các luồng khác, cần chốt sớm PR đầu tiên để không ảnh hưởng đến việc kiểm tra kỳ khóa liên thông với `ACC-FR-01` và `ACC-FR-02`.
2. **Lộ trình kiểm thử tự động (`tests/`) dồn về cuối dự án:** Nhóm chủ trương hoàn thiện thiết kế và phát triển tính năng trước rồi mới viết bộ kiểm thử tự động tập trung ở giai đoạn cuối. Để tránh rủi ro xung đột hoặc lỗi cài đặt khi merge nhiều nhánh, các PR trong Sprint 3 vẫn phải kiểm tra cài đặt/upgrade sạch module trước khi gộp vào `main`.
3. **Đồng bộ phân quyền (`security/ir.model.access.csv` và `security/rules.xml`):** Cần rà soát và gộp đầy đủ quyền ACL/Record Rules cho các model mới (`erp.bank.reconciliation`, `erp.bank.statement.line`, `account.payment` mở rộng, model khóa kỳ) khi tích hợp tất cả PR vào nhánh `main`.
4. **Chưa chốt sơ đồ luồng tích hợp AI (`ACC-FR-06`, `ACC-FR-07`):** Cần hoàn thành Activity Diagram cho 2 luồng AI ngay đầu Sprint 3 để thống nhất kiến trúc lưu vết snapshot, ngưỡng `abstained` và cơ chế phê duyệt của người dùng trước khi triển khai tích hợp.

## 5. Kế hoạch Sprint 3

### 5.1. Mục tiêu Sprint 3

Sprint 3 tập trung vào hai trọng tâm chính: **(1)Tìm hiểu và bắt đầu thiết kế Activity Diagram cho 2 luồng AI (`ACC-FR-06` và `ACC-FR-07`)** để chốt kiến trúc tích hợp trước khi lập trình, và **(2) triển khai Dev Subtask 2 của 5 luồng nghiệp vụ kế toán nền (`ACC-FR-01` đến `ACC-FR-05`)**.

Riêng hạng mục viết bộ kiểm thử tự động (`Unit Test`, `Security Test` và `Integration Test`) sẽ được nhóm quy hoạch thực hiện tập trung ở **giai đoạn sau** sau khi các luồng chức năng và tích hợp AI đã hoàn thiện đầy đủ.

Ưu tiên triển khai trong Sprint 3:

1. **Thiết kế Activity Diagram cho 2 luồng AI (`ACC-FR-06` & `ACC-FR-07`):** Mô hình hóa rõ tương tác giữa Người dùng, Hệ thống Odoo và AI Worker nội bộ, cơ chế chốt snapshot tại `cutoff`, trạng thái `abstained` và nguyên tắc con người xác nhận (không tự động ghi sổ).
2. **Chốt các đầu việc chuyển tiếp từ Sprint 2:** Hoàn tất Dev Subtask 1 của `ACC-FR-05` và gộp phần bổ sung cuối cùng của `ACC-FR-01`.
3. **Triển khai hoàn chỉnh Dev Subtask 2 cho cả 5 luồng nghiệp vụ (`ACC-FR-01` đến `ACC-FR-05`).**
4. **Khởi động huấn luyện mô hình AI baseline (`ACC-AI-01`, `ACC-AI-02`):** Đánh giá metric offline trên tập test độc lập đã khóa chống rò rỉ dữ liệu (`cutoff_date`), chuẩn bị checkpoint cho giai đoạn tích hợp cuối kỳ.
5. **Duy trì kiểm tra cài đặt sạch (`install/upgrade`) trên từng PR:** Đảm bảo nhánh `main` luôn ổn định dù chưa triển khai full bộ test case tự động trong Sprint 3.

### 5.2. Danh sách công việc trọng tâm Sprint 3

| Luồng / Hạng mục                              | Nội dung thực hiện trong Sprint 3                                                                                                                                                                    | Tiêu chí hoàn thành (DoD Sprint 3)                                                                                      | Ưu tiên |
| ------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------- | --------- |
| **ACC-FR-06 & FR-07 (Design AI)**          | Vẽ Activity Diagram và viết đặc tả luồng cho Xếp hạng đối soát ngân hàng (`ACC-FR-06`) và Dự báo dòng tiền (`ACC-FR-07`)                                                         | Hoàn thiện file đặc tả `.md` và ảnh sơ đồ `.png` cho cả 2 luồng AI, rõ ranh giới snapshot & quyền duyệt | Critical  |
| **ACC-FR-01 (Dev Subtask 2)**              | Chốt báo cáo cập nhật, hoàn thiện nút mở lại bản nháp (`action_reopen_draft`) và giao diện kiểm soát trên Form View                                                                  | Code merge sạch vào `main`, cài đặt/upgrade 0 lỗi                                                                   | High      |
| **ACC-FR-02 (Dev Subtask 2)**              | Hoàn thiện luồng treo chờ xử lý (`review_hold_reason`) khi thiếu TK 131/331 hoặc kỳ bị khóa và điều hướng bút toán điều chỉnh                                                    | Xử lý đầy đủ các nhánh ngoại lệ trên giao diện & server                                                         | High      |
| **ACC-FR-03 (Dev Subtask 2 — `PM-35`)** | Hoàn thiện duyệt Maker–Checker theo hạn mức cho Kế toán trưởng, trạng thái chờ chi (`waiting_payment`), ràng buộc duy nhất bằng chứng chi và khóa dòng `SELECT ... FOR UPDATE` | Chặn phân bổ trùng bằng chứng chi & xử lý xung đột đồng thời đúng đặc tả                                  | Critical  |
| **ACC-FR-04 (Dev Subtask 2)**              | Hoàn thiện xác nhận ghép cặp đối soát 1–1 / 1–N kèm phí ngân hàng, kiểm tra bất biến tổng sao kê (rollback khi lệch) và xuất danh sách tồn chưa ghép                         | Luồng đối soát chạy thông suốt từ import CSV đến chốt phiên                                                     | High      |
| **ACC-FR-05 (Dev Subtask 1 & 2)**          | Hoàn tất model khóa kỳ (`SELECT ... FOR UPDATE`), sinh snapshot báo cáo tài chính bất biến (SHA-256) và cơ chế mở lại kỳ có lý do tạo version mới                                 | Khóa/mở kỳ hoạt động ổn định, không ghi đè snapshot báo cáo cũ                                               | Critical  |
| **ACC-AI-01 & 02 (Model Training)**        | Huấn luyện mô hình baseline & mô hình chính trên bộ dữ liệu nội bộ (`ai_research/data/`), ghi nhận metric đánh giá và lưu checkpoint                                               | Có script huấn luyện tái lập được (fixed seed) và báo cáo metric offline                                         | Medium    |

### 5.3. Lộ trình giai đoạn sau 

* **Tích hợp AI end-to-end vào Odoo:** Xây dựng model đề nghị AI (`erp.accounting.ai.proposal`), kết nối checkpoint đã huấn luyện với dữ liệu snapshot thực tế của Odoo.
* **Triển khai toàn diện bộ kiểm thử tự động (`tests/`):** Viết đầy đủ các bộ `TransactionCase` cho `ACC-FR-02` $\rightarrow$ `ACC-FR-05`, kiểm thử phân quyền đa công ty (RBAC) và 30 ca tích hợp cho mỗi luồng AI; xuất toàn bộ log `Pass` phục vụ nghiệm thu.

## 6. Kết luận

Kết thúc Tuần 2 của Sprint 2, nhóm đã hoàn thành **100% phần thiết kế Activity Diagram cho cả 5 luồng nghiệp vụ nền (`ACC-FR-01` đến `ACC-FR-05`)** và hoàn tất **Dev Subtask 1** cho 4/5 luồng (`ACC-FR-01` đến `ACC-FR-04`), đáp ứng đúng lộ trình phân chia đầu việc của Sprint 2.

Trong **Sprint 3**, nhóm sẽ ưu tiên hoàn thành **Activity Diagram cho 2 luồng AI (`ACC-FR-06` và `ACC-FR-07`)** song song với việc triển khai dứt điểm **Dev Subtask 2 của cả 5 luồng nghiệp vụ kế toán** và huấn luyện mô hình AI baseline. Toàn bộ bộ kiểm thử tự động và tích hợp end-to-end sẽ được thực hiện tập trung ở giai đoạn sau ngay sau khi hoàn tất đầy đủ các chức năng nghiệp vụ.
