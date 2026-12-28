# FR-03 – Activity Diagram: Duyệt chi trả công nợ nhà cung cấp

## 1. Mục tiêu

Mô hình hóa luồng tạo đề nghị thanh toán cho nhà cung cấp, kiểm tra hạn mức và dư nợ còn mở, phê duyệt chi theo nguyên tắc Maker–Checker, xác nhận bằng chứng chi và phân bổ công nợ (`account.payment`) trong phân hệ Accounting của Odoo 19.

## 2. Các bên tham gia (Swimlanes)

- **Kế toán viên (Maker):** chọn nhà cung cấp và khoản nợ mở; nhập số tiền, tài khoản chi (`111`/`112`), ngày thanh toán và chứng từ/bằng chứng chi; gửi đề nghị chi để phê duyệt.
- **Hệ thống Odoo:** kiểm tra dư nợ còn phải trả (`tolerance 0.01`), kiểm tra quyền Maker–Checker và hạn mức duyệt chi, kiểm tra trạng thái kỳ kế toán, kiểm tra xác nhận ngân hàng/bằng chứng chi, khóa bản ghi chống phân bổ trùng và xung đột đồng thời, thực hiện ghi sổ và phân bổ công nợ.
- **Người duyệt chi / Kế toán trưởng (Checker):** xem xét đề nghị chi, chứng từ và hạn mức; thực hiện xác nhận duyệt chi (hoặc từ chối) theo quyền được cấp.

## 3. Luồng chính (Main Flow)

1. Kế toán viên chọn nhà cung cấp và khoản nợ mở (`in_invoice`, TK `331`, `state='posted'`).
2. Kế toán viên nhập số tiền, tài khoản chi (`111`/`112`), ngày thanh toán và chứng từ / mã bằng chứng chi (`ref`).
3. Hệ thống kiểm tra số tiền chi có vượt dư nợ còn phải trả hay không (theo độ chính xác tiền tệ và ngưỡng dung sai `0.01`).
4. Nếu hợp lệ, kế toán viên gửi đề nghị chi phê duyệt (`x_review_state: draft -> submitted`).
5. Người duyệt chi xem xét đề nghị chi, chứng từ và hạn mức duyệt, sau đó bấm xác nhận duyệt chi.
6. Hệ thống kiểm tra người duyệt khác người lập (Maker–Checker), đúng quyền và còn trong hạn mức duyệt chi.
7. Hệ thống kiểm tra kỳ kế toán còn mở tại thời điểm duyệt chi (`date > period_lock_date`).
8. Hệ thống kiểm tra đã có xác nhận ngân hàng / bằng chứng chi hay chưa.
9. Nếu đã có bằng chứng chi, hệ thống mở DB transaction và khóa dòng công nợ (`SELECT ... FOR UPDATE`).
10. Hệ thống kiểm tra bằng chứng chi đã được phân bổ cho khoản nợ này trước đó chưa và kiểm tra không có xung đột đồng thời (`residual` / `version` không đổi).
11. Nếu các điều kiện hợp lệ, hệ thống ghi sổ `account.payment` (`posted`), cấp số phiếu, phân bổ vào TK `331`, cập nhật dư nợ còn lại (`amount_residual`) và ghi log kiểm toán (`x_approved_by`, `mail.thread`).

## 4. Luồng ngoại lệ (Exception Flows)

### E1 – Người duyệt không đủ quyền / vi phạm Maker–Checker / vượt hạn mức (`[a]`)

- Khi người duyệt trùng người lập (`create_uid == user`), không đủ quyền phê duyệt hoặc đề nghị chi vượt hạn mức cho phép, hệ thống từ chối duyệt (`AccessError` / `x_review_state = 'rejected'`).
- Không thay đổi số dư công nợ; luồng kết thúc ở trạng thái từ chối.

### E2 – Số tiền chi vượt quá dư nợ còn phải trả (`[b]`)

- Hệ thống chặn phân bổ quá dư nợ ở tầng server (`ValidationError`).
- Yêu cầu kế toán viên điều chỉnh số tiền phân bổ hoặc tách khoản trả trước thành luồng riêng.
- Kế toán viên quay lại bước nhập số tiền và chứng từ.

### E3 – Kỳ kế toán bị khóa tại thời điểm duyệt chi

- Hệ thống không ghi sổ thanh toán (`UserError`).
- Đề nghị chi được giữ ở trạng thái `submitted`; không tự động bỏ qua trạng thái khóa kỳ.

### E4 – Chưa có xác nhận ngân hàng / bằng chứng chi (`[c]`)

- Hệ thống giữ nguyên đề nghị chi ở trạng thái chờ chi (`waiting_payment`).
- Không thực hiện phân bổ vào khoản nợ cho đến khi bổ sung xác nhận ngân hàng / bằng chứng chi hợp lệ.

### E5 – Bằng chứng chi bị phân bổ trùng (`[d]`)

- Khi cùng một bằng chứng chi đã được phân bổ cho khoản nợ này trước đó, hệ thống rollback transaction và chặn phân bổ lần 2 (idempotency / unique constraint).
- Đảm bảo không ghi giảm công nợ hai lần.

### E6 – Xung đột đồng thời khi 2 người cùng phân bổ phần nợ còn lại

- Khi 2 giao dịch cùng phân bổ phần nợ còn lại đồng thời, khóa dòng (`SELECT ... FOR UPDATE`) và kiểm tra `residual` / `version` đảm bảo chỉ 1 giao dịch thành công.
- Giao dịch còn lại bị rollback và báo lỗi conflict (`UserError`).

## 5. Điều kiện và quy tắc cần thể hiện

- Người duyệt chi phải khác người lập (Maker–Checker), có đúng quyền và đề nghị chi nằm trong hạn mức duyệt.
- Không cho phép phân bổ số tiền vượt quá phần dư nợ còn mở (ngưỡng dung sai `0.01`); khoản trả trước phải tách luồng riêng.
- Chưa có xác nhận ngân hàng / bằng chứng chi thì giữ trạng thái chờ chi.
- Một bằng chứng chi không được phân bổ hai lần vào cùng một khoản nợ.
- Khi 2 người cùng phân bổ phần nợ còn lại đồng thời: chỉ 1 giao dịch thành công, giao dịch còn lại báo conflict.
- Kỳ kế toán phải còn mở và dữ liệu phải được cô lập theo `company_id`.
- Toàn bộ kiểm tra phải thực thi ở tầng server (không chỉ ẩn nút trên giao diện UI).

## 6. Truy vết yêu cầu (Traceability)

| Mã | Nội dung liên quan |
|---|---|
| ACC-FR-03 (`PM-6`) | Hỗ trợ tạo đề nghị thanh toán cho nhà cung cấp, kiểm tra hạn mức/dư nợ, duyệt chi và bàn giao phân bổ công nợ (`account.payment`). |
| ACC-MF-03 (`PM-29`) | Luồng nghiệp vụ duyệt chi trả công nợ nhà cung cấp (Activity Diagram). |
| ACC-AC-03 | Không phân bổ vượt dư nợ còn mở; tách luồng trả trước riêng; không phân bổ trùng 1 bằng chứng chi; đồng thời 1 thành công – 1 conflict. |
| ACC-RQ-CORE-03 | Nguyên tắc kiểm soát tầng server, Maker–Checker, khóa kỳ kế toán, tolerance `0.01` và cô lập đa công ty. |

## 7. Tệp sơ đồ

- `FR-03-activity-diagram.drawio`: sơ đồ có thể chỉnh sửa bằng diagrams.net (draw.io).
- `FR-03-activity-diagram.png`: ảnh xuất từ draw.io (để xem nhanh trong GitHub và đính kèm Jira `PM-29`).

> Ghi chú: Tên mã yêu cầu đã đối chiếu với Jira Issue Key `PM-6` / `PM-29` và chính sách Gate G0 trong `docs/SWR_Accounting.md`.