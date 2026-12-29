# ERP Accounting Student — Odoo 19

## 1. Giới thiệu

Dự án xây dựng và mở rộng phân hệ Accounting trên nền tảng Odoo 19, hướng đến hỗ trợ quy trình quản lý bút toán kế toán, phê duyệt chứng từ, kiểm soát quyền truy cập và ứng dụng AI trong hoạt động kế toán.

Nhóm sử dụng các model nghiệp vụ native của Odoo, đặc biệt là `account.move` và `account.move.line`, sau đó phát triển custom addon để bổ sung những chức năng chưa đáp ứng yêu cầu dự án.

## 2. Mục tiêu dự án

* Quản lý quy trình lập, kiểm tra, phê duyệt và ghi sổ bút toán (`ACC-FR-01`).
* Đảm bảo nguyên tắc cân bằng Nợ/Có và kiểm soát chỉnh sửa bút toán sau khi ghi sổ.
* Ghi nhận công nợ từ hóa đơn với cơ chế chống nhân đôi dữ liệu (`ACC-FR-02`).
* Quản lý đề nghị và phê duyệt chi trả công nợ nhà cung cấp theo nguyên tắc Maker–Checker (`ACC-FR-03`).
* Đối soát sao kê ngân hàng tự động phát hiện giao dịch trùng (`ACC-FR-04`).
* Kiểm soát khóa kỳ kế toán và lập báo cáo tài chính nội bộ (`ACC-FR-05`).
* Phân quyền chặt chẽ giữa Kế toán viên, Kế toán trưởng và Kiểm soát viên theo phạm vi đa công ty.
* Nghiên cứu hai chức năng AI: xếp hạng phương án đối soát ngân hàng (`ACC-AI-01`) và dự báo dòng tiền (`ACC-AI-02`).

## 3. Công nghệ sử dụng

| Công nghệ   | Vai trò                           |
| ------------- | ---------------------------------- |
| Odoo 19       | Nền tảng ERP                     |
| PostgreSQL    | Hệ quản trị cơ sở dữ liệu   |
| Python        | Backend và xử lý nghiệp vụ    |
| XML           | Khai báo giao diện và dữ liệu |
| Odoo ORM      | Tương tác với dữ liệu        |
| NumPy, Pandas | Xây dựng pipeline dữ liệu AI   |
| Git/GitHub    | Quản lý mã nguồn               |
| Docker        | Môi trường triển khai          |

## 4. Cấu trúc dự án

- `custom_addons/`: Chứa module Accounting do nhóm phát triển.
- `ai_research/`: Chứa mã nguồn tạo dữ liệu và chia tập dữ liệu phục vụ nghiên cứu AI.
- `docs/`: Chứa tài liệu yêu cầu, thiết kế, kiểm thử và báo cáo sprint.

### Custom addon

`custom_addons/erp_accounting_student/`

- `models/`: Xử lý nghiệp vụ và mở rộng model Odoo.
- `views/`: Mở rộng giao diện.
- `security/`: Khai báo nhóm quyền và quy tắc truy cập.
- `demo/`: Dữ liệu mẫu.
- `tests/`: Kiểm thử tự động.
- `__manifest__.py`: Khai báo thông tin module và dependencies.

## 5. Các chức năng chính

### 5.1. Quản lý và phê duyệt bút toán thủ công (`ACC-FR-01`)

Mở rộng model `account.move` với các chức năng:

* Quản lý trạng thái duyệt (`draft` $\rightarrow$ `submitted` $\rightarrow$ `approved` / `rejected`).
* Kiểm tra cân bằng Nợ/Có ở tầng server và điều kiện kỳ kế toán mở.
* Phân tách người lập và người duyệt (Maker–Checker), khóa dòng `SELECT ... FOR UPDATE` chống duyệt trùng.
* Lưu snapshot và mã băm SHA-256; ngăn chỉnh sửa hoặc xóa trực tiếp bút toán đã ghi sổ (`posted`).
* Tạo bút toán điều chỉnh có liên kết với bút toán gốc (`x_adjustment_origin_id`).

### 5.2. Ghi nhận công nợ từ hóa đơn (`ACC-FR-02`)

Mở rộng model `account.move` (`account_move_invoice.py`):

* Lưu vết nguồn hóa đơn và phiên bản (`x_source_invoice_id`, `x_source_invoice_version`) kèm ràng buộc duy nhất theo `company_id`.
* Đảm bảo tính idempotent khi nhận lặp sự kiện hạch toán (trả về mã bút toán đã ghi nhận, không tạo trùng).

### 5.3. Duyệt chi trả công nợ nhà cung cấp (`ACC-FR-03`)

Mở rộng model `account.payment` (`account_payment.py`):

* Liên kết hóa đơn mua hàng còn dư nợ mở trên TK 331 (`in_invoice`, trạng thái `posted`, chưa thanh toán đủ).
* Kiểm soát số tiền chi không vượt dư nợ còn lại với sai số `0.01` (`float_compare`) và tách riêng luồng khoản trả trước (`x_is_prepayment`).
* Quản lý trạng thái đề nghị chi (`draft`, `submitted`, `waiting_payment`, `approved`, `rejected`) và thông tin chứng từ/tài khoản chi (`111`/`112`).

### 5.4. Đối soát sao kê ngân hàng (`ACC-FR-04`)

Xây dựng bộ model `erp.bank.reconciliation` và `erp.bank.statement.line` (`bank_reconciliation.py`):

* Nhập dữ liệu sao kê ngân hàng từ tệp CSV theo phiên/kỳ đối soát.
* Tự động sinh khóa định danh SHA-256 (`tx_key`) kết hợp ràng buộc duy nhất theo chuẩn Odoo 19 (`models.Constraint`) và `savepoint()` để lọc bỏ giao dịch trùng lặp.
* Truy vấn danh sách bút toán sổ cái mở (`account.move.line`) phục vụ đối chiếu công nợ.

### 5.5. Khóa kỳ và lập báo cáo nội bộ (`ACC-FR-05`)

* Đã hoàn thiện thiết kế quy trình (Activity Diagram) cho luồng khóa kỳ, mở lại kỳ có kiểm soát và chốt số liệu báo cáo nội bộ; phần hiện thực backend đang được triển khai.

### 5.6. Phân quyền người dùng

Hệ thống định nghĩa ba nhóm vai trò chính:

1. Kế toán viên (`group_accounting_staff`).
2. Kế toán trưởng (`group_accounting_manager`).
3. Kiểm soát viên (`group_accounting_auditor`).

Phân quyền được thiết kế theo vai trò và phạm vi từng công ty (`company_ids`), áp dụng nguyên tắc Maker–Checker và kiểm tra quyền trực tiếp ở tầng server.

### 5.7. Nghiên cứu AI

**ACC-AI-01 — Bank Reconciliation Ranking**

Xếp hạng các phương án ghép giữa dòng sao kê ngân hàng và bút toán kế toán dựa trên số tiền, ngày giao dịch, tiền tệ và thông tin diễn giải.

**ACC-AI-02 — Cash Flow Forecasting**

Dự báo dòng tiền theo đơn vị và kịch bản dựa trên dữ liệu thu, chi, công nợ đến hạn và số dư.

Hiện tại, pipeline dữ liệu đã được xây dựng bước đầu. Việc hoàn thành huấn luyện và đánh giá model cần được xác nhận riêng.

## 6. Tài liệu dự án

* `docs/SWR_Accounting.md`: Đặc tả yêu cầu nghiệp vụ.
* `docs/SWD_Accounting.md`: Đặc tả thiết kế phần mềm.
* `docs/SWT_Accounting.md`: Kế hoạch kiểm thử.
* `docs/Analysis/FR-01-activity-diagram.md` .. `FR-05-activity-diagram.md`: Sơ đồ hoạt động của 5 luồng nghiệp vụ kế toán.
* `docs/swp/Report_W1.md`: Báo cáo tiến độ Sprint 1 — Tuần 1.
* `docs/swp/Report_W2.md`: Báo cáo tiến độ Sprint 2 — Tuần 2.

## 7. Kiểm thử

Các test hiện có:

- `test_acc_fr_01.py`: Kiểm tra quy trình lập, duyệt và ghi sổ bút toán.
- `test_ai_extractor.py`: Kiểm tra dịch vụ trích xuất dữ liệu và nguyên tắc chống rò rỉ dữ liệu.

Kết quả Pass/Fail cần được xác nhận bằng log thực thi trên môi trường Odoo 19.

## 8. Trạng thái dự án

**Sprint 1** đã xây dựng nền tảng tài liệu, custom addon, quy trình duyệt bút toán, cấu hình security, dịch vụ trích xuất snapshot và pipeline dữ liệu AI ban đầu.

Các chức năng còn lại sẽ tiếp tục được phát triển, kiểm thử và tích hợp trong những sprint tiếp theo.

**Sprint 2:** Hoàn thiện thiết kế Activity Diagram cho toàn bộ 5 luồng nghiệp vụ (`ACC-FR-01` đến `ACC-FR-05`) và hoàn thành các subtask phát triển cốt lõi giai đoạn 1 cho `ACC-FR-01`, `ACC-FR-02`, `ACC-FR-03`, `ACC-FR-04`.
