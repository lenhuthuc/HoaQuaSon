# Hoa Quả Sơn — Bộ Postman Collection Kiểm Thử API

Thư mục này chứa bộ Postman Collection và Environment phục vụ môn **Kiểm chứng phần mềm** theo [API Inventory](../inventory/api-inventory.md) và **SRS 0.4** (Confluence Page 02).

## 1. Cấu trúc thư mục

```text
testing/postman/
├── README.md
├── collections/
│   ├── 00-auth-and-smoke.postman_collection.json          # Bộ nền M1 (3 request Auth + SM-01..SM-10)
│   ├── 01-auth-and-profile.postman_collection.json        # Nhóm 3.1 · 10 endpoint
│   ├── 02-products-and-search.postman_collection.json     # Nhóm 3.2 · 17 endpoint
│   ├── 03-categories-and-shop.postman_collection.json     # Nhóm 3.3 · 4 endpoint
│   ├── 04-cart-and-wishlist.postman_collection.json       # Nhóm 3.4 · 7 endpoint
│   ├── 05-orders.postman_collection.json                  # Nhóm 3.5 · 11 endpoint
│   ├── 06-payments-invoices-vouchers.postman_collection.json # Nhóm 3.6 · 14 endpoint
│   ├── 07-shipping.postman_collection.json                # Nhóm 3.7 · 4 endpoint
│   ├── 08-reviews-and-returns.postman_collection.json     # Nhóm 3.8 · 16 endpoint
│   ├── 09-shop-management.postman_collection.json         # Nhóm 3.9 · 7 endpoint
│   ├── 10-admin.postman_collection.json                   # Nhóm 3.10 · 18 endpoint
│   ├── 11-extensions.postman_collection.json              # Nhóm 3.11 · 44 endpoint (8 thư mục con)
│   └── 12-facebook.postman_collection.json                # Nhóm 3.11 (Facebook) · 6 endpoint (tách riêng cho TV2)
└── environments/
    ├── hqs-testing.example.postman_environment.json       # Mẫu chia sẻ trên Git (không chứa bí mật)
    └── hqs-testing.seed.local.json                        # File local từng máy sinh bởi hqs.py (.gitignore chặn)
```

> Lưu ý: Nhóm `3.12a` (3 endpoint `/health`) và `3.12b` (5 kênh nội bộ/realtime WebSocket/SSE) được tách khỏi `01..12` theo [API Inventory](../inventory/api-inventory.md).

---

## 2. Ranh giới công việc: M1 (Nhóm trưởng) vs M2 (Thành viên)

Để tránh nhóm trưởng làm thay toàn bộ phần kiểm thử và giúp thành viên bắt đầu ngay không bị vướng cú pháp DTO hay xung đột Git, bộ file `01..12` được tách rạch ròi theo hai giai đoạn:

### Nhóm trưởng đã chuẩn bị ở M1 (khung nền)

- Dựng sẵn **12 file skeleton** tương ứng **158 endpoint** (`1 endpoint = 1 request mẫu`).
- Điền đúng Method, URL dùng biến `{{baseUrl}}`, Header vai trò (`{{buyerToken}}`, `{{sellerToken}}`, `{{adminToken}}`), và cấu trúc JSON / query / `form-data` theo mã nguồn thực tế.
- Gắn sẵn mã `API-*`, tham chiếu `FR / BR`, ghi chú kỹ thuật và nhắc việc M2 trong từng request.
- Toàn bộ 158 endpoint trong `01..12` hiện đang ở trạng thái **`Not Run`** (chưa chạy kiểm thử module; chưa viết `pm.test(...)` sẵn).

### Thành viên trực tiếp thực hiện ở M2 (trên nhánh `test/<module>`)

Khi nhận task Jira của module nào, thành viên **chỉ chỉnh sửa file collection của module đó** và thực hiện đủ 7 bước sau:

1. **Khởi chạy môi trường local:** chạy cụm Docker `hqs-testing` và script `seed` theo hướng dẫn setup; import `hqs-testing.seed.local.json`, `00-auth-and-smoke` và **đúng 1 file collection module được giao**.
2. **Xác định kỳ vọng trước khi chạy:** đọc lại SRS 0.4 (Confluence Page 02), [API Inventory](../inventory/api-inventory.md) (Page 03) và các rủi ro `RISK-01..08` liên quan đến module của mình.
3. **Điền biến và tạo dữ liệu thử phụ:** chạy `00 - Auth` để lấy token, điền các biến ID thực tế trên máy mình (`productId`, `sellerId`, `batchId`, ...). Với các ca **sửa, xóa, đổi tồn kho, hết hạn hoặc tiêu lượt voucher**, phải **tạo dữ liệu thử riêng**, không làm hỏng bộ dữ liệu seed mẫu.
4. **Viết `pm.test(...)` và bổ sung kịch bản kiểm thử:**
   - Hoàn thiện phần script `Tests` (`pm.test(...)`) thay cho dòng `// TODO [M2 - Thành viên]` để kiểm tra HTTP status, JSON schema, dữ liệu trả về và điều kiện nghiệp vụ theo FR/BR.
   - **Nhân bản request mẫu** thành các kịch bản thực tế của module:
     - Luồng hợp lệ đầy đủ (happy path) và kiểm tra tác dụng phụ (đọc lại qua GET, kiểm tra Mailpit nếu có email).
     - Dữ liệu không hợp lệ (HTTP `400` / `422`: thiếu trường, giá trị âm/bằng 0, vượt giới hạn).
     - Phân quyền và quyền sở hữu (`401` khi thiếu token, `403` khi sai vai trò hoặc truy cập tài nguyên của người khác).
     - Không tìm thấy / trạng thái không hợp lệ (`404`, chuyển sai trạng thái đơn/trả hàng/hồ sơ).
     - Các ca biên và rủi ro đặc thù đã ghi chú trong mô tả request.
5. **Thực thi & đối chiếu:** chạy bộ kịch bản bằng Postman hoặc Postman CLI, đối chiếu kết quả thực tế với kỳ vọng SRS.
6. **Ghi kết quả & báo lỗi:** phân loại đúng `Pass` / `Fail` / `Blocked` / `Not Run`, lưu bằng chứng đã che thông tin nhạy cảm, và lập Defect Report cho các lỗi tái hiện được.
7. **Nộp bài qua Git & Confluence/Jira:** export file `.postman_collection.json` của module mình ghi đè vào đúng file tương ứng trong `testing/postman/collections/`, rà `git diff` chắc chắn không lọt token/mật khẩu/tệp ngoài phạm vi, rồi tạo Pull Request từ `test/<module>` vào `main` để nhóm trưởng review.

### Phạm vi 2 lớp cho tích hợp ngoài ở M2 (Lớp 1 / Lớp 2)

- **Lớp 1 (Bắt buộc — làm ngay):** Toàn bộ endpoint local + **GHN Staging** (mỗi thành viên tự lấy `GHN_TOKEN`/`GHN_SHOP_ID` hoặc dùng cấu hình thử trên máy mình để mở khóa đặt đơn và trả hàng) + kiểm tra đầu vào, phân quyền (`401`/`403`), trạng thái lỗi và phản hồi an toàn (không crash HTTP `500`) khi thiếu key hoặc chưa bật dịch vụ ngoài cho **VNPay, MoMo, AI, Facebook, Livestream**.
- **Lớp 2 (Mở rộng — chốt sau buổi học thứ 7 theo xác nhận của giảng viên):** Chạy tích hợp thật (**VNPay Sandbox, MoMo Test, Groq/OpenRouter API, Facebook OAuth/Test App, phát luồng MediaMTX**). Nếu giảng viên không yêu cầu -> ghi nhận `Blocked / Ngoài phạm vi tích hợp ngoài` có bằng chứng cho báo cáo M3; nếu giảng viên yêu cầu -> chủ module tiếp tục mở rộng ngay trên nhánh và file collection của mình.

---

## 3. Quy tắc an toàn bắt buộc

- **Không đưa bí mật lên Git:** tuyệt đối không commit `hqs-testing.seed.local.json`, JWT token, mật khẩu thật, OTP, API key, hay dữ liệu `testing/tmp/`.
- **Đóng băng mã nguồn gốc:** không sửa code trong `Ecommerce/`, `services/`, `frontend/`, `db/migration/postgres/`, `docker-compose.yml` hay `.env.example` trong suốt M1–M2. Nếu phát hiện lỗi phần mềm, ghi nhận bằng Defect Report.
- **Không đụng phạm vi ngoài task:** không sửa `00-auth-and-smoke.postman_collection.json` hoặc file collection của module khác để tránh xung đột khi merge PR.
- **Tách bạch loại kết quả:** ghi rõ kết quả chạy trên **Local**, **Sandbox**, **Mock** hay **Fallback**, không gộp lẫn để làm sai lệch báo cáo M3.
