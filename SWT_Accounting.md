

# **[ACC-FR-05] Khóa kỳ và lập báo cáo tài chính nội bộ (ACC-MF-05)**

     **I. Thiết kế Database (Data Modeling)**

-Cần 4 bảng chính để đảm bảo tính bất biến và truy vết (auditability):

**+`Accounting_periods`** : Quản lý kỳ kế toán (`id`, `code` ví dụ "**255803"**, `start_date`, `end_date`, `status`(trạng thái) [`OPEN`, `LOCKING`, `LOCKED`, `REOPENED`], `version`, `locked_at (lúc nào?)`, `locked_by`(bởi ai) ).

**+`Period_snapshots`** : Lưu ảnh chụp số liệu bất biến (`id`, `period_id`, `version_number`tăng dần mỗi lần khóa lại,`snapshot_hash` để verify tính toàn vẹn,`created_at`,`created_by`).

**+`Period_snapshot_lines`:** Lưu chi tiết số liệu tổng hợp (hoặc JSONB/bảng phẳng tùy quy mô [chiến lược thiết kế CSDL linh hoạt; thường gặp trong Postgres]) và **bắt buộc lưu kèm `journal_entry_ids`** (hoặc bảng trung gian `snapshot_entry_mappings`) để truy vết ngược về từng bút toán gốc.

**+`Period_audit_logs`**: Lưu lịch sử thao tác (`period_id`, `action` [`LOCK`, `REOPEN`], `reason`, `performed_by`, `performed_at`, `metadata`).


       **II. Xử lý Backend – Checklist & Khóa kỳ (Chống Race Condition)**

    1. **API Kiểm tra Checklist (`GET /periods/{id}/checklist`):**

* Quét toàn bộ chứng từ thuộc kỳ đó: chứng từ nháp (draft), chứng từ lỗi validate, đối soát công nợ/ngân hàng chưa khớp.
* Trả về danh sách lỗi chia làm 2 loại: **Blocking** (bắt buộc xử lý) và  **Warning** .

    2. **Xử lý khóa kỳ (`POST /periods/{id}/lock`) bằng Transaction + Lock:**

* **Bắt buộc** kiểm tra quyền `CHIEF_ACCOUNTANT` (Kế toán trưởng).
* Mở DB Transaction:
  * Thực hiện `SELECT ... FROM accounting_periods WHERE id = :id FOR UPDATE` (Pessimistic Lock) để khóa dòng kỳ kế toán lại.
  * Kiểm tra lại `status` phải là `OPEN` hoặc `REOPENED`. Nếu đang `LOCKED` thì reject ngay.
  * Chạy lại query kiểm tra chứng từ lỗi **Blocking** ngay trong transaction. Nếu còn lỗi -> Rollback và trả về `400 Bad Request` kèm danh sách lỗi.
  * Đổi `status` sang `LOCKED`, tăng `version`.
  * Tính toán số liệu báo cáo và insert vào `period_snapshots` & `period_snapshot_lines` (lưu map tới `journal_entry_id` gốc).
  * Ghi log vào `period_audit_logs` và `COMMIT`.

     3. **Chặn ghi sổ đồng thời ở luồng hạch toán (Posting):**

* Ở **tất cả** API ghi sổ/sửa/xóa bút toán, bên trong transaction ghi sổ phải `SELECT status FROM accounting_periods WHERE id = :period_id FOR SHARE` (hoặc `FOR UPDATE` tùy DB).
* Nếu `status == 'LOCKED'`, rollback ngay và báo lỗi  ***"Kỳ kế toán đã khóa, không thể ghi sổ"*** . Nhờ cơ chế row-level lock này, hai request (1 khóa kỳ, 1 ghi sổ) đến cùng một mili-giây sẽ bị xếp hàng tuần tự, không bao giờ lọt dữ liệu.

          **III. Xuất báo cáo từ Immutable Snapshot**

Khi người dùng gọi `GET /periods/{id}/reports?snapshot_version=v1`:

- **Tuyệt đối không** query lại từ bảng bút toán live (`journal_entries`).

+ Đọc 100% từ `period_snapshots` + `period_snapshot_lines` theo đúng `snapshot_version` được chọn. Nhờ vậy, xuất lại báo cáo bao nhiêu lần cũng cho ra **kết quả giống hệt nhau**.
+ **Hỗ trợ Drill-down (truy vết):** Cung cấp API `GET /snapshots/{snapshot_id}/lines/{line_id}/entries` lấy danh sách bút toán gốc từ bảng mapping để Kế toán trưởng bấm vào số liệu là soi ngược được từng chứng từ.

           **IV. Mở lại kỳ đã khóa (Reopen Period)**

API `POST /periods/{id}/reopen`:

* Check cứng quyền  **Kế toán trưởng** .
* Validate bắt buộc trường `reason` (không cho để trống hoặc toàn khoảng trắng).
* Ghi nhận vào `period_audit_logs` (ai mở, lúc nào, lý do).
* Chuyển `status` về `REOPENED` (giữ nguyên các bản ghi `period_snapshots` cũ,  **tuyệt đối không xóa hay ghi đè** ).
* Khi Kế toán trưởng khóa kỳ lại lần nữa, hệ thống sẽ tạo bản snapshot mới với `version_number = old_version + 1`, đảm bảo giữ trọn lịch sử các phiên bản báo cáo.

# Bảng mô tả test Cases - [ACC-FR-05] Khóa kỳ và lập báo cáo tài chính nội bộ

| Mục  | Tiêu chí                   | Mô tả kịch bản kiểm thử                                                                   | Kết quả mong đợi                                                                                                                                   |
| :---- | :--------------------------- | :---------------------------------------------------------------------------------------------- | :----------------------------------------------------------------------------------------------------------------------------------------------------- |
| TC-01 | Chặn khóa kỳ              | Kỳ kế toán còn chứng từ lỗi bắt buộc chưa xử lý, Kế toán trưởng bấm Khóa kỳ. | Hệ thống chặn khóa kỳ, giữ nguyên trạng thái **OPEN**, hiển thị danh sách chứng từ lỗi cần xử lý.                              |
| TC-02 | Chống ghi sổ đồng thời  | Bắn đồng thời 1 request Khóa kỳ và 1 request Ghi sổ bút toán vào cùng một kỳ.     | Transaction khóa kỳ kiểm tra lại trạng thái; request ghi sổ bị chặn nếu kỳ đã khóa, số liệu snapshot không bị lọt bút toán.       |
| TC-03 | Snapshot bất biến          | Khóa kỳ thành công tạo Snapshot v1. Xuất báo cáo tài chính từ v1 nhiều lần.        | Kết quả các lần xuất từ cùng v1 giống hệt nhau 100%, không bị thay đổi theo dữ liệu live.                                               |
| TC-04 | Truy vết ngược            | Từ số liệu trên báo cáo xuất từ Snapshot v1, thực hiện drill-down.                    | Truy vết chính xác ngược về từng bút toán gốc đã cấu thành nên số liệu đó.                                                          |
| TC-05 | Phân quyền mở lại kỳ    | User thường (không phải Kế toán trưởng) cố tình mở lại kỳ đã khóa.              | Hệ thống từ chối truy cập (403 Forbidden / AccessError), kỳ vẫn giữ trạng thái **LOCKED**.                                             |
| TC-06 | Audit log & phiên bản mới | Kế toán trưởng mở lại kỳ đã khóa (nhập lý do), sửa chứng từ rồi khóa lại kỳ. | Hệ thống bắt buộc nhập lý do và ghi vào Audit Log; khi khóa lại sẽ sinh phiên bản báo cáo mới (v2), **không ghi đè** bản v1. |
