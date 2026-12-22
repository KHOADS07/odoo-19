# FR-01 – Activity Diagram: Lập và duyệt bút toán

## 1. Mục tiêu

Mô hình hóa luồng lập, kiểm tra, gửi duyệt và ghi sổ bút toán thủ công trong phân hệ Accounting của Odoo.

## 2. Các bên tham gia (Swimlanes)

- **Kế toán viên (Accountant):** chọn kỳ kế toán và chứng từ nguồn; nhập các dòng Nợ/Có; gửi bút toán để phê duyệt.
- **Hệ thống Odoo:** kiểm tra quyền thao tác, kiểm tra cân đối Nợ/Có, kiểm tra trạng thái kỳ kế toán và thực hiện ghi sổ.
- **Kế toán trưởng / Người phê duyệt (Approver):** xem xét bút toán và thực hiện phê duyệt theo quyền được cấp.

## 3. Luồng chính (Main Flow)

1. Kế toán viên chọn kỳ kế toán và chứng từ nguồn.
2. Hệ thống kiểm tra người dùng có quyền tạo bút toán hay không.
3. Nếu có quyền, kế toán viên nhập các dòng bút toán Nợ/Có và thông tin liên quan.
4. Hệ thống kiểm tra tổng Nợ có bằng tổng Có theo quy tắc tiền tệ và làm tròn áp dụng hay không.
5. Nếu bút toán cân đối, hệ thống kiểm tra quyền gửi duyệt.
6. Kế toán viên gửi bút toán; hệ thống chuyển bút toán sang trạng thái chờ phê duyệt.
7. Người phê duyệt xem xét bút toán.
8. Tại thời điểm phê duyệt/ghi sổ, hệ thống kiểm tra kỳ kế toán còn mở hay không và kiểm tra quyền phê duyệt.
9. Nếu các điều kiện hợp lệ, bút toán được phê duyệt và ghi sổ (Post).
10. Hệ thống cấp số hiệu bút toán và ghi nhận bút toán vào sổ kế toán.

## 4. Luồng ngoại lệ (Exception Flows)

### E1 – Người dùng không đủ quyền

- Khi người dùng không có quyền tạo, gửi duyệt hoặc phê duyệt, hệ thống từ chối thao tác tương ứng.
- Luồng không được tiếp tục đến bước ghi sổ.

### E2 – Tổng Nợ không bằng tổng Có

- Hệ thống thông báo bút toán không cân đối.
- Bút toán không được gửi duyệt/ghi sổ.
- Kế toán viên quay lại bước nhập hoặc điều chỉnh các dòng bút toán.

### E3 – Kỳ kế toán bị khóa tại thời điểm phê duyệt

- Hệ thống không ghi sổ bút toán.
- Bút toán được giữ ở trạng thái chờ xử lý theo yêu cầu nghiệp vụ; cần xử lý kỳ kế toán theo quy trình được phép trước khi tiếp tục.
- Không tự động bỏ qua trạng thái khóa kỳ.

## 5. Điều kiện và quy tắc cần thể hiện

- Tổng Nợ phải bằng tổng Có theo accounting currency và chính sách làm tròn áp dụng.
- Người dùng phải có quyền tương ứng với từng thao tác.
- Kỳ kế toán phải còn mở tại thời điểm ghi sổ.
- Bút toán đã ghi sổ không được chỉnh sửa hoặc xóa trực tiếp theo quy tắc nghiệp vụ.
- Cần ngăn việc ghi sổ trùng cùng một chứng từ nguồn/phiên bản nếu quy tắc này áp dụng cho luồng.

## 6. Truy vết yêu cầu (Traceability)

| Mã | Nội dung liên quan |
|---|---|
| FR-01 | Hỗ trợ tạo và phê duyệt bút toán thủ công; bút toán đã ghi sổ xuất hiện trong sổ kế toán. |
| MF-01 | Luồng nghiệp vụ lập và duyệt bút toán thủ công. |
| AC-01 | Bút toán cân đối được ghi sổ đúng một lần; bút toán không cân đối không làm thay đổi số dư. |

## 7. Tệp sơ đồ

- `FR-01-activity-diagram.drawio`: sơ đồ có thể chỉnh sửa bằng diagrams.net (draw.io).
- `FR-01-activity-diagram.png`: ảnh xuất từ draw.io (nếu cần xem nhanh trong GitHub).

> Ghi chú: Tên mã yêu cầu cần đối chiếu với Jira Issue Key và tài liệu yêu cầu chính thức của nhóm trước khi merge.
