# FR-01 – Activity Diagram: Lập và duyệt bút toán

## 1. Mục tiêu

Mô hình hóa luồng lập, kiểm tra, gửi duyệt và ghi sổ bút toán thủ công trong phân hệ Accounting của Odoo.

## 2. Các bên tham gia (Swimlanes)

- **Kế toán viên (Accountant – `group_accounting_staff`):** lập bút toán nháp (`state = 'draft'`, `x_review_state = 'draft'`), nhập kỳ kế toán, sổ nhật ký và các dòng Nợ/Có; gửi duyệt (`action_submit_review`); chỉnh sửa và gửi duyệt lại khi bị từ chối; lập bút toán điều chỉnh sau khi đã ghi sổ (`action_create_adjustment_entry`).
- **Hệ thống Odoo (`models/account_move.py`):** kiểm tra quyền RBAC, trạng thái chứng từ, kỳ kế toán mở (`_check_period_open`), cân đối Nợ/Có (`_check_balanced_server` với tolerance `0.01`), tạo snapshot SHA-256 (`_build_snapshot`), khóa giao dịch (`SELECT ... FOR UPDATE`), kiểm tra quy tắc **Maker–Checker** (`create_uid != env.user`), chống duyệt trùng (`approval_idempotency_key`) và thực thi ghi sổ (`super().action_post()`).
- **Kế toán trưởng / Người phê duyệt (Approver – `group_accounting_manager`):** xem xét chứng từ ở trạng thái Chờ duyệt (`x_review_state = 'submitted'`) và quyết định **Duyệt & Ghi sổ** (`action_approve_and_post`) hoặc **Từ chối duyệt** (`action_reject_review`).

## 4. Luồng ngoại lệ (Exception Flows)

1. Kế toán viên tạo bút toán nháp (`state = 'draft'`, `x_review_state = 'draft'`), chọn kỳ kế toán, sổ nhật ký và nhập các dòng bút toán Nợ/Có.
2. Kế toán viên nhấn **Gửi duyệt** (`action_submit_review`).
3. Hệ thống kiểm tra quyền thao tác của Kế toán viên (`group_accounting_staff`) và trạng thái chứng từ (`draft` hoặc `rejected`).
4. Hệ thống kiểm tra kỳ kế toán còn mở (`_check_period_open`) và kiểm tra tổng Nợ bằng tổng Có theo quy tắc làm tròn tiền tệ (`_check_balanced_server`, tolerance `0.01`).
5. Nếu hợp lệ, hệ thống tạo snapshot dữ liệu kèm mã băm SHA-256 (`_build_snapshot`), tăng `x_snapshot_version` và chuyển bút toán sang trạng thái Chờ duyệt (`x_review_state = 'submitted'`).
6. Kế toán trưởng xem xét chứng từ và nhấn **Duyệt & Ghi sổ** (`action_approve_and_post`).
7. Hệ thống khóa bản ghi (`SELECT ... FOR UPDATE`), kiểm tra quyền phê duyệt (`group_accounting_manager`), xác minh nguyên tắc **Maker–Checker** (`create_uid != env.user`), đối chiếu toàn vẹn `review_snapshot_hash`, kiểm tra lại kỳ mở, cân đối Nợ/Có và khóa chống duyệt trùng (`approval_idempotency_key`).
8. Nếu tất cả điều kiện hợp lệ, hệ thống gọi ghi sổ (`action_post()`), cấp số hiệu bút toán vào sổ kế toán (`state = 'posted'`), đồng thời cập nhật `x_review_state = 'approved'` và ghi nhận `x_approved_by`.

- .

### E1 – Không đủ quyền hoặc vi phạm Maker–Checker

- Người dùng không thuộc `group_accounting_staff` khi gửi duyệt hoặc không thuộc `group_accounting_manager` khi duyệt/từ chối sẽ bị chặn (`AccessError`).
- Nếu Kế toán trưởng duyệt chính chứng từ do mình tạo (`create_uid == env.user`), hệ thống ném `UserError` và không ghi sổ.

### E2 – Tổng Nợ không bằng tổng Có (Lệch > 0.01)

- Hàm `_check_balanced_server()` phát hiện chênh lệch theo `currency.rounding` và ném `ValidationError`.
- Bút toán giữ nguyên trạng thái nháp/từ chối; Kế toán viên chỉnh sửa lại dòng Nợ/Có và nhấn **Gửi duyệt** lại.

### E3 – Kỳ kế toán bị khóa (`_check_period_open`)

- Khi `date <= fiscalyear_lock_date / tax_lock_date / hard_lock_date`, hệ thống ném `UserError("Kỳ kế toán đã khóa; bút toán được giữ chờ xử lý.")` tại cả bước gửi duyệt và bước phê duyệt.

### E4 – Từ chối duyệt & Gửi duyệt lại (`action_reject_review`)

- Kế toán trưởng nhấn **Từ chối duyệt** → hệ thống chuyển `x_review_state = 'rejected'` và xóa `x_approved_by`.
- Nút **Gửi duyệt** hiển thị lại (`x_review_state not in ('draft', 'rejected')` là `False`) để Kế toán viên chỉnh sửa và gửi duyệt lại ở phiên bản `x_snapshot_version` kế tiếp.

### E5 – Bảo vệ chứng từ đã ghi sổ & Lập bút toán điều chỉnh (`action_create_adjustment_entry`)

- Hàm `write()` và `unlink()` chặn mọi thao tác sửa/xóa trực tiếp chứng từ có `state == 'posted'` (`UserError`).
- Khi cần điều chỉnh, Kế toán viên/Kế toán trưởng nhấn **Tạo bút toán điều chỉnh** → hệ thống sinh bút toán đảo Nợ/Có mới ở trạng thái nháp (`x_review_state = 'draft'`) gắn liên kết `x_adjustment_origin_id = self.id` để đi qua lại quy trình duyệt chuẩn.

## 5. Điều kiện và quy tắc cần thể hiện

- Tổng Nợ phải bằng tổng Có theo accounting currency và chính sách làm tròn áp dụng.
- Người dùng phải có quyền tương ứng với từng thao tác.
- Kỳ kế toán phải còn mở tại thời điểm ghi sổ.
- Bút toán đã ghi sổ không được chỉnh sửa hoặc xóa trực tiếp theo quy tắc nghiệp vụ.
- Cần ngăn việc ghi sổ trùng cùng một chứng từ nguồn/phiên bản nếu quy tắc này áp dụng cho luồng.

## 6. Truy vết yêu cầu (Traceability)

| Mã            | Nội dung liên quan                                                                                                                |
| :------------- | :---------------------------------------------------------------------------------------------------------------------------------- |
| ACC-FR-01      | Hỗ trợ tạo và phê duyệt bút toán thủ công; bút toán đã ghi sổ xuất hiện trong sổ kế toán.                       |
| ACC-MF-01      | Luồng nghiệp vụ lập, gửi duyệt, từ chối, phê duyệt và điều chỉnh bút toán thủ công.                               |
| ACC-RQ-CORE-01 | Cân đối theo precision (`0.01`), snapshot SHA-256, `SELECT ... FOR UPDATE`, `approval_idempotency_key` và Maker–Checker. |
| ACC-AC-01      | Bút toán cân đối được ghi sổ đúng một lần; bút toán không cân đối không làm thay đổi số dư.                |

## 7. Tệp sơ đồ

- `FR-01-activity-diagram.drawio`: sơ đồ có thể chỉnh sửa bằng diagrams.net (draw.io).
- `FR-01-activity-diagram.png`: ảnh xuất từ draw.io (nếu cần xem nhanh trong GitHub).

> Ghi chú: Tên mã yêu cầu cần đối chiếu với Jira Issue Key và tài liệu yêu cầu chính thức của nhóm trước khi merge.
