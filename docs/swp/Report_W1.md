# SPRINT 1 REPORT — ERP ACCOUNTING STUDENT

**Dự án:** ERP Accounting Student
**Phân hệ:** Accounting
**Nền tảng:** Odoo 19.0
**Database:** PostgreSQL 15
**Custom Addon:** `erp_accounting_student`
**Báo cáo:** Sprint 1 — Week 1

---

## 1. Tổng quan Sprint 1

### 1.1. Mục tiêu

Sprint 1 tập trung xây dựng nền tảng kỹ thuật và chuẩn bị các thành phần cốt lõi cho phân hệ Accounting trên Odoo 19.0.

Các mục tiêu chính:

- Thiết lập môi trường phát triển bằng Docker Compose.
- Khởi tạo custom addon `erp_accounting_student`.
- Phân tích yêu cầu nghiệp vụ và xác định phạm vi tùy chỉnh Odoo.
- Xây dựng tài liệu phân tích, thiết kế và kiểm thử.
- Bước đầu hiện thực luồng lập và duyệt bút toán thủ công ACC-FR-01.
- Xây dựng cấu trúc phân quyền cho ba vai trò kế toán.
- Chuẩn bị dữ liệu và pipeline phục vụ hai chức năng AI.

### 1.2. Phạm vi yêu cầu của dự án

Theo `REQUIREMENTS.md`, dự án có 7 yêu cầu chức năng chính:

| Mã       | Chức năng                                                 |
| --------- | ----------------------------------------------------------- |
| ACC-FR-01 | Lập và duyệt bút toán thủ công                       |
| ACC-FR-02 | Ghi nhận công nợ từ hóa đơn                          |
| ACC-FR-03 | Duyệt chi trả công nợ nhà cung cấp                    |
| ACC-FR-04 | Đối soát sao kê ngân hàng                             |
| ACC-FR-05 | Khóa kỳ và lập báo cáo tài chính nội bộ           |
| ACC-FR-06 | Xếp hạng phương án đối soát ngân hàng bằng AI    |
| ACC-FR-07 | Dự báo dòng tiền theo đơn vị và kịch bản bằng AI |

Sprint 1 chủ yếu tập trung vào nền tảng, đặc tả và bước triển khai ban đầu của ACC-FR-01. Chưa thể xem toàn bộ 7 chức năng đã hoàn thành.

---

## 2. Các công việc đã thực hiện

### 2.1. Thiết lập môi trường phát triển

Nhóm đã xây dựng môi trường triển khai gồm:

- Odoo 19.0 làm nền tảng ERP.
- PostgreSQL 15 làm hệ quản trị cơ sở dữ liệu.
- Docker Compose để quản lý các container.
- Mount thư mục `custom_addons` vào container Odoo để phát triển module riêng.

Cấu trúc triển khai gồm hai service chính:

| Service | Công nghệ   | Vai trò             |
| ------- | ------------- | -------------------- |
| `web` | Odoo 19.0     | Chạy ứng dụng ERP |
| `db`  | PostgreSQL 15 | Lưu trữ dữ liệu  |

**Kết quả:** Đã có môi trường phát triển và khung addon. Tài liệu kỹ thuật ghi nhận module đã được cài đặt và nâng cấp thành công trong giai đoạn dựng nền tảng; cần giữ lại log hoặc bằng chứng chạy thực tế khi nghiệm thu.

### 2.2. Phân tích và thiết kế hệ thống

Nhóm đã xây dựng các tài liệu phục vụ quá trình phát triển:

- `docs/SWR_Accounting.md`: Tài liệu chốt chính sách và phạm vi.
- `docs/SWD_Accounting.md`: Tài liệu thiết kế chi tiết.
- `docs/SWT_Accounting.md`: Kế hoạch kiểm thử.
- `docs/Analysis/FR-01-activity-diagram.md`: Sơ đồ hoạt động cho luồng lập và duyệt bút toán.
- `REQUIREMENTS.md`: Đặc tả yêu cầu chức năng và các tiêu chí nghiệm thu.

Nhóm đã xác định các đối tượng native quan trọng của Odoo:

- `account.move`: Chứng từ kế toán.
- `account.move.line`: Các dòng bút toán.

Nguyên tắc thiết kế là kế thừa và mở rộng chức năng có sẵn của Odoo, không tạo một hệ thống chứng từ song song thay thế các model kế toán native.

### 2.3. Khởi tạo custom addon

Nhóm đã tạo module:

`custom_addons/erp_accounting_student/`

Các thành phần chính:

| Thành phần        | Nhiệm vụ                                    |
| ------------------- | --------------------------------------------- |
| `__manifest__.py` | Khai báo module và dependencies             |
| `models/`         | Xử lý nghiệp vụ phía backend             |
| `security/`       | Khai báo nhóm quyền và quy tắc truy cập |
| `views/`          | Mở rộng giao diện Odoo                     |
| `demo/`           | Dữ liệu mẫu phục vụ kiểm thử           |
| `tests/`          | Các bài kiểm thử tự động               |

Manifest khai báo dependencies gồm `base` và `account`, phù hợp với hướng thiết kế trong tài liệu customization.

### 2.4. Triển khai bước đầu ACC-FR-01

Đây là phần nghiệp vụ được ưu tiên hiện thực trong Sprint 1.

Nhóm đã mở rộng model `account.move` để bổ sung các thành phần phục vụ quy trình kiểm tra và phê duyệt bút toán.

Các nội dung đã có trong source:

- Trạng thái review riêng cho chứng từ.
- Thông tin người phê duyệt.
- Snapshot dữ liệu trước khi duyệt.
- Kiểm tra cân đối Nợ/Có.
- Kiểm tra kỳ kế toán.
- Gửi chứng từ để phê duyệt.
- Duyệt và ghi sổ.
- Từ chối chứng từ.
- Tạo bút toán điều chỉnh liên kết với chứng từ gốc.
- Cơ chế chống xử lý trùng và kiểm soát cập nhật đồng thời.

Các phương thức nghiệp vụ chính:

| Phương thức                     | Chức năng                   |
| ---------------------------------- | ----------------------------- |
| `action_submit_review`           | Gửi chứng từ để duyệt   |
| `action_approve_and_post`        | Duyệt và ghi sổ            |
| `action_reject_review`           | Từ chối chứng từ          |
| `action_create_adjustment_entry` | Tạo bút toán điều chỉnh |

**Ý nghĩa nghiệp vụ:**

Một kế toán viên lập chứng từ và gửi duyệt. Kế toán trưởng kiểm tra, sau đó quyết định duyệt hoặc từ chối. Chứng từ chỉ được ghi sổ khi đáp ứng các điều kiện kiểm tra.

Cách triển khai này hướng đến nguyên tắc Maker–Checker: người lập và người phê duyệt không được tự động coi là cùng một người.

### 2.5. Xây dựng hệ thống phân quyền

Nhóm đã khai báo ba nhóm quyền nghiệp vụ:

| Nhóm quyền                 | Vai trò           | Phạm vi                        |
| ---------------------------- | ------------------ | ------------------------------- |
| `group_accounting_staff`   | Kế toán viên    | Lập chứng từ và gửi duyệt |
| `group_accounting_manager` | Kế toán trưởng | Phê duyệt và ghi sổ         |
| `group_accounting_auditor` | Kiểm soát viên  | Xem và kiểm tra dữ liệu     |

Các thành phần bảo mật:

- `security/groups.xml`: Khai báo nhóm người dùng.
- `security/ir.model.access.csv`: Khai báo quyền truy cập model.
- `security/rules.xml`: Kiểm soát phạm vi bản ghi, bao gồm phân tách dữ liệu đa công ty.

**Vấn đề cần hoàn thiện:**

File `ir.model.access.csv` hiện mới có dòng tiêu đề, chưa có bản ghi ACL. Cần xác định model custom nào thực sự cần ACL riêng; không cấp quyền rộng không cần thiết lên các model native của Odoo.

Ngoài ra, cần kiểm tra hiệu lực quyền trên server, không chỉ dựa vào việc ẩn nút trên giao diện.

### 2.6. Xây dựng dữ liệu và pipeline AI

Nhóm đã chuẩn bị cấu trúc dữ liệu cho hai chức năng AI.

**ACC-AI-01 — Xếp hạng phương án đối soát ngân hàng**

Theo `data_manifest.json`:

- 600 contexts.
- 6.000 cặp dữ liệu có nhãn.
- 30% hard negatives.
- 112 contexts thuộc tập test.
- Chia dữ liệu theo nhóm thực thể và context để hạn chế data leakage.

Mục tiêu của chức năng là xếp hạng các phương án ghép giữa dòng sao kê ngân hàng và bút toán còn mở.

**ACC-AI-02 — Dự báo dòng tiền**

Theo `data_manifest.json`:

- 24 chuỗi dữ liệu theo đơn vị.
- Tối đa 116 mốc tuần.
- 12 tuần cuối dành cho test.
- 3 rolling-origin folds.

Mục tiêu là dự báo dòng tiền theo thời gian, sử dụng thông tin đã có tại thời điểm dự báo.

**Các thành phần đã có:**

- `ai_research/scripts/generate_datasets.py`
- `ai_research/scripts/split_data.py`
- `ai_research/data_manifest.json`
- `models/ai_data_extractor.py`

Extractor có nhiệm vụ lấy các bút toán phù hợp theo công ty, ngày cutoff và điều kiện dữ liệu; đồng thời tạo thông tin snapshot và hash để hỗ trợ truy vết.

**Giới hạn hiện tại:** Việc tạo dữ liệu và chia tập chưa chứng minh rằng nhóm đã huấn luyện được model. Chưa có checkpoint, kết quả đánh giá model và bằng chứng tích hợp AI end-to-end được xác nhận trong source đã kiểm tra.

### 2.7. Xây dựng bộ kiểm thử

Nhóm đã viết các test case trong:

- `tests/test_acc_fr_01.py`
- `tests/test_ai_extractor.py`

Tổng cộng có 7 phương thức kiểm thử được định nghĩa.

**ACC-FR-01:**

1. Kiểm tra bút toán cân đối và quy trình duyệt.
2. Kiểm tra bút toán không cân đối.
3. Kiểm tra chống duyệt trùng.
4. Kiểm tra sửa/xóa bút toán đã ghi sổ và kỳ khóa.
5. Kiểm tra Maker–Checker và phân tách dữ liệu đa công ty.

**AI Extractor:**

1. Kiểm tra cutoff, trạng thái dữ liệu và hash.
2. Kiểm tra quyền truy cập và điều kiện dữ liệu.

Lưu ý: Đây là số lượng test method đã viết, không phải số test đã chạy thành công. Cần chạy test trên môi trường Odoo và lưu kết quả thực tế.

---

## 3. Đánh giá tiến độ hoàn thành

### 3.1. Tiến độ Sprint 1

Tỷ lệ dưới đây là ước lượng theo mức độ hoàn thành đầu việc trong Sprint 1, không phải kết quả đo tự động.

| Hạng mục                                      | Ước lượng hoàn thành |
| ----------------------------------------------- | -------------------------: |
| Thiết lập môi trường Odoo và PostgreSQL   |                        90% |
| Phân tích yêu cầu và tài liệu thiết kế |                        85% |
| Khởi tạo custom addon                         |                        90% |
| ACC-FR-01 — Backend nghiệp vụ bước đầu   |                        70% |
| Phân quyền và bảo mật                      |                        55% |
| Chuẩn bị dữ liệu và pipeline AI            |                        60% |
| Kiểm thử và xác minh kết quả              |                        40% |
| **Tiến độ tổng thể Sprint 1**        |      **Khoảng 70%** |

### 3.2. Tiến độ toàn bộ dự án

| Yêu cầu | Tình trạng hiện tại                                                   | Ước lượng |
| --------- | ------------------------------------------------------------------------- | ------------: |
| ACC-FR-01 | Đã có phần backend và test code, cần kiểm thử/nghiệm thu         |           60% |
| ACC-FR-02 | Chưa có bằng chứng triển khai đầy đủ                             |            0% |
| ACC-FR-03 | Chưa có bằng chứng triển khai đầy đủ                             |            0% |
| ACC-FR-04 | Chưa hoàn thành luồng đối soát end-to-end                          |           10% |
| ACC-FR-05 | Chưa có bằng chứng triển khai đầy đủ                             |            0% |
| ACC-FR-06 | Có dữ liệu và extractor hỗ trợ, chưa có model được nghiệm thu |           25% |
| ACC-FR-07 | Có dữ liệu và pipeline ban đầu, chưa có model được nghiệm thu |           20% |

**Tiến độ toàn bộ dự án ước lượng: khoảng 25%.**

Các tỷ lệ trên phản ánh mức độ hiện thực hóa yêu cầu, không đồng nghĩa với việc các tiêu chí nghiệm thu đã đạt. Một chức năng chỉ được xem là hoàn thành khi có đủ code, tích hợp, kiểm thử và bằng chứng đáp ứng tiêu chí chấp nhận.

---

## 4. Những vấn đề còn tồn tại

### 4.1. Vấn đề kỹ thuật

1. `ir.model.access.csv` chưa có bản ghi ACL.
2. `demo_master_data.xml` vẫn sử dụng trường `reconcile` trên `account.account`; cần xác minh và điều chỉnh tương thích Odoo 19.
3. Tài khoản QA trong demo XML đang khai báo mật khẩu trực tiếp. Chỉ được sử dụng trong môi trường kiểm thử cô lập; không dùng lại mật khẩu thật hoặc đưa thông tin xác thực nhạy cảm vào môi trường triển khai.
4. Cần xác minh dữ liệu CSV trong `ai_research/data/` có đầy đủ và khớp checksum trong `data_manifest.json`.
5. Cần chạy test thật trên Odoo 19 và lưu log.
6. Cần kiểm tra Record Rules và quyền truy cập bằng các tài khoản thuộc từng vai trò.

### 4.2. Vấn đề nghiệp vụ

- Chưa hoàn thiện toàn bộ ACC-FR-01 theo tất cả điều kiện nghiệm thu.
- ACC-FR-02 đến ACC-FR-05 chưa có bằng chứng triển khai hoàn chỉnh.
- Chưa có model AI được huấn luyện và đánh giá theo chuẩn yêu cầu.
- Chưa có bằng chứng tích hợp đầy đủ giữa AI và nghiệp vụ kế toán.
- Các chính sách G0 như sơ đồ tài khoản, precision/tolerance, hạn mức và quy tắc mở lại kỳ cần được xác nhận trước khi mở rộng nghiệp vụ.

---

## 5. Kế hoạch Sprint 2

### 5.1. Mục tiêu Sprint 2

Sprint 2 tập trung chuyển từ giai đoạn xây dựng nền tảng sang hoàn thiện nghiệp vụ kế toán cốt lõi.

Ưu tiên:

1. Khắc phục các vấn đề kỹ thuật còn tồn tại từ Sprint 1.
2. Hoàn thiện và kiểm thử ACC-FR-01.
3. Triển khai ACC-FR-02 — Ghi nhận công nợ từ hóa đơn.
4. Bắt đầu ACC-FR-03 — Duyệt chi trả công nợ nhà cung cấp.
5. Hoàn thiện phân quyền và kiểm thử đa công ty.
6. Tiếp tục chuẩn bị pipeline AI nhưng chưa tuyên bố hoàn thành model khi chưa có bằng chứng huấn luyện và đánh giá.

### 5.2. Danh sách công việc

| STT | Công việc               | Nội dung thực hiện                                                            | Kết quả mong đợi                             | Ưu tiên |
| --- | ------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------ | --------- |
| 1   | Hoàn thiện nền tảng   | Sửa demo data, rà soát manifest, ACL và record rules                         | Module cài đặt/upgrade ổn định             | Critical  |
| 2   | Kiểm thử ACC-FR-01      | Chạy test, sửa lỗi, kiểm tra Maker–Checker và chống ghi sổ trùng        | ACC-FR-01 có bằng chứng kiểm thử            | Critical  |
| 3   | ACC-FR-02                 | Liên kết hóa đơn với bút toán và công nợ, xử lý sự kiện gửi lại | Công nợ không bị ghi nhận trùng            | High      |
| 4   | ACC-FR-03                 | Xây dựng quy trình đề nghị và phê duyệt thanh toán                     | Khoản chi và phân bổ công nợ có truy vết | High      |
| 5   | Bảo mật                 | Kiểm tra quyền từng vai trò, đa công ty và truy cập trực tiếp          | Không truy cập trái quyền                    | Critical  |
| 6   | AI pipeline               | Kiểm tra dataset, checksum, schema và cutoff                                   | Dữ liệu có thể tái lập                     | Medium    |
| 7   | Tài liệu và kiểm thử | Cập nhật SWD, SWT và test matrix                                              | Tài liệu đồng bộ với code                  | High      |

### 5.3. Kế hoạch thực hiện theo trình tự

**Giai đoạn 1 — Ổn định nền tảng**

- Rà soát các file cấu hình.
- Hoàn thiện ACL và Record Rules.
- Kiểm tra dữ liệu demo.
- Xác minh module có thể cài đặt và nâng cấp.
- Chạy lại các test hiện có.

**Giai đoạn 2 — Hoàn thiện ACC-FR-01**

- Kiểm tra quy trình lập chứng từ.
- Kiểm tra điều kiện cân đối Nợ/Có.
- Kiểm tra trạng thái gửi duyệt.
- Kiểm tra quyền duyệt và ghi sổ.
- Kiểm tra trường hợp duyệt trùng, kỳ khóa và người lập tự duyệt.
- Lưu log và kết quả kiểm thử.

**Giai đoạn 3 — Triển khai ACC-FR-02**

- Xác định cách liên kết hóa đơn với chứng từ kế toán native.
- Kiểm tra thông tin hóa đơn, tài khoản, kỳ và đối tượng.
- Xử lý trường hợp cùng hóa đơn được gửi nhiều lần.
- Bảo đảm một nguồn và phiên bản chỉ được ghi nhận một lần.
- Viết test cho các trường hợp hợp lệ và ngoại lệ.

**Giai đoạn 4 — Bắt đầu ACC-FR-03**

- Xác định khoản công nợ còn phải trả.
- Xây dựng luồng đề nghị thanh toán.
- Kiểm tra số tiền thanh toán và phần công nợ còn mở.
- Phân tách quyền lập và duyệt.
- Ngăn phân bổ vượt công nợ hoặc phân bổ trùng.

**Giai đoạn 5 — Kiểm thử tích hợp**

- Kiểm thử giữa hóa đơn, công nợ và bút toán.
- Kiểm tra phân quyền theo công ty.
- Kiểm tra xử lý gửi lại yêu cầu.
- Kiểm tra dữ liệu sau khi ghi sổ.
- Cập nhật báo cáo Sprint 2.

### 5.4. Definition of Done — Điều kiện hoàn thành Sprint 2

Một công việc chỉ được đánh dấu Done khi đáp ứng các điều kiện:

- Code đã được review và tích hợp vào nhánh chung theo quy trình nhóm.
- Không có lỗi cài đặt hoặc nâng cấp module.
- Test case liên quan đã chạy và có kết quả Pass.
- Quyền truy cập được kiểm tra bằng tài khoản thực tế.
- Dữ liệu nghiệp vụ không bị ghi nhận trùng.
- Tài liệu thiết kế và kiểm thử được cập nhật.
- Có bằng chứng demo hoặc log kiểm thử tương ứng.

### 5.5. Kết quả kỳ vọng sau Sprint 2

- Nền tảng Odoo và custom addon ổn định hơn.
- ACC-FR-01 được kiểm thử và hoàn thiện hơn.
- ACC-FR-02 có luồng nghiệp vụ cơ bản hoạt động.
- ACC-FR-03 có phần triển khai ban đầu.
- Hệ thống phân quyền được xác minh bằng kiểm thử thực tế.
- Pipeline AI có dữ liệu và quy trình kiểm tra rõ ràng hơn.

---

## 6. Kết luận

Sau Sprint 1, nhóm đã xây dựng được nền tảng kỹ thuật cho phân hệ Accounting trên Odoo 19.0, hình thành cấu trúc custom addon, tài liệu phân tích và thiết kế, bước đầu triển khai luồng duyệt bút toán ACC-FR-01, phân quyền người dùng và chuẩn bị dữ liệu cho hai chức năng AI.

Tuy nhiên, kết quả hiện tại chủ yếu là nền tảng và triển khai ban đầu. Nhóm chưa hoàn thành toàn bộ 5 luồng nghiệp vụ kế toán và chưa có bằng chứng nghiệm thu hai model AI theo yêu cầu.

Sprint 2 sẽ tập trung vào việc ổn định hệ thống, tìm hiểu sâu hơn để hoàn thiện ACC-FR-01, nếu được thì triển khai ACC-FR-02 . Mục tiêu là chuyển các thành phần đã xây dựng thành những luồng nghiệp vụ có thể chạy, kiểm thử và trình diễn được trên môi trường Odoo thực tế.
