# FR-02 - Activity Diagram: Ghi nhận công nợ từ hóa đơn (ACC-MF-02)

## 1. Mục tiêu
Mô hình hóa luồng kiểm tra, gửi duyệt và ghi nhận công nợ từ hóa đơn trong phân hệ Accounting của Odoo.

## 2. Sơ đồ hoạt động
![ACC-MF-02 Activity Diagram](../Diagrams/FR-02-activity-diagram.png)

## 3. Luồng ngoại lệ chính
- Trùng `(source_invoice_id, version)`: trả mã công nợ đã có.
- Hóa đơn đã ghi sổ & bị yêu cầu sửa: chặn sửa trực tiếp, điều hướng lập bút toán điều chỉnh.
- Thiếu tài khoản hoặc kỳ khóa: treo chờ xử lý (không suy đoán).
