# TEST PLAN — ERP Accounting Student (Odoo 19)

- **Phiên bản:** v0.1 (G0 - Khung kế hoạch kiểm thử)
- **Jira Task:** PM-18
- **Module:** `erp_accounting_student`

## 1. Mục tiêu & Phạm vi
- Kiểm thử phân quyền (RBAC) cho 3 vai trò:
  - Kế toán viên (`group_accounting_staff`)
  - Kế toán trưởng (`group_accounting_manager`)
  - Kiểm soát viên (`group_accounting_auditor`)
- Kiểm thử cô lập dữ liệu đa công ty (`company_id` / `company_ids`) giữa Công ty Mẫu A và Công ty Mẫu B.
- Kiểm thử các yêu cầu nghiệp vụ kế toán `ACC-FR-01` → `ACC-FR-07` và phân hệ AI (`ACC-AI-01`, `ACC-AI-02` theo `docs/SWD_Accounting.md`).

## 2. Dữ liệu kiểm thử (Master Data)
| Vai trò | Login | Mật khẩu (local QA) | Công ty | Nhóm quyền |
| :--- | :--- | :--- | :--- | :--- |
| User A (KTV) | `qa_user_a` | `QaUserA@2026` | Công ty Mẫu A | `group_accounting_staff` |
| User B (KTT) | `qa_user_b` | `QaUserB@2026` | Công ty Mẫu B | `group_accounting_manager` |
| User C (KSV) | `qa_auditor` | `QaAuditor@2026` | Công ty Mẫu A | `group_accounting_auditor` |

- **Tài khoản mẫu:** `111199` (Tiền mặt A), `131199` (Phải thu A), `111299` (Tiền mặt B).
- **Khách hàng mẫu:** Khách hàng Mẫu A (QA), Khách hàng Mẫu B (QA).
- **Dữ liệu AI:** Tham chiếu `ai_research/data_manifest.json` (`ai_research/data/recon_test.csv`, `ai_research/data/cashflow_test.csv`).

## 3. Chiến lược kiểm thử
- **Unit & Security Test:** Viết bằng `TransactionCase` của Odoo trong `custom_addons/erp_accounting_student/tests/`.
- **Manual / UAT Test:** Kiểm tra giao diện, luồng tạo/duyệt chứng từ, phân quyền theo từng user.
- **AI Evaluation Test:** Kiểm tra chống rò rỉ dữ liệu (data leakage) và quy tắc `cutoff_ts` theo `docs/SWD_Accounting.md`.

## 4. Danh mục Test Case dự kiến
| Mã TC | Nhóm | Mô tả | User | Kết quả mong đợi | Trạng thái |
| :--- | :--- | :--- | :--- | :--- | :--- |
| TC-SEC-01 | RBAC | KSV thử tạo hoặc sửa bút toán | `qa_auditor` | Bị từ chối quyền (`AccessError`) | Planned |
| TC-SEC-02 | Multi-company | User A thử xem dữ liệu của Công ty B | `qa_user_a` | Không nhìn thấy bản ghi Công ty B | Planned |
| TC-AI-01 | ACC-AI-01 | Kiểm tra đối soát không lấy bút toán sau `cutoff_ts` | N/A | 100% `ledger_date <= cutoff_ts` | Planned |
| TC-AI-02 | ACC-AI-02 | Kiểm tra tập test dự báo dòng tiền đúng Holdout 12 tuần | N/A | Không trùng thời gian Train/Test | Planned |

## 5. Tiêu chí vào / ra (Entry & Exit Criteria)
- **Entry:** Module `erp_accounting_student` cài đặt thành công kèm demo data; các model nghiệp vụ đã merge vào nhánh test.
- **Exit:** 100% test case mức High/Critical đạt `Pass`; không còn lỗi Blocker/Critical chưa xử lý.

## 6. Rủi ro & Phụ thuộc
- Các model nghiệp vụ (`ACC-FR-01` → `07`) và record rule trong `security/rules.xml` hiện đang chờ dev hoàn thiện.
