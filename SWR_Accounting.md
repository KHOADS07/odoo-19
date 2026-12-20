# TÀI LIỆU CHỐT CHÍNH SÁCH GATE G0 — PHÂN HỆ KẾ TOÁN ODOO 19 (`erp_accounting_student`)

## I. PHẠM VI VÀ HIỆN TRẠNG

| Mã yêu cầu / Luồng nền | Tài liệu & Dẫn chứng Odoo 19 | Phạm vi áp dụng trong dự án |
| :--- | :--- | :--- |
| **ACC-FR-01 / ACC-MF-01** | [Odoo 19: Accounting cheat sheet](https://www.odoo.com/documentation/19.0/vi/applications/finance/accounting/get_started/cheat_sheet.html) | Thiết lập hệ thống tài khoản, sổ nhật ký, kỳ kế toán và trích xuất dữ liệu sổ cái. |
| **ACC-FR-02 / ACC-MF-02** | [Odoo 19: Customer Invoices](https://www.odoo.com/documentation/19.0/applications/finance/accounting/customer_invoices.html) | Quy trình lập, kiểm tra, duyệt và ghi sổ hóa đơn bán hàng / mua hàng (`account.move`). |
| **ACC-FR-03 / ACC-MF-03** | [Odoo 19: Payments](https://www.odoo.com/documentation/19.0/applications/finance/accounting/payments.html) | Quản lý phiếu thu/chi (`account.payment`), ghi nhận thanh toán và theo dõi công nợ mở. |
| **ACC-FR-04 / ACC-MF-04** | [Odoo 19: Bank reconciliation](https://www.odoo.com/documentation/19.0/applications/finance/accounting/bank/reconciliation.html) | Đối soát sao kê ngân hàng với bút toán công nợ và xử lý chênh lệch làm tròn. |
| **ACC-FR-05 / ACC-MF-05** | [Odoo 19: Year-end closing](https://www.odoo.com/documentation/19.0/applications/finance/accounting/reporting/year_end.html) | Kiểm soát khóa sổ định kỳ (tháng/năm), kết chuyển và lập báo cáo tài chính cuối kỳ. |

---

## II. QUY TẮC THUẾ

- **Thuế suất mặc định:** Áp dụng mức **10% (GTGT)** cho toàn bộ hàng hóa, dịch vụ tiêu chuẩn phát sinh trong hệ thống.
- **Các mức thuế bổ sung (nếu có ngoại lệ):** Hỗ trợ cấu hình nhóm thuế `0%`, `5%`, `8%` và đối tượng `Không chịu thuế` trên cấu hình `account.tax` theo đúng quy định hiện hành.

---

## III. BẢNG CHỐT CHÍNH SÁCH GATE G0 (6 MỤC XÁC NHẬN)

### 1. Sơ đồ tài khoản (COA - Chart of Accounts)
- **Chuẩn áp dụng:** Hệ thống tài khoản kế toán doanh nghiệp Việt Nam ban hành kèm theo **Thông tư 200/2014/TT-BTC**.
- **Danh mục tài khoản cốt lõi (bắt buộc có trong dữ liệu mẫu & kiểm thử):**
  - **Loại 1 (Tài sản):** `111` (Tiền mặt), `112` (Tiền gửi ngân hàng), `131` (Phải thu của khách hàng), `133` (Thuế GTGT được khấu trừ).
  - **Loại 3 (Nợ phải trả):** `331` (Phải trả cho người bán), `3331` (Thuế GTGT phải nộp).
  - **Loại 5 & 6 (Doanh thu & Chi phí):** `511` (Doanh thu bán hàng và cung cấp dịch vụ), `632` (Giá vốn hàng bán), `642` (Chi phí quản lý doanh nghiệp).

### 2. Chuẩn kế toán & Thuế áp dụng
- **Chuẩn mực kế toán:** Tuân thủ chế độ kế toán doanh nghiệp Việt Nam theo **Thông tư 200/2014/TT-BTC**, hạch toán ghi sổ kép (`Debit = Credit` trên từng bút toán `account.move`).
- **Chính sách thuế:** Mặc định áp dụng thuế GTGT **10%** (tính trên giá chưa thuế), tự động hạch toán vào tài khoản `3331` (đầu ra) hoặc `1331` (đầu vào) khi chứng từ được ghi sổ (`posted`).

### 3. Mức lưu trữ (Precision & Tolerance)
- **Độ chính xác lưu trữ (Decimal Precision):** Làm tròn và lưu trữ tối đa **2 chữ số thập phân** (`0.01`) cho các trường tiền tệ (`amount_total`, `amount_residual`, `debit`, `credit`) trên cấu hình `res.currency` để đảm bảo tính nhất quán giữa dữ liệu kế toán và pipeline phân tích AI.
- **Ngưỡng dung sai đối soát (Tolerance = `0.01`):** Cho phép tự động khớp thanh toán/đối soát nếu chênh lệch làm tròn giữa hóa đơn và thanh toán nhỏ hơn hoặc bằng **`0.01`**. Mọi khoản chênh lệch vượt quá **`0.01`** sẽ bị chặn tự động khớp và chuyển sang trạng thái chờ kế toán xử lý thủ công.

### 4. Hạn mức duyệt chi & Phân tách nhiệm vụ (Maker - Checker)
Áp dụng nguyên tắc kiểm soát nội bộ **"Người lập chứng từ không được tự phê duyệt chứng từ của chính mình"** cho toàn bộ hóa đơn, phiếu thu/chi và bút toán tổng hợp:
- **Maker (Người lập — Nhóm quyền Kế toán viên `group_account_user`):**
  - Quyền hạn: Tạo mới, chỉnh sửa và gửi duyệt chứng từ ở trạng thái nháp (`draft`).
  - Giới hạn: **Không có quyền** bấm ghi sổ (`action_post`) hoặc phê duyệt chi đối với chứng từ do chính mình khởi tạo.
- **Checker (Người duyệt — Nhóm quyền Kế toán trưởng `group_account_manager`):**
  - Quyền hạn: Kiểm tra tính hợp lệ, phê duyệt và thực hiện ghi sổ chính thức (`posted`), hoặc từ chối trả về trạng thái `draft` nếu phát hiện sai sót.

### 5. Quyền khóa sổ & Mở lại kỳ kế toán
- **Khóa sổ định kỳ:** Cuối mỗi tháng/năm tài chính, hệ thống thiết lập mốc khóa sổ qua trường `period_lock_date` và `fiscalyear_lock_date`. Khi đã khóa sổ, mọi thao tác thêm, sửa, xóa hoặc hủy bút toán có ngày hạch toán `<= ngày khóa sổ` đều bị chặn hoàn toàn.
- **Thẩm quyền mở lại sổ:** Chỉ duy nhất vai trò **Kế toán trưởng (`group_account_manager`)** hoặc **Quản trị viên hệ thống (`base.group_system`)** mới có quyền thay đổi ngày khóa sổ để mở lại kỳ kế toán điều chỉnh số liệu, đồng thời hệ thống tự động ghi nhận lịch sử thay đổi (`mail.thread`) phục vụ kiểm toán.

### 6. Cấu trúc Repository & Quy tắc Pull Request (PR)
- **Cấu trúc thư mục chuẩn trên GitHub (`KHOADS07/odoo-19`):**
  - `custom_addons/erp_accounting_student/`: Mã nguồn module Odoo 19 (`models/`, `views/`, `security/`, `data/`, `tests/`).
  - `docs/`: Tài liệu phân tích, đặc tả yêu cầu (`SWR_Accounting.md`), thiết kế kỹ thuật (`SWD_Accounting.md`) và biên bản Gate G0..G4.
  - `ai_research/`: Mã nguồn nghiên cứu dữ liệu, chống rò rỉ dữ liệu (`anti-leakage` theo `cutoff_ts` / `as_of_date`) và huấn luyện mô hình AI.
- **Quy tắc nhánh (Branch) & Pull Request (PR):**
  - Cấm push trực tiếp lên nhánh `main`. Mọi thay đổi phải tách nhánh từ `main` theo quy ước: `feat/<Mã-Jira>-<mô-tả>` (tính năng) hoặc `docs/<Mã-Jira>-<mô-tả>` (tài liệu).
  - Tiêu đề PR bắt buộc gắn mã task Jira ở đầu (ví dụ: `[PM-xx] feat: ...`) để đồng bộ tự động với Jira.
  - PR chỉ được merge vào `main` sau khi vượt qua toàn bộ bộ kiểm thử đơn vị (`--test-tags /erp_accounting_student`) và được **Nhóm trưởng (Leader)** review phê duyệt.
