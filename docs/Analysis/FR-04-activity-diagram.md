# FR-04 – Activity Diagram: Đối soát sao kê ngân hàng

## 1. Mục tiêu

Mô hình hóa luồng nhập dữ liệu sao kê ngân hàng, đối chiếu khớp giao dịch (1-1 hoặc 1-N kèm phí), xác nhận/điều chỉnh cặp ghép, phân loại chênh lệch và chốt kết quả đối soát trong phân hệ Accounting của Odoo (`ACC-MF-04` / `ACC-RQ-CORE-04`).

## 2. Các bên tham gia (Swimlanes)

- **Kế toán viên (Accountant):** nhập/tải dữ liệu sao kê ngân hàng; xem danh sách gợi ý cặp ghép; xác nhận hoặc điều chỉnh nhóm ghép (1-1 / 1-N kèm phí); xác nhận chốt kết quả đối soát.
- **Hệ thống Odoo:** kiểm tra trùng lặp dòng sao kê; lọc dòng hợp lệ và mở giao dịch đối soát; đối chiếu khớp giao dịch với sổ cái/hóa đơn; kiểm tra sai số tiền tệ; phân loại chênh lệch; kiểm tra tổng và toàn vẹn transaction (rollback nếu lỗi); chốt kết quả và xuất danh sách tồn.

## 3. Luồng chính (Main Flow)

1. Kế toán viên nhập / tải dữ liệu sao kê ngân hàng vào hệ thống.
2. Hệ thống kiểm tra dòng sao kê có bị trùng với dòng đã ghi nhận trước đó hay không.
3. Hệ thống lọc các dòng hợp lệ và mở giao dịch đối soát.
4. Hệ thống đối chiếu khớp giao dịch với sổ cái / hóa đơn.
5. Hệ thống gợi ý ghép cặp 1-1 (hoặc cho phép ghép nhóm 1-N kèm phí nếu nhiều giao dịch cùng khớp).
6. Kế toán viên xem danh sách gợi ý và cặp ghép.
7. Kế toán viên xác nhận hoặc điều chỉnh cặp ghép (nếu điều chỉnh thì chọn lại nhóm ghép 1-1 / 1-N và phân bổ phí ngân hàng).
8. Kế toán viên xác nhận chốt kết quả đối soát.
9. Hệ thống phân loại các dòng chênh lệch (đã ghép / chưa ghép / phí).
10. Hệ thống kiểm tra tổng `(đã ghép + chưa ghép)` có bằng tổng sao kê và transaction không lỗi giữa chừng.
11. Nếu hợp lệ, hệ thống chốt kết quả đối soát vào cơ sở dữ liệu và xuất danh sách các dòng tồn chưa ghép.

## 4. Luồng ngoại lệ (Exception Flows)

### E1 – Dòng sao kê bị trùng lặp
- Nếu dòng sao kê tải lên trùng với dòng đã ghi nhận trước đó, hệ thống bỏ qua dòng sao kê cũ và chỉ xử lý các dòng hợp lệ còn lại.

### E2 – Nhiều giao dịch cùng khớp hoặc chênh lệch phí ngân hàng
- Hệ thống cho phép ghép nhóm 1 khoản thu với nhiều hóa đơn + phí ngân hàng (`1-N`) và kiểm tra sai số tiền tệ trước khi đưa cho kế toán viên xác nhận.

### E3 – Sai lệch tổng đối soát hoặc lỗi transaction giữa chừng
- Nếu tổng `(đã ghép + chưa ghép)` khác tổng sao kê hoặc xảy ra lỗi giữa chừng, hệ thống **rollback sạch** toàn bộ giao dịch (không ghi dở dữ liệu), thông báo lỗi và quay lại bước xem/điều chỉnh cặp ghép.

## 5. Sơ đồ hoạt động (Mermaid)

```mermaid
flowchart TD
    subgraph KTV["Kế toán viên"]
        A([Bắt đầu]) --> B["Nhập / tải dữ liệu sao kê ngân hàng"]
        G["Xem danh sách gợi ý & cặp ghép"] --> H{"Xác nhận hoặc điều chỉnh cặp ghép?"}
        H -- "Điều chỉnh" --> I["Chọn lại nhóm ghép 1-1 / 1-N<br/>và phân bổ phí ngân hàng"]
        I --> H
        H -- "Xác nhận" --> J["Xác nhận chốt kết quả đối soát"]
        P([Kết thúc])
    end

    subgraph SYS["Hệ thống Odoo"]
        B --> C{"(a) Dòng sao kê có trùng với<br/>dòng đã ghi nhận trước đó?"}
        C -- "Có (Trùng)" --> C1["Bỏ qua dòng sao kê cũ"]
        C1 --> D["Lọc các dòng hợp lệ & mở giao dịch đối soát"]
        C -- "Không" --> D

        D --> E["Đối chiếu khớp giao dịch với sổ cái / hóa đơn"]
        E --> F{"(b) Có nhiều giao dịch cùng khớp<br/>hoặc chênh lệch phí ngân hàng?"}
        F -- "Có" --> F1["Cho phép ghép nhóm 1 khoản thu<br/>với nhiều hóa đơn + phí;<br/>kiểm tra sai số tiền tệ"]
        F -- "Không (Khớp 1-1)" --> F2["Gợi ý ghép cặp 1-1"]
        F1 --> G
        F2 --> G

        J --> K["Phân loại các dòng chênh lệch<br/>(đã ghép / chưa ghép / phí)"]
        K --> L{"(c) Tổng (đã ghép + chưa ghép) = tổng sao kê<br/>VÀ transaction không lỗi giữa chừng?"}
        L -- "Không / Lỗi" --> L1["Rollback sạch toàn bộ giao dịch<br/>(không ghi dở) & báo lỗi"]
        L1 --> G
        L -- "Đạt" --> M["Chốt kết quả đối soát vào DB"]
        M --> N["Xuất danh sách dòng tồn chưa ghép"]
        N --> P
    end