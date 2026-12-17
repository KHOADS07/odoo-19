
# TV4_SWD — Đặc tả Dữ liệu & Pipeline AI (`ACC-AI-01` & `ACC-AI-02`)

- **Phạm vi:** Phân hệ AI nội bộ cho `erp_accounting_student` (không dùng API cloud bên thứ ba).
- **Nguồn chứng từ đối chiếu:** Sao kê ngân hàng & dòng bút toán mở (`account.move.line`), hóa đơn phải thu/phải trả (`account.move`).

---

## 1. ACC-AI-01 — Xếp hạng phương án đối soát ngân hàng

- **Truy vết:** `ACC-FR-06` → `ACC-MF-06` → `ACC-AC-06` (`ACC-AI-01-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 600 contexts (102 contexts tập test >= 100), 6.000 cặp có nhãn (>= 5.000), tỷ lệ hard negatives = 30% (>= 30%). Chia tập bằng `GroupSplit` theo `group_entity` và `context_id` (0% trùng thực thể giữa Train/Val/Test).
- **Quy tắc Cutoff:** Chỉ lấy bút toán mở phát sinh trước thời điểm đối soát `cutoff_ts` (`ledger_date <= cutoff_ts`).

| Nhóm trường            | Tên cột                                                                                | Kiểu dữ liệu                                         | Mô tả & Ràng buộc                                       |
| :------------------------ | :--------------------------------------------------------------------------------------- | :------------------------------------------------------ | :---------------------------------------------------------- |
| Khóa & Định danh       | `context_id`, `candidate_id`                                                         | `string`                                              | Mã dòng sao kê và mã ứng viên đối soát            |
| Phân nhóm & Cutoff      | `group_entity`, `cutoff_ts`                                                          | `string` / `ISO-8601`                               | Khóa GroupSplit (khách hàng) và mốc chốt dữ liệu    |
| Sao kê (Input)           | `stmt_date`, `stmt_currency`, `stmt_amount`, `stmt_desc`                         | `date`, `string`, `float`, `string`             | Dữ liệu dòng sao kê ngân hàng                         |
| Bút toán (Input)        | `ledger_ids`, `ledger_date`, `ledger_currency`, `ledger_amount`, `ledger_desc` | `string`, `date`, `string`, `float`, `string` | Hỗ trợ ghép 1–1 (`ID_A`) và 1–N (`ID_A,ID_B`)     |
| Đặc trưng chênh lệch | `amt_diff`, `day_diff`, `currency_match`                                           | `float`, `int`, `int (0/1)`                       | Chênh lệch tiền, chênh lệch ngày, cờ khớp tiền tệ |
| Nhãn & Ca khó           | `label`, `neg_type`, `scenario`                                                    | `int (0/1)`, `string`, `string`                   | Nhãn xác nhận và 5 nhóm ca khó + tổ hợp ca khó     |

---

## 2. ACC-AI-02 — Dự báo dòng tiền theo đơn vị và kịch bản

- **Truy vết:** `ACC-FR-07` → `ACC-MF-07` → `ACC-AC-07` (`ACC-AI-02-RQ-01..05`).
- **Quy mô & Chống Leakage (`ai_research/data_manifest.json`):** 24 chuỗi đơn vị (>= 20) x 116 mốc tuần (>= 104). Giữ 12 mốc tuần cuối làm tập Test (`Chronological Holdout`) và 3 `rolling-origin folds` trên tập Train; không dùng random split.
- **Quy tắc Cutoff (`as-of`):** Biến ngoại sinh (`open_ar_due_asof`, `open_ap_due_asof`) chỉ tính từ hóa đơn mở đã có tại ngày chốt dự báo, tuyệt đối không dùng hóa đơn tạo sau ngày dự báo.

| Nhóm trường           | Tên cột                                                                        | Kiểu dữ liệu               | Mô tả & Ràng buộc                                                      |
| :----------------------- | :------------------------------------------------------------------------------- | :---------------------------- | :------------------------------------------------------------------------- |
| Định danh & Thời gian | `unit_id`, `week_idx`, `week_start`                                        | `string`, `int`, `date` | Mã đơn vị kế toán và mốc tuần                                     |
| Ngoại sinh tại cutoff  | `is_holiday`, `is_period_change`, `open_ar_due_asof`, `open_ap_due_asof` | `int (0/1)`, `float`      | Cờ kỳ nghỉ/đổi kỳ và công nợ đến hạn chốt tại `as_of_date` |
| Target tương lai       | `actual_inflow`, `actual_outflow`, `closing_balance`                       | `float`                     | Tổng thu, chi và số dư thực tế các tuần t+1 ... t+12               |
| Phân tách kiểm thử   | `rolling_fold`                                                                 | `int (0..3)`                | Nhãn 3 rolling-origin folds trong `cashflow_train.csv`                  |
