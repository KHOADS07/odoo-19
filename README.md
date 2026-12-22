
# ERP Accounting Student — Odoo 19

## 1. Giới thiệu

Dự án xây dựng và mở rộng phân hệ Accounting trên nền tảng Odoo 19, hướng đến hỗ trợ quy trình quản lý bút toán kế toán, phê duyệt chứng từ, kiểm soát quyền truy cập và ứng dụng AI trong hoạt động kế toán.

Nhóm sử dụng các model nghiệp vụ native của Odoo, đặc biệt là `account.move` và `account.move.line`, sau đó phát triển custom addon để bổ sung những chức năng chưa đáp ứng yêu cầu dự án.

## 2. Mục tiêu dự án

- Quản lý quy trình lập, kiểm tra, phê duyệt và ghi sổ bút toán.
- Đảm bảo nguyên tắc cân bằng Nợ/Có.
- Phân quyền giữa Kế toán viên, Kế toán trưởng và Kiểm soát viên.
- Kiểm soát việc chỉnh sửa bút toán sau khi ghi sổ.
- Hỗ trợ truy vết và tạo bút toán điều chỉnh.
- Nghiên cứu hai chức năng AI: đối soát ngân hàng và dự báo dòng tiền.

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

### 5.1. Quản lý và phê duyệt bút toán

Nhóm mở rộng model `account.move` với các chức năng:

- Quản lý trạng thái duyệt.
- Kiểm tra cân bằng Nợ/Có.
- Gửi chứng từ chờ phê duyệt.
- Phân tách người lập và người duyệt.
- Ghi sổ sau khi được phê duyệt.
- Lưu snapshot và mã SHA-256.
- Ngăn chỉnh sửa hoặc xóa trực tiếp bút toán đã ghi sổ.
- Tạo bút toán điều chỉnh có liên kết với bút toán gốc.

### 5.2. Phân quyền người dùng

Hệ thống định nghĩa ba nhóm:

1. Kế toán viên (`group_accounting_staff`).
2. Kế toán trưởng (`group_accounting_manager`).
3. Kiểm soát viên (`group_accounting_auditor`).

Phân quyền được thiết kế theo vai trò và phạm vi công ty, áp dụng nguyên tắc Maker–Checker.

### 5.3. Nghiên cứu AI

**ACC-AI-01 — Bank Reconciliation Ranking**

Xếp hạng các phương án ghép giữa dòng sao kê ngân hàng và bút toán kế toán dựa trên số tiền, ngày giao dịch, tiền tệ và thông tin diễn giải.

**ACC-AI-02 — Cash Flow Forecasting**

Dự báo dòng tiền theo đơn vị và kịch bản dựa trên dữ liệu thu, chi, công nợ đến hạn và số dư.

Hiện tại, pipeline dữ liệu đã được xây dựng bước đầu. Việc hoàn thành huấn luyện và đánh giá model cần được xác nhận riêng.

## 6. Tài liệu dự án

- `docs/SWR_Accounting.md`: Đặc tả yêu cầu nghiệp vụ.
- `docs/SWD_Accounting.md`: Đặc tả thiết kế phần mềm.
- `docs/SWT_Accounting.md`: Kế hoạch kiểm thử.
- `docs/Analysis/FR-01-activity-diagram.md`: Sơ đồ hoạt động lập và duyệt bút toán.
- `docs/swp/Report_W1.md`: Báo cáo tiến độ tuần 1.

## 7. Kiểm thử

Các test hiện có:

- `test_acc_fr_01.py`: Kiểm tra quy trình lập, duyệt và ghi sổ bút toán.
- `test_ai_extractor.py`: Kiểm tra dịch vụ trích xuất dữ liệu và nguyên tắc chống rò rỉ dữ liệu.

Kết quả Pass/Fail cần được xác nhận bằng log thực thi trên môi trường Odoo 19.

## 8. Trạng thái dự án

Sprint 1 đã xây dựng nền tảng tài liệu, custom addon, quy trình duyệt bút toán, cấu hình security, dịch vụ trích xuất snapshot và pipeline dữ liệu AI ban đầu.

Các chức năng còn lại sẽ tiếp tục được phát triển, kiểm thử và tích hợp trong những sprint tiếp theo.
