# FR-05 - Activity Diagram: Khóa kỳ và lập báo cáo tài chính nội bộ

## 1. Mục tiêu

Mô hình hóa luồng nghiệp vụ cho phép Kế toán trưởng kiểm tra checklist cuối kỳ, thực hiện khóa kỳ kế toán (có chống ghi sổ đồng thời), tạo ảnh chụp số liệu bất biến (immutable snapshot), xuất báo cáo nội bộ có truy vết ngược và mở lại kỳ có ghi nhận audit log.

## 2. Sơ đồ hoạt động (Activity Diagram)

```mermaid
flowchart TD
    Start([Bắt đầu]) --> CheckRole{Quyền Kế toán trưởng?}
    CheckRole -- Không --> Reject403[Từ chối truy cập - 403 Forbidden] --> End([Kết thúc])
    CheckRole -- Có --> Action{Chọn thao tác}

    %% Luồng Khóa kỳ
    Action -- Khóa kỳ --> RunChecklist[Kiểm tra checklist chứng từ/đối soát cuối kỳ]
    RunChecklist --> HasError1{Còn lỗi Blocking?}
    HasError1 -- Có --> ShowError[Hiển thị danh sách chứng từ lỗi] --> End
    HasError1 -- Không --> BeginTx[Mở DB Transaction & Lock dòng kỳ FOR UPDATE]
    BeginTx --> ReCheck{Trạng thái OPEN/REOPENED<br/>& không còn lỗi Blocking?}
    ReCheck -- Không --> Rollback[Rollback transaction & báo lỗi] --> End
    ReCheck -- Có --> LockPeriod[Đổi trạng thái kỳ sang LOCKED, tăng version]
    LockPeriod --> CreateSnapshot[Tạo Immutable Snapshot<br/>& lưu mapping journal_entry_ids]
    CreateSnapshot --> AuditLock[Ghi Audit Log: LOCK]
    AuditLock --> CommitLock[Commit Transaction] --> ExportReport[Xuất báo cáo từ Snapshot version] --> End

    %% Luồng Mở lại kỳ
    Action -- Mở lại kỳ --> InputReason{Đã nhập lý do?}
    InputReason -- Không --> ErrReason[Báo lỗi bắt buộc nhập lý do] --> End
    InputReason -- Có --> AuditReopen[Ghi Audit Log: REOPEN + lý do]
    AuditReopen --> SetReopened[Đổi trạng thái sang REOPENED<br/>Giữ nguyên Snapshot cũ] --> End
```
