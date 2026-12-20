
**I. PHẠM VI VÀ HIỆN TRẠNG:**

Yêu cầu / luồng nền                Phần mềm và dẫn chứng cụ thể            Nguồn đối chiếu

ACC-FR-01 / ACC-MF-01         [Odoo 18: Accounting cheat sheet](https://www.odoo.com/documentation/18.0/applications/finance/accounting/get_started/cheat_sheet.html)           [Resource]()

ACC-FR-02 / ACC-MF-02         [Odoo18: Customer Invoices](https://www.odoo.com/documentation/18.0/applications/finance/accounting/customer_invoices.html)

ACC-FR-03 / ACC-MF-03         [Odoo 18: Payments](https://www.odoo.com/documentation/18.0/applications/finance/accounting/payments.html)

ACC-FR-04 / ACC-MF-04         [Odoo18: Bank reconciliation](https://www.odoo.com/documentation/18.0/applications/finance/accounting/bank/reconciliation.html)

ACC-FR-05 / ACC-MF-05         [Odoo 18: Year-end closing](https://www.odoo.com/documentation/18.0/applications/finance/accounting/reporting/year_end.html)


**II. Quy Tắc Thuế:**

- Mức quy định: 10% cho tất cả mặt hàng

III. Bảng chốt chính sách Gate G0 (tức 6 mục phải xác nhận):
---------------------------------------------------------------------

1. **Sơ dồ tài khoản (COA - Chart Of Account):**

- **Định nghĩa**: Danh sách các "ngăn kéo" dùng để phân loại tiền (ví dụ **111** là tiền mặt, **022** là tiền ngân hàng, **131** là khách hàng nợ mình).

***Lưu ý: Chờ nhóm trưởng chốt danh sách COA**

2. **Chuẩn kế toán / thuế áp dụng:**

- Định nghĩa: Nhóm đang làm theo kiểu chuẩn kế toán nào (VD: Thông tư [số bao nhiêu] của Việt Nam) và tính thuế mức nào (0%, 10%, 20% hay không chịu thuế)
- ***Chờ nhóm trưởng chốt chứ không tự ý chốt số**

3. **Mức lưu trữ (Precision & Tolerance):**

- Định nghĩa (Precision): Lưu/tính tối đa bao nhiêu chữ số sau dấu phẩy (ví dụ `2` số lẻ hay `0` số lẻ).
- Tolerance= bao nhiêu [VD: T= 0.1]: Mức chênh lệch tối đa cho phép do làm tròn (VD như hóa đơn 100.00 đồng nhưng lúc thanh toán 100.10 đồng thì vẫn tạm chấp nhận nhưng nếu lệch hơn [T= 0.1] thì chặn lại)

4. **Hạn mức duyệt chi:**

- Định nghĩa: Chống gian lận bằng nguyên tắc **"ai tạo phiếu thì không được tự duyệt chính phiếu đó"** (người lập là Maker, người duyệt là Checker)
- Gợi ý: Nhớ là làm rõ vai trò của Maker (lập/khởi tạo) và Checker (duyệt) để còn áp dụng cho những chứng từ như (hóa đơn, phiếu chi, bút toán,...)

6. **Quyền mở lại kế toán:**

- Cuối tháng thường sẽ "khóa sổ" để không ai sửa số liệu cũ. Mục này quy định **vai trò nào** (ví dụ Admin hay Kế toán trưởng) mới có quyền mở khóa ra để sửa lại.

7. **Cấu trúc Repo & Quy tắc PR:**

- ĐỊnh nghĩa: Quy định chỗ để file trên GitHub và luật nộp bài.

(VD như là addons/odoo-19/)
