# Danh mục API Hoa Quả Sơn

[Hướng dẫn Postman và phân công](../postman/README.md) · [Lọc bằng CSV](api-inventory.csv) · [SRS 0.4](https://bengame2006.atlassian.net/wiki/spaces/K/pages/21430460) · [Ghi kết quả](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22609951)

**Tra cứu nhanh.** Tìm mã như `API-CART-01` để xem method, đường dẫn, quyền, tham số và mã yêu cầu. FR là yêu cầu chức năng, BR là quy tắc nghiệp vụ. Cột cuối ghi dữ liệu cần chuẩn bị hoặc lưu ý khi thử. Kết quả chạy của thành viên được ghi riêng trên Page 05.

**11 nhóm SRS tương ứng 13 collection.** Các nhóm 3.1–3.10 nằm trong file 01–10. Nhóm 3.11 có 50 API chia thành file 11 (TV5 · Huy, 35 API), 12 (TV2 · Thơ, 6 API Facebook) và 13 (TV1 · Nhân (nhóm trưởng), 9 API tin nhắn và thông báo). File 00 là bộ kiểm tra môi trường.

Danh mục lập ngày 15/12/2026 theo mã nghiệp vụ `6f6d9ba`. Tham khảo [các dịch vụ và profile Docker](../README.md) để chuẩn bị môi trường.

## 1. Quy ước lập danh mục và đường gọi chuẩn

- **Loại trùng lặp do Gateway proxy:** Các tuyến Spring Boot và FastAPI nằm trong `springProxy.pathFilter` / `fastapiProxy.pathFilter` của [Gateway index.js](../../services/gateway/src/index.js) chỉ được tính **1 lần** với đường gọi chuẩn qua `{{baseUrl}}` (`http://localhost:3000`).
- **Loại trùng alias Spring:** Hai alias trailing-slash `{"", "/"}` tại `CategoryController` (`GET /api/categories`) và `ProductController` (`GET /api/products`) chỉ tính 1 lần mỗi tuyến.
- **Đường gọi trực tiếp đặc biệt:** `GET /health` của Spring (`{{springUrl}}`), `GET /health` của FastAPI (`{{aiUrl}}`) và `POST /api/internal/orders/live` không có trong `pathFilter` của Gateway.
- **Không trộn mã thừa:** FastAPI chỉ quét app Docker thực chạy tại [main.py](../../services/fastapi-service/main.py) và 3 router trong `services/fastapi-service/routers/`, bỏ qua thư mục lồng `ai-service/`.
- **Trùng liên kết Facebook/Sản phẩm (D4.3):** `POST /api/user/products` chỉ tính 1 lần ở `API-PROD-09` (nhóm 3.2) và gắn thêm tham chiếu `FR-FB-01`.

## 2. Thống kê tổng quan

| Chỉ số | Số lượng | Ghi chú |
|---|---:|---|
| Tổng HTTP endpoint duy nhất toàn hệ thống | **165** | Spring: **145** · Gateway: **13** · FastAPI: **7** |
| Kênh Realtime ngoài HTTP (`Socket.io`) | **1** | `/ws` gồm 4 namespace `/live`, `/orders`, `/notifications`, `/dm` |
| Endpoint nghiệp vụ trong phạm vi Postman (`3.1–3.11`) | **158** | 11 nhóm SRS 0.4 trong 13 collection |
| Hạ tầng Health Check (`3.12a`) | **3** | Gateway, Spring, FastAPI (`/health`) |
| Tuyến nội bộ / Webhook / Stream loại trừ khỏi Postman thuần (`3.12b`) | **5** | 4 HTTP (`internal/live`, 2 webhook MediaMTX, `SSE`) + 1 `WS` |

### Phân bổ theo 11 nhóm module SRS 0.4 + 3.12

| Nhóm | Tên module | Số mục | Profile Docker chính |
|---|---|---:|---|
| 3.1 | 3.1. Tài khoản và hồ sơ | 10 | Mặc định |
| 3.2 | 3.2. Sản phẩm, tương tác và tìm kiếm cơ bản | 17 | Mặc định |
| 3.3 | 3.3. Danh mục và cửa hàng | 4 | Mặc định |
| 3.4 | 3.4. Giỏ hàng và yêu thích | 7 | Mặc định |
| 3.5 | 3.5. Đặt hàng và quản lý đơn | 11 | Mặc định (Checkout cần `ENV-07` GHN) |
| 3.6 | 3.6. Thanh toán, hóa đơn và voucher | 14 | Mặc định (`ENV-08` VNPay, `ENV-09` MoMo) |
| 3.7 | 3.7. Vận chuyển | 4 | Mặc định (`ENV-07` GHN Staging cho `/validate`) |
| 3.8 | 3.8. Đánh giá, trả hàng và khiếu nại | 16 | Mặc định |
| 3.9 | 3.9. Đăng ký và quản lý cửa hàng | 7 | Mặc định |
| 3.10 | 3.10. Quản trị hệ thống | 18 | Mặc định |
| 3.11 | 3.11. Các chức năng mở rộng (Truy xuất, Story, Chat, Thông báo, Coin/Uy tín, Upload, Livestream, Facebook, AI) | 50 | Mặc định + `ai` (6 tuyến) + `livestream` (3–4 tuyến) |
| 3.12a | 3.12a. Hạ tầng Health Check | 3 | Mặc định (2) + `ai` (1) |
| 3.12b | 3.12b. Tuyến nội bộ, Webhook & Kênh Realtime (Ngoài phạm vi Postman thuần) | 5 | Mặc định / `livestream` |

## 3. Điểm lưu ý kỹ thuật khi viết Postman (từ `SecurityConfig.java` & Gateway)

1. **Callback MoMo chưa mở `permitAll()`:** Trong [SecurityConfig.java](../../Ecommerce/src/main/java/com/trash/ecommerce/config/SecurityConfig.java#L49), `/api/payments/vnpay/**` được `permitAll()`, nhưng `/api/payments/momo/**` (`API-PAY-06`, `API-PAY-07`) không có matcher riêng nên rơi vào `.anyRequest().authenticated()` — cần kiểm tra thực tế có bị HTTP 401 nếu không gửi JWT hay không.
2. **`GET /api/user/refresh` yêu cầu JWT hiện hành:** Nằm dưới `/api/user/**` (`hasAnyAuthority("USER", "ADMIN")`), không nằm trong nhóm `permitAll()` của `/api/user/auth/*`.
3. **`POST /api/user/products` & `PUT /api/user/products/{id}` kiểm tra quyền trong Controller:** `SecurityConfig` cho phép `USER`/`ADMIN`, còn `UserController` kiểm tra tiếp `SELLER`/`ADMIN` bên trong hàm (`M2` cần test quyền `USER` thường bị từ chối).
4. **`GET /api/interactions/product/{productId}`:** Code có comment cân nhắc giới hạn `ADMIN` ở production nhưng hiện chỉ yêu cầu đã đăng nhập (`M2` cần đối chiếu `FR-PROD-05` / `BR-49`).
5. **`GET /api/farming-journal/media*` yêu cầu JWT:** Khác với `/api/reviews/media*` và `/api/returns/evidence/media*` đang `permitAll()`, route media của nhật ký canh tác nằm dưới `/api/farming-journal/**` nên phải gửi Bearer token.
6. **Các ca cần lưu ý.** Xem [Page 06 — Báo lỗi và rủi ro](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22675460) và [các trường hợp theo task](../postman/README.md). Các nghi vấn cần được kiểm tra lại trước khi kết luận.

## 4. Danh mục chi tiết theo module

### 3.1. Tài khoản và hồ sơ (10)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-AUTH-01` | 3.1 | `POST` | `/api/user/auth/register` | Spring | Public | JSON: UserRegisterRequestDTO (email, password) | Mặc định · ENV-01 | FR-AUTH-01 · BR-01, BR-02, BR-03 | Đã smoke (SM-07) · Sẵn sàng giao M2 |
| `API-AUTH-02` | 3.1 | `POST` | `/api/user/auth/login` | Spring | Public | JSON: UserLoginRequestDTO (email, password) | Mặc định · ENV-01, ENV-03, ENV-04 | FR-AUTH-02 · BR-04 | Đã smoke (SM-08, 00 - Auth) · Sẵn sàng giao M2 |
| `API-AUTH-03` | 3.1 | `POST` | `/api/user/auth/logout` | Spring | Public (Bearer nếu thu hồi token) | Header: Authorization (Bearer) | Mặc định · ENV-03, ENV-04 | FR-AUTH-02 · BR-04 | Sẵn sàng giao M2 (kiểm tra cả có/không token) |
| `API-AUTH-04` | 3.1 | `GET` | `/api/user/refresh` | Spring | USER / ADMIN (SecurityConfig chặn 401 nếu thiếu JWT) | Header: Authorization (Bearer) | Mặc định · ENV-03, ENV-04 | FR-AUTH-02 · BR-04 | Sẵn sàng giao M2 · Lưu ý SecurityConfig yêu cầu JWT ở /api/user/** |
| `API-AUTH-05` | 3.1 | `POST` | `/api/user/auth/reset-password` | Spring | Public | Query: email* | Mặc định · ENV-03, ENV-06 | FR-AUTH-03 · BR-05 | Lấy OTP của tài khoản thử tại Mailpit. |
| `API-AUTH-06` | 3.1 | `POST` | `/api/user/auth/verify-otp` | Spring | Public | Query: email*, otp* | Mặc định · ENV-03, ENV-06 | FR-AUTH-03 · BR-05 | Đối chiếu OTP và tài khoản nhận thư. |
| `API-AUTH-07` | 3.1 | `POST` | `/api/user/auth/change-password` | Spring | Public | Query: email*, newPassword*, otp* | Mặc định · ENV-03, ENV-06 | FR-AUTH-03 · BR-02, BR-05 | Dùng tài khoản phụ. Kiểm tra đăng nhập bằng mật khẩu mới. |
| `API-AUTH-08` | 3.1 | `GET` | `/api/user/profile` | Spring | USER / ADMIN | Header: Authorization (Bearer) | Mặc định · ENV-01, ENV-04 | FR-AUTH-04 · BR-06 | Đã smoke (SM-09) · Sẵn sàng giao M2 |
| `API-AUTH-09` | 3.1 | `PUT` | `/api/user/updation/{id}` | Spring | USER / ADMIN (kiểm tra chính chủ/Admin) | Path: id; Header: Authorization; JSON: UserUpdateRequestDTO | Mặc định · ENV-01, ENV-04 | FR-AUTH-04 · BR-06 | Đã dùng ở seed 11.3 · M2 test RISK-01 (địa giới trùng tên) |
| `API-AUTH-10` | 3.1 | `POST` | `/api/user/profile/avatar` | Spring | USER / ADMIN | Header: Authorization; Multipart: file | Mặc định · ENV-05 | FR-AUTH-04 · BR-06 | Đọc lại avatar qua đường dẫn từ hồ sơ. Nếu là đường dẫn tương đối, ghép với {{baseUrl}}. |

### 3.2. Sản phẩm, tương tác và tìm kiếm cơ bản (17)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-PROD-01` | 3.2 | `GET` | `/api/products` | Spring | Public | Query: noPage (0), sizePage (30) | Mặc định · ENV-01 | FR-PROD-01 · BR-08, BR-10 | Đã smoke (SM-06, 12 SP mẫu) · Sẵn sàng giao M2 (loại trùng alias '/') |
| `API-PROD-02` | 3.2 | `GET` | `/api/products/{id}` | Spring | Public | Path: id | Mặc định · ENV-01 | FR-PROD-01 · BR-08, BR-10 | Đã dùng đối chiếu ở seed 11.5 · Sẵn sàng giao M2 |
| `API-PROD-03` | 3.2 | `GET` | `/api/products/products` | Spring | Public | Query: name*, noPage (0), sizePage (30) | Mặc định · ENV-01 | FR-PROD-01 · BR-08, BR-10 | Sẵn sàng giao M2 |
| `API-PROD-04` | 3.2 | `GET` | `/api/products/{id}/recommendations` | Spring | Public | Path: id | Mặc định · ENV-01 | FR-PROD-04 · BR-08, BR-10 | Sẵn sàng giao M2 |
| `API-PROD-05` | 3.2 | `GET` | `/api/products/{id}/img` | Spring | Public | Path: id | Mặc định · ENV-05 | FR-PROD-01 · BR-08 | Đã kiểm chứng ảnh mẫu 11.5 (HTTP 200 image/png) · Sẵn sàng giao M2 |
| `API-PROD-06` | 3.2 | `GET` | `/api/products/{productId}/images/{imageId}` | Spring | Public | Path: productId, imageId | Mặc định · ENV-05 | FR-PROD-01 · BR-08 | Đã đối chiếu ở seed 11.5 · Sẵn sàng giao M2 |
| `API-PROD-07` | 3.2 | `GET` | `/api/market-prices` | Spring | Public | Không có tham số bắt buộc | Mặc định · ENV-01 | FR-PROD-04 · BR-10 | Sẵn sàng giao M2 |
| `API-PROD-08` | 3.2 | `GET` | `/api/market-prices/search` | Spring | Public | Query: name* | Mặc định · ENV-01 | FR-PROD-04 · BR-10 | Sẵn sàng giao M2 |
| `API-PROD-09` | 3.2 | `POST` | `/api/user/products` | Spring | USER/ADMIN tại SecurityConfig + kiểm tra SELLER/ADMIN trong controller | Header: Authorization; Multipart: products (JSON), file; Query: publishToFacebook, facebookPageId | Mặc định · ENV-01, ENV-05, ENV-11 | FR-PROD-02, FR-FB-01 · BR-08, BR-15, BR-55 | Tính 1 lần cho D4.3 · Đã dùng ở seed 11.5 (FB=false); M2 test RISK-04..06 |
| `API-PROD-10` | 3.2 | `PUT` | `/api/user/products/{id}` | Spring | USER/ADMIN tại SecurityConfig + kiểm tra SELLER/ADMIN trong controller | Path: id; Header: Authorization; Multipart: products (JSON), file | Mặc định · ENV-01, ENV-05 | FR-PROD-02 · BR-08, BR-15 | Sẵn sàng giao M2 · Dùng sản phẩm riêng để không sửa bộ mẫu |
| `API-PROD-11` | 3.2 | `GET` | `/api/seller/products` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01, ENV-04 | FR-PROD-02 · BR-08 | Đã đối chiếu ở 11.4–11.5 · Sẵn sàng giao M2 |
| `API-PROD-12` | 3.2 | `DELETE` | `/api/seller/products/{productId}` | Spring | SELLER / ADMIN | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-PROD-02 · BR-15 | Sẵn sàng giao M2 · Dùng sản phẩm tạo riêng cho test xóa |
| `API-PROD-13` | 3.2 | `PUT` | `/api/seller/products/{productId}/stock` | Spring | SELLER / ADMIN | Path: productId; Header: Authorization; Query: quantity* | Mặc định · ENV-01 | FR-PROD-02 · BR-15 | Sẵn sàng giao M2 · Dùng sản phẩm riêng |
| `API-PROD-14` | 3.2 | `PUT` | `/api/seller/products/{productId}/visibility` | Spring | SELLER / ADMIN | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-PROD-03 · BR-09, BR-10, BR-11 | Sẵn sàng giao M2 (kiểm chứng Q02 SP ẩn ở danh sách công khai/giỏ) |
| `API-PROD-15` | 3.2 | `POST` | `/api/interactions/record` | Spring | Authenticated (JWT) | Header: Authorization; Query: productId* | Mặc định · ENV-01 | FR-PROD-05 · BR-10, BR-56 | Sẵn sàng giao M2 |
| `API-PROD-16` | 3.2 | `GET` | `/api/interactions/my-recommendations` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-PROD-05 · BR-10, BR-56 | Sẵn sàng giao M2 |
| `API-PROD-17` | 3.2 | `GET` | `/api/interactions/product/{productId}` | Spring | Authenticated (JWT — code ghi chú có thể cần ADMIN nhưng chưa chặn) | Path: productId | Mặc định · ENV-01 | FR-PROD-05 · BR-49, BR-56 | Sẵn sàng giao M2 · Kiểm tra thực tế quyền USER vs ADMIN |

### 3.3. Danh mục và cửa hàng (4)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-CAT-01` | 3.3 | `GET` | `/api/categories` | Spring | Public | Không có tham số | Mặc định · ENV-01 | FR-CAT-01 · BR-07 | Đã smoke (SM-03, 9 danh mục gốc; loại trùng alias '/') · Sẵn sàng giao M2 |
| `API-CAT-02` | 3.3 | `GET` | `/api/categories/{id}/children` | Spring | Public | Path: id | Mặc định · ENV-01 | FR-CAT-01 · BR-07 | Sẵn sàng giao M2 |
| `API-CAT-03` | 3.3 | `GET` | `/api/categories/all` | Spring | Public | Không có tham số | Mặc định · ENV-01 | FR-CAT-01 · BR-07 | Đã smoke (SM-04, 26 danh mục) · Sẵn sàng giao M2 |
| `API-CAT-04` | 3.3 | `GET` | `/api/shop/{sellerId}` | Spring | Public | Path: sellerId | Mặc định · ENV-01 | FR-CAT-02 · BR-08, BR-10 | Sẵn sàng giao M2 (dùng ID seller01/seller02 từ seed) |

### 3.4. Giỏ hàng và yêu thích (7)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-CART-01` | 3.4 | `GET` | `/api/cart/items` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-CART-01 · BR-11, BR-13 | Đã smoke (SM-10) · Sẵn sàng giao M2 |
| `API-CART-02` | 3.4 | `PUT` | `/api/cart/items/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization; Query: quantity (1) | Mặc định · ENV-01 | FR-CART-02 · BR-11, BR-13, BR-14 | Sẵn sàng giao M2 |
| `API-CART-03` | 3.4 | `DELETE` | `/api/cart/items/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-CART-03 · BR-13 | Sẵn sàng giao M2 |
| `API-CART-04` | 3.4 | `GET` | `/api/wishlist` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-WISH-01 · BR-12 | Sẵn sàng giao M2 |
| `API-CART-05` | 3.4 | `POST` | `/api/wishlist/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-WISH-01 · BR-12 | Sẵn sàng giao M2 |
| `API-CART-06` | 3.4 | `DELETE` | `/api/wishlist/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-WISH-01 · BR-12 | Sẵn sàng giao M2 |
| `API-CART-07` | 3.4 | `GET` | `/api/wishlist/check/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-WISH-01 · BR-12 | Sẵn sàng giao M2 |

### 3.5. Đặt hàng và quản lý đơn (11)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-ORD-01` | 3.5 | `GET` | `/api/orders/preview` | Spring | Authenticated (JWT) | Header: Authorization; Query: discountVoucherCode, shippingVoucherCode, deliveryType, toDistrictId, toWardCode | Mặc định · ENV-07 | FR-ORD-01 · BR-17, BR-19, BR-22, BR-23 | Kiểm tra giỏ, địa chỉ GHN và ngưỡng voucher (RISK-02, RISK-07). |
| `API-ORD-02` | 3.5 | `GET` | `/api/orders/buy-now/preview` | Spring | Authenticated (JWT) | Header: Authorization; Query: productId*, quantity, discountVoucherCode, shippingVoucherCode, deliveryType, toDistrictId, toWardCode | Mặc định · ENV-07 | FR-ORD-01 · BR-17, BR-19, BR-22, BR-23 | Dùng sản phẩm còn hàng và mã địa chỉ GHN (RISK-02, RISK-07). |
| `API-ORD-03` | 3.5 | `POST` | `/api/orders/create` | Spring | Authenticated (JWT) | Header: Authorization; Query: paymentMethod (1), voucherCode, discountVoucherCode, shippingVoucherCode, deliveryType, toDistrictId, toWardCode | Mặc định · ENV-07, ENV-08, ENV-09 | FR-ORD-02, FR-ORD-03 · BR-11, BR-14, BR-16..24 | Thử COD với GHN Staging. Dùng voucher riêng để kiểm tra RISK-07 và RISK-08. |
| `API-ORD-04` | 3.5 | `POST` | `/api/orders/buy-now/create` | Spring | Authenticated (JWT) | Header: Authorization; Query: productId*, quantity, paymentMethod (1), voucherCode, discountVoucherCode, shippingVoucherCode, deliveryType, toDistrictId, toWardCode | Mặc định · ENV-07, ENV-08, ENV-09 | FR-ORD-02, FR-ORD-03 · BR-11, BR-14, BR-16..24 | Thử COD với GHN Staging. Lưu orderId và orderNumber để đọc lại. |
| `API-ORD-05` | 3.5 | `GET` | `/api/orders/my-orders` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-ORD-04 · BR-30, BR-34 | Dùng đúng Buyer đã tạo đơn. |
| `API-ORD-06` | 3.5 | `GET` | `/api/orders/{orderId}` | Spring | Authenticated (JWT) | Path: orderId; Header: Authorization | Mặc định · ENV-01 | FR-ORD-04 · BR-11, BR-30, BR-34 | Đối chiếu orderNumber với phản hồi tạo cùng đơn (OBS-001). |
| `API-ORD-07` | 3.5 | `POST` | `/api/orders/{orderId}/retry-payment` | Spring | Authenticated (JWT) | Path: orderId; Header: Authorization | Mặc định · ENV-08, ENV-09 | FR-PAY-03 · BR-16, BR-27 | Cần đơn PENDING_PAYMENT còn hạn. |
| `API-ORD-08` | 3.5 | `PUT` | `/api/orders/{orderId}/status` | Spring | Authenticated (JWT) | Path: orderId; Header: Authorization; Query: status* | Mặc định · ENV-01 | FR-ORD-05 · BR-31, BR-32, BR-33, BR-34, BR-37 | Sẵn sàng giao M2 (kiểm tra Q04: Buyer xác nhận FINISHED từ SHIPPED) |
| `API-ORD-09` | 3.5 | `DELETE` | `/api/orders/{orderId}` | Spring | Authenticated (JWT) | Path: orderId; Header: Authorization | Mặc định · ENV-01 | FR-ORD-05 · BR-16, BR-31, BR-33 | Sẵn sàng giao M2 (kiểm tra hủy đơn theo trạng thái) |
| `API-ORD-10` | 3.5 | `GET` | `/api/seller/orders` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-ORD-04 · BR-30, BR-34 | Sẵn sàng giao M2 |
| `API-ORD-11` | 3.5 | `PUT` | `/api/seller/orders/{orderId}/status` | Spring | SELLER / ADMIN | Path: orderId; Header: Authorization; Query: status* | Mặc định · ENV-01 | FR-ORD-04 · BR-32, BR-33, BR-34 | Sẵn sàng giao M2 · Đối chiếu Q04 (người bán không được tự xác nhận FINISHED) |

### 3.6. Thanh toán, hóa đơn và voucher (14)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-PAY-01` | 3.6 | `POST` | `/api/payments/createUrl` | Spring | Authenticated (JWT — qua .anyRequest().authenticated()) | Query: totalPrice*, orderInfo*, orderId* | Mặc định · ENV-08 | FR-PAY-01 · BR-25, BR-27 | Tách kết quả tạo URL local và giao dịch VNPay Sandbox. |
| `API-PAY-02` | 3.6 | `POST` | `/api/payments/createMoMoUrl` | Spring | Authenticated (JWT — qua .anyRequest().authenticated()) | Query: totalPrice*, orderInfo*, orderId* | Mặc định · ENV-09 | FR-PAY-01 · BR-25, BR-27 | Tách kết quả tạo URL local và giao dịch MoMo Test. |
| `API-PAY-03` | 3.6 | `POST` | `/api/payments/methods` | Spring | Authenticated (JWT) | Header: Authorization; Query: name* | Mặc định · ENV-01 | FR-PAY-01 · BR-25 | Sẵn sàng giao M2 · Lưu ý 10_testing_init_fixes đã seed 1=COD, 2=VNPAY, 3=MOMO |
| `API-PAY-04` | 3.6 | `GET` | `/api/payments/vnpay/ipn` | Spring | Public (permitAll trong SecurityConfig) | Query params callback VNPay (vnp_TxnRef, vnp_SecureHash...) | Mặc định · ENV-08 | FR-PAY-02 · BR-26 | Ghi rõ khi mô phỏng IPN với khóa thử local. |
| `API-PAY-05` | 3.6 | `GET` | `/api/payments/vnpay/return` | Spring | Public (permitAll trong SecurityConfig) | Query params callback VNPay; trả HTTP 302 Location | Mặc định · ENV-08 | FR-PAY-02 · BR-26 | Tắt tự chuyển hướng để kiểm tra phản hồi ban đầu. |
| `API-PAY-06` | 3.6 | `GET` | `/api/payments/momo/return` | Spring | Authenticated (CẢNH BÁO: không có permitAll cho /momo/** trong SecurityConfig) | Query params callback MoMo; trả HTTP 302 Location | Mặc định · ENV-09 | FR-PAY-02 · BR-26 | Đối chiếu quyền truy cập khi thiếu JWT. |
| `API-PAY-07` | 3.6 | `POST` | `/api/payments/momo/notify` | Spring | Authenticated (CẢNH BÁO: không có permitAll cho /momo/** trong SecurityConfig) | JSON IPN MoMo (đọc qua HttpServletRequest) | Mặc định · ENV-09 | FR-PAY-02 · BR-26 | Kiểm tra HTTP status và resultCode khi nhận thông báo mô phỏng. |
| `API-PAY-08` | 3.6 | `POST` | `/api/invoices` | Spring | Authenticated (JWT) | Header: Authorization; Query: orderId*, paymentMethodId (1) | Mặc định · ENV-01 | FR-INV-01 · BR-26, BR-28, BR-29 | Sẵn sàng giao M2 (cần orderId thử) |
| `API-PAY-09` | 3.6 | `DELETE` | `/api/invoices/{invoiceId}` | Spring | Authenticated (JWT) | Path: invoiceId; Header: Authorization | Mặc định · ENV-01 | FR-INV-01 · BR-28 | Sẵn sàng giao M2 |
| `API-PAY-10` | 3.6 | `GET` | `/api/vouchers/available` | Spring | Public (permitAll) | Không có tham số | Mặc định · ENV-01, ENV-12 | FR-VOU-01 · BR-20, BR-21 | Sẵn sàng giao M2 (4 mã seed sẵn sàng đọc lại) |
| `API-PAY-11` | 3.6 | `POST` | `/api/vouchers/validate` | Spring | Public (permitAll) | Query: code*, orderAmount* | Mặc định · ENV-01, ENV-12 | FR-VOU-01, FR-VOU-02 · BR-20, BR-21, BR-22, BR-23 | Sẵn sàng giao M2 · Kiểm tra Q07, RISK-07, RISK-08 |
| `API-PAY-12` | 3.6 | `POST` | `/api/vouchers` | Spring | Authenticated (JWT — kiểm tra vai trò Seller trong service) | Header: Authorization; JSON: VoucherCreateDTO | Mặc định · ENV-01 | FR-VOU-01 · BR-20 | Đã dùng ở seed 11.6 · M2 dùng mã riêng test RISK-08 |
| `API-PAY-13` | 3.6 | `GET` | `/api/vouchers/my-vouchers` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01, ENV-12 | FR-VOU-01 · BR-20 | Đã đối chiếu ở seed 11.6 · Sẵn sàng giao M2 |
| `API-PAY-14` | 3.6 | `DELETE` | `/api/vouchers/{id}` | Spring | Authenticated (JWT) | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-VOU-01 · BR-20 | Sẵn sàng giao M2 · Dùng voucher tạo riêng cho test xóa |

### 3.7. Vận chuyển (4)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-SHIP-01` | 3.7 | `GET` | `/api/shipping/provinces` | Spring | Public (permitAll) | Không có tham số | Mặc định · ENV-01, ENV-07 | FR-SHIP-01 · BR-06 | Phân biệt dữ liệu từ GHN Staging với dữ liệu địa giới dự phòng. |
| `API-SHIP-02` | 3.7 | `GET` | `/api/shipping/districts` | Spring | Public (permitAll) | Query: provinceId* | Mặc định · ENV-01, ENV-07 | FR-SHIP-01 · BR-06 | Dùng mã tỉnh GHN tương ứng (RISK-02). |
| `API-SHIP-03` | 3.7 | `GET` | `/api/shipping/wards` | Spring | Public (permitAll) | Query: districtId* | Mặc định · ENV-01, ENV-07 | FR-SHIP-01 · BR-06 | Dùng mã quận, huyện GHN tương ứng (RISK-02). |
| `API-SHIP-04` | 3.7 | `GET` | `/api/shipping/validate` | Spring | Public (permitAll) | Query: productId*, toDistrictId (1542), toWardCode (21012) | Mặc định · ENV-07 | FR-SHIP-02 · BR-06, BR-19, BR-23 | Kiểm tra phương thức khả dụng và phí GHN Staging trước khi đặt đơn. |

### 3.8. Đánh giá, trả hàng và khiếu nại (16)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-REV-01` | 3.8 | `GET` | `/api/reviews/products/{productId}` | Spring | Public (permitAll) | Path: productId | Mặc định · ENV-01 | FR-REV-01 · BR-35 | Sẵn sàng giao M2 |
| `API-REV-02` | 3.8 | `GET` | `/api/reviews/products/{productId}/eligibility` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-REV-01 · BR-35 | Sẵn sàng giao M2 (cần đơn FINISHED để kiểm chứng đủ điều kiện) |
| `API-REV-03` | 3.8 | `POST` | `/api/reviews/products/{productId}` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization; JSON: ReviewRequest | Mặc định · ENV-01 | FR-REV-01 · BR-35, BR-36 | Sẵn sàng giao M2 (cần đơn FINISHED) |
| `API-REV-04` | 3.8 | `POST` | `/api/reviews/products/{productId}/attachments` | Spring | Authenticated (JWT) | Path: productId; Header: Authorization; Query: rating*, comment*; Multipart: images, video | Mặc định · ENV-05 | FR-REV-01 · BR-35, BR-36 | Dùng tệp thử và đối chiếu nội dung sau khi tải lại. |
| `API-REV-05` | 3.8 | `DELETE` | `/api/reviews/products/{productId}/{reviewId}` | Spring | Authenticated (JWT) | Path: productId, reviewId; Header: Authorization | Mặc định · ENV-01 | FR-REV-01 · BR-35 | Sẵn sàng giao M2 |
| `API-REV-06` | 3.8 | `GET` | `/api/reviews/media` | Spring | Public (permitAll) | Query: url* (URL S3 hoặc tham chiếu local) | Mặc định · ENV-05 | FR-REV-01 · BR-36 | Đã kiểm chứng qua ST-05 (Bước 06) · Sẵn sàng giao M2 |
| `API-REV-07` | 3.8 | `GET` | `/api/reviews/media/{filename}` | Spring | Public (permitAll) | Path: filename | Mặc định · ENV-05 | FR-REV-01 · BR-36 | Đã kiểm chứng qua ST-07 (fallback đĩa, Bước 06) · Sẵn sàng giao M2 |
| `API-REV-08` | 3.8 | `POST` | `/api/returns` | Spring | Authenticated (JWT) | Header: Authorization; JSON: ReturnRequestCreateDTO | Mặc định · ENV-01 | FR-RET-01 · BR-33, BR-37, BR-38 | Sẵn sàng giao M2 (cần đơn FINISHED có buyer_confirmed_at trong 24h) |
| `API-REV-09` | 3.8 | `GET` | `/api/returns/my-requests` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-RET-01 · BR-38 | Sẵn sàng giao M2 |
| `API-REV-10` | 3.8 | `GET` | `/api/returns/seller-requests` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-RET-02 · BR-38, BR-39 | Sẵn sàng giao M2 |
| `API-REV-11` | 3.8 | `GET` | `/api/returns/{returnId}` | Spring | Authenticated (JWT) | Path: returnId; Header: Authorization | Mặc định · ENV-01 | FR-RET-01, FR-RET-02 · BR-38 | Sẵn sàng giao M2 |
| `API-REV-12` | 3.8 | `POST` | `/api/returns/{returnId}/respond` | Spring | Authenticated (JWT) | Path: returnId; Header: Authorization; Query: action*; JSON: body (optional) | Mặc định · ENV-01 | FR-RET-02 · BR-38, BR-39, BR-40 | Sẵn sàng giao M2 (kiểm tra Q03 hoàn tiền nội bộ) |
| `API-REV-13` | 3.8 | `POST` | `/api/returns/{returnId}/buyer-decision` | Spring | Authenticated (JWT) | Path: returnId; Header: Authorization; Query: action* | Mặc định · ENV-01 | FR-RET-03 · BR-38, BR-39, BR-40 | Sẵn sàng giao M2 |
| `API-REV-14` | 3.8 | `POST` | `/api/returns/evidence` | Spring | Authenticated (JWT) | Header: Authorization; Multipart: files, file | Mặc định · ENV-05 | FR-RET-01 · BR-38 | Sẵn sàng giao M2 |
| `API-REV-15` | 3.8 | `GET` | `/api/returns/evidence/media` | Spring | Public (permitAll) | Query: url* | Mặc định · ENV-05 | FR-RET-01 · BR-38 | Sẵn sàng giao M2 |
| `API-REV-16` | 3.8 | `GET` | `/api/returns/evidence/media/{filename}` | Spring | Public (permitAll) | Path: filename | Mặc định · ENV-05 | FR-RET-01 · BR-38 | Sẵn sàng giao M2 |

### 3.9. Đăng ký và quản lý cửa hàng (7)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-SHOP-01` | 3.9 | `POST` | `/api/user/seller-applications/documents` | Spring | USER / ADMIN | Header: Authorization; Multipart: idCardFront, idCardBack, businessLicense, foodSafetyDocument | Mặc định · ENV-05 | FR-SHOP-01 · BR-41 | Đã dùng ở seed 11.3 (SeaweedFS) · Sẵn sàng giao M2 |
| `API-SHOP-02` | 3.9 | `POST` | `/api/user/seller-applications` | Spring | USER / ADMIN | Header: Authorization; JSON: SellerApplicationSubmitRequestDTO | Mặc định · ENV-01, ENV-06 | FR-SHOP-01 · BR-06, BR-41, BR-42, BR-43 | Đã dùng ở seed 11.3 · M2 tạo tài khoản mới test RISK-01, RISK-03 |
| `API-SHOP-03` | 3.9 | `GET` | `/api/user/seller-applications/me` | Spring | USER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-SHOP-01 · BR-41, BR-42 | Đã dùng ở seed 11.3–11.4 · Sẵn sàng giao M2 |
| `API-SHOP-04` | 3.9 | `GET` | `/api/seller/shop-settings` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-SHOP-02 · BR-06, BR-41 | Sẵn sàng giao M2 |
| `API-SHOP-05` | 3.9 | `PUT` | `/api/seller/shop-settings` | Spring | SELLER / ADMIN | Header: Authorization; JSON: SellerShopSettingsUpdateRequestDTO | Mặc định · ENV-01 | FR-SHOP-02 · BR-06, BR-41 | Sẵn sàng giao M2 |
| `API-SHOP-06` | 3.9 | `POST` | `/api/seller/shop-settings/avatar` | Spring | SELLER / ADMIN | Header: Authorization; Multipart: file | Mặc định · ENV-05 | FR-SHOP-02 · BR-41 | Đọc lại ảnh từ hồ sơ shop sau khi lưu. |
| `API-SHOP-07` | 3.9 | `GET` | `/api/seller/dashboard` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-SHOP-03, FR-SHOP-04, FR-SHOP-05, FR-SHOP-06, FR-SHOP-07 · BR-44, BR-45, BR-46, BR-47, BR-48 | Sẵn sàng giao M2 (gồm tổng quan, doanh thu, tỷ lệ hủy, top SP) |

### 3.10. Quản trị hệ thống (18)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-ADM-01` | 3.10 | `GET` | `/api/admin/users` | Spring | ADMIN | Header: Authorization; Query: noPage (0), sizePage (20) | Mặc định · ENV-01 | FR-ADM-01 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-02` | 3.10 | `GET` | `/api/admin/users/{id}` | Spring | ADMIN | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-ADM-01 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-03` | 3.10 | `DELETE` | `/api/admin/users/{id}` | Spring | ADMIN | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-ADM-01 · BR-49 | Sẵn sàng giao M2 · Tạo user phụ để test xóa, giữ nguyên bộ mẫu |
| `API-ADM-04` | 3.10 | `POST` | `/api/admin/products` | Spring | ADMIN | Header: Authorization; Multipart: products (JSON), file | Mặc định · ENV-01, ENV-05 | FR-ADM-01 · BR-09, BR-49 | Sẵn sàng giao M2 |
| `API-ADM-05` | 3.10 | `PUT` | `/api/admin/products/{id}` | Spring | ADMIN | Path: id; Header: Authorization; Multipart: products (JSON), file | Mặc định · ENV-01, ENV-05 | FR-ADM-01 · BR-09, BR-49 | Sẵn sàng giao M2 |
| `API-ADM-06` | 3.10 | `DELETE` | `/api/admin/products/{id}` | Spring | ADMIN | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-ADM-01 · BR-09, BR-49 | Sẵn sàng giao M2 |
| `API-ADM-07` | 3.10 | `GET` | `/api/admin/seller-applications` | Spring | ADMIN | Header: Authorization; Query: status (optional) | Mặc định · ENV-01 | FR-ADM-02 · BR-42, BR-49 | Đã dùng ở seed 11.4 · Sẵn sàng giao M2 |
| `API-ADM-08` | 3.10 | `GET` | `/api/admin/seller-applications/{id}/documents/{type}` | Spring | ADMIN | Path: id, type (front/back/business-license/food-safety); Header: Authorization | Mặc định · ENV-05 | FR-ADM-02 · BR-42, BR-49 | Đã dùng ở seed 11.4 (6/6 PDF khớp byte) · Sẵn sàng giao M2 |
| `API-ADM-09` | 3.10 | `PUT` | `/api/admin/seller-applications/{id}/start-review` | Spring | ADMIN | Path: id; Header: Authorization | Mặc định · ENV-01, ENV-06 | FR-ADM-02 · BR-42, BR-43, BR-49 | Đã dùng ở seed 11.4 · M2 dùng hồ sơ mới test RISK-03 |
| `API-ADM-10` | 3.10 | `PUT` | `/api/admin/seller-applications/{id}/review` | Spring | ADMIN | Path: id; Header: Authorization; JSON: SellerApplicationReviewRequestDTO | Mặc định · ENV-01, ENV-06 | FR-ADM-02 · BR-42, BR-43, BR-49 | Đã dùng ở seed 11.4 · M2 dùng hồ sơ mới test RISK-03 |
| `API-ADM-11` | 3.10 | `GET` | `/api/admin/analytics/overview` | Spring | ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-ADM-04 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-12` | 3.10 | `GET` | `/api/admin/analytics/top-products` | Spring | ADMIN | Header: Authorization; Query: limit (10) | Mặc định · ENV-01 | FR-ADM-04 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-13` | 3.10 | `GET` | `/api/admin/analytics/top-sellers` | Spring | ADMIN | Header: Authorization; Query: limit (10) | Mặc định · ENV-01 | FR-ADM-04 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-14` | 3.10 | `GET` | `/api/admin/analytics/escalated-returns` | Spring | ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-ADM-03 · BR-38, BR-40, BR-49 | Sẵn sàng giao M2 |
| `API-ADM-15` | 3.10 | `POST` | `/api/admin/analytics/returns/{returnId}/resolve` | Spring | ADMIN | Path: returnId; Header: Authorization; Query: action*; JSON: body (optional) | Mặc định · ENV-01 | FR-ADM-03 · BR-38, BR-40, BR-49 | Sẵn sàng giao M2 (kiểm tra Q03) |
| `API-ADM-16` | 3.10 | `POST` | `/api/admin/ocop/sync` | Spring | ADMIN | Header: Authorization | Mặc định · ENV-01 (gọi ocop.gov.vn bên ngoài) | FR-ADM-05 · BR-49 | Cron tắt (OCOP_CRAWLER_CRON=-); M2 test gọi thủ công (phụ thuộc mạng ngoài) |
| `API-ADM-17` | 3.10 | `GET` | `/api/admin/ocop/verify` | Spring | ADMIN | Header: Authorization; Query: productName*, producerName | Mặc định · ENV-01 | FR-ADM-05 · BR-49 | Sẵn sàng giao M2 |
| `API-ADM-18` | 3.10 | `GET` | `/api/admin/ocop/products/{productId}/verify` | Spring | ADMIN | Path: productId; Header: Authorization | Mặc định · ENV-01 | FR-ADM-05 · BR-49 | Sẵn sàng giao M2 |

### 3.11. Các chức năng mở rộng (Truy xuất, Story, Chat, Thông báo, Coin/Uy tín, Upload, Livestream, Facebook, AI) (50)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-TRACE-01` | 3.11 | `GET` | `/api/seller/batches` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-TRACE-01 · BR-50 | Đã dùng ở seed 11.5 (8 lô) · Sẵn sàng giao M2 |
| `API-TRACE-02` | 3.11 | `POST` | `/api/seller/batches` | Spring | SELLER / ADMIN | Header: Authorization; JSON: BatchCreateRequestDTO | Mặc định · ENV-01 | FR-TRACE-01 · BR-50 | Đã dùng ở seed 11.5 · Sẵn sàng giao M2 |
| `API-TRACE-03` | 3.11 | `POST` | `/api/farming-journal` | Spring | Authenticated (JWT) | Header: Authorization; Multipart: data (JSON), image; Query: batchId, note, activityType, weatherCondition | Mặc định · ENV-02, ENV-05 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 (lưu MongoDB) |
| `API-TRACE-04` | 3.11 | `GET` | `/api/farming-journal/batch/{batchId}` | Spring | Authenticated (JWT — /api/farming-journal/** cần JWT) | Path: batchId; Header: Authorization | Mặc định · ENV-02 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-05` | 3.11 | `GET` | `/api/farming-journal/my-entries` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-02 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-06` | 3.11 | `GET` | `/api/farming-journal/media` | Spring | Authenticated (JWT) | Query: url*; Header: Authorization | Mặc định · ENV-05 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-07` | 3.11 | `GET` | `/api/farming-journal/media/{filename}` | Spring | Authenticated (JWT) | Path: filename; Header: Authorization | Mặc định · ENV-05 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-08` | 3.11 | `DELETE` | `/api/farming-journal/{id}` | Spring | Authenticated (JWT) | Path: id; Header: Authorization | Mặc định · ENV-02 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-09` | 3.11 | `GET` | `/api/traceability/{batchId}` | Spring | Public (GET permitAll) | Path: batchId | Mặc định · ENV-01, ENV-02 | FR-TRACE-02 · BR-50 | Sẵn sàng giao M2 (dùng UUID lô từ seed 11.5) |
| `API-TRACE-10` | 3.11 | `POST` | `/api/traceability/{batchId}/generate-qr` | Spring | Authenticated (JWT) | Path: batchId; Header: Authorization; Query: baseUrl (http://localhost:3001) | Mặc định · ENV-01 | FR-TRACE-02 · BR-50 | Sẵn sàng giao M2 |
| `API-TRACE-11` | 3.11 | `GET` | `/api/traceability/{batchId}/qr-base64` | Spring | Public (GET permitAll) | Path: batchId; Query: baseUrl (http://localhost:3001) | Mặc định · ENV-01 | FR-TRACE-02 · BR-50 | Sẵn sàng giao M2 |
| `API-STORY-01` | 3.11 | `GET` | `/api/stories` | Spring | Public (GET permitAll) | Query: page (0), size (20) | Mặc định · ENV-01 | FR-STORY-01 · BR-50, BR-51 | Sẵn sàng giao M2 |
| `API-STORY-02` | 3.11 | `GET` | `/api/stories/seller/{sellerId}` | Spring | Public (GET permitAll) | Path: sellerId | Mặc định · ENV-01 | FR-STORY-01 · BR-50, BR-51 | Sẵn sàng giao M2 |
| `API-STORY-03` | 3.11 | `GET` | `/api/seller/stories/my` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-01 | FR-STORY-01 · BR-50, BR-51 | Sẵn sàng giao M2 |
| `API-STORY-04` | 3.11 | `POST` | `/api/seller/stories` | Spring | SELLER / ADMIN | Header: Authorization; Multipart: title, media, content, activityType, batchId | Mặc định · ENV-01, ENV-05 | FR-STORY-01 · BR-50, BR-51 | Sẵn sàng giao M2 |
| `API-STORY-05` | 3.11 | `DELETE` | `/api/seller/stories/{id}` | Spring | SELLER / ADMIN | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-STORY-01 · BR-50, BR-51 | Sẵn sàng giao M2 |
| `API-MSG-01` | 3.11 | `GET` | `/api/messages/conversations` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-MSG-01 · BR-52 | Sẵn sàng giao M2 |
| `API-MSG-02` | 3.11 | `POST` | `/api/messages/conversations/{otherUserId}` | Spring | Authenticated (JWT) | Path: otherUserId; Header: Authorization | Mặc định · ENV-01 | FR-MSG-01 · BR-52 | Sẵn sàng giao M2 |
| `API-MSG-03` | 3.11 | `GET` | `/api/messages/conversations/{conversationId}/messages` | Spring | Authenticated (JWT) | Path: conversationId; Header: Authorization; Query: page (0), size (50) | Mặc định · ENV-01 | FR-MSG-01 · BR-52 | Sẵn sàng giao M2 |
| `API-MSG-04` | 3.11 | `POST` | `/api/messages/conversations/{conversationId}/messages` | Spring | Authenticated (JWT) | Path: conversationId; Header: Authorization; JSON: Map (content) | Mặc định · ENV-01 | FR-MSG-01 · BR-52 | Sẵn sàng giao M2 |
| `API-MSG-05` | 3.11 | `DELETE` | `/api/messages/conversations/{conversationId}` | Spring | Authenticated (JWT) | Path: conversationId; Header: Authorization | Mặc định · ENV-01 | FR-MSG-01 · BR-52 | Sẵn sàng giao M2 |
| `API-NOTI-01` | 3.11 | `GET` | `/api/notifications` | Spring | Authenticated (JWT) | Header: Authorization; Query: page (0), size (20) | Mặc định · ENV-01 | FR-NOTI-01 · BR-52 | Sẵn sàng giao M2 (seller01/02 đã có sẵn 3 thông báo duyệt hồ sơ) |
| `API-NOTI-02` | 3.11 | `GET` | `/api/notifications/unread-count` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-NOTI-01 · BR-52 | Sẵn sàng giao M2 |
| `API-NOTI-03` | 3.11 | `POST` | `/api/notifications/{id}/read` | Spring | Authenticated (JWT) | Path: id; Header: Authorization | Mặc định · ENV-01 | FR-NOTI-01 · BR-52 | Sẵn sàng giao M2 |
| `API-NOTI-04` | 3.11 | `POST` | `/api/notifications/read-all` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-NOTI-01 · BR-52 | Sẵn sàng giao M2 |
| `API-COIN-01` | 3.11 | `GET` | `/api/coins/balance` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-COIN-01 · BR-53 | Sẵn sàng giao M2 |
| `API-COIN-02` | 3.11 | `GET` | `/api/coins/history` | Spring | Authenticated (JWT) | Header: Authorization; Query: page (0), size (20) | Mặc định · ENV-01 | FR-COIN-01 · BR-53 | Sẵn sàng giao M2 |
| `API-TRUST-01` | 3.11 | `GET` | `/api/trust-score/{sellerId}` | Spring | Public (GET permitAll) | Path: sellerId | Mặc định · ENV-01 | FR-TRUST-01 · BR-53 | Sẵn sàng giao M2 |
| `API-TRUST-02` | 3.11 | `POST` | `/api/trust-score/recalculate` | Spring | Authenticated (JWT) | Header: Authorization | Mặc định · ENV-01 | FR-TRUST-01 · BR-53 | Sẵn sàng giao M2 |
| `API-UPL-01` | 3.11 | `POST` | `/api/upload/image` | Gateway | Authenticated (JWT tại Gateway) | Header: Authorization; Multipart: image (tối đa 20MB) | Mặc định · ENV-13 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 (ghi đĩa gateway_uploads + trích EXIF GPS) |
| `API-UPL-02` | 3.11 | `POST` | `/api/upload/multiple` | Gateway | Authenticated (JWT tại Gateway) | Header: Authorization; Multipart: images (tối đa 10 tệp) | Mặc định · ENV-13 | FR-TRACE-01 · BR-50 | Sẵn sàng giao M2 |
| `API-LIVE-01` | 3.11 | `GET` | `/api/livestream/active` | Gateway | Public (optionalAuth) | Không có tham số | Mặc định (Redis) · ENV-03 | FR-LIVE-01 · BR-54 | Kiểm tra danh sách phiên trước và sau khi mở phòng. |
| `API-LIVE-02` | 3.11 | `GET` | `/api/livestream/{streamKey}` | Gateway | Public (optionalAuth) | Path: streamKey | Mặc định (Redis) · ENV-03 | FR-LIVE-01 · BR-54 | Dùng streamKey của phiên thử. |
| `API-LIVE-03` | 3.11 | `GET` | `/api/livestream/{streamKey}/chat-history` | Gateway | Public (optionalAuth) | Path: streamKey | Mặc định (Redis) · ENV-03 | FR-LIVE-01 · BR-54 | Kiểm tra lịch sử chat trong phòng. Tin nhắn cá nhân thuộc TV1. |
| `API-LIVE-04` | 3.11 | `POST` | `/api/livestream/start` | Gateway | Authenticated (JWT tại Gateway) | Header: Authorization; JSON: title, products | livestream · ENV-03, ENV-14 | FR-LIVE-01 · BR-54 | Dùng profile livestream để kiểm tra cùng MediaMTX. |
| `API-LIVE-05` | 3.11 | `PUT` | `/api/livestream/{streamKey}/products` | Gateway | Authenticated (JWT chủ phòng) | Path: streamKey; Header: Authorization; JSON: products | livestream · ENV-03, ENV-14 | FR-LIVE-01 · BR-54 | Đối chiếu sản phẩm của phòng sau khi cập nhật. |
| `API-LIVE-06` | 3.11 | `POST` | `/api/livestream/stop` | Gateway | Authenticated (JWT chủ phòng) | Header: Authorization; JSON: streamKey | livestream · ENV-03, ENV-14 | FR-LIVE-01 · BR-54 | Đối chiếu trạng thái phòng sau khi dừng. |
| `API-LIVE-07` | 3.11 | `POST` | `/api/livestream/{streamKey}/order` | Gateway | Authenticated (JWT tại Gateway) | Path: streamKey; Header: Authorization; JSON: productId, quantity (1..99) | Mặc định / livestream · ENV-03, ENV-01 | FR-LIVE-02 · BR-11, BR-14, BR-16, BR-19, BR-54 | Đối chiếu giỏ và đơn hàng sau khi gọi. Xác minh kết quả thực tế (Q01). |
| `API-FB-01` | 3.11 | `GET` | `/api/seller/facebook/oauth-url` | Spring | SELLER / ADMIN | Header: Authorization; Query: redirectUri* | Mặc định · ENV-11 | FR-FB-01 · BR-55 | Kiểm tra phản hồi khi thiếu cấu hình và ghi riêng OAuth thật. |
| `API-FB-02` | 3.11 | `POST` | `/api/seller/facebook/oauth/callback` | Spring | SELLER / ADMIN | Header: Authorization; Query: code*, redirectUri* | Mặc định · ENV-11 | FR-FB-01 · BR-55 | Kiểm tra callback, dùng Meta Test App khi có yêu cầu. |
| `API-FB-03` | 3.11 | `GET` | `/api/seller/facebook/pages` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-11 | FR-FB-01 · BR-55 | Dùng tài khoản thử và kiểm tra trạng thái liên kết. |
| `API-FB-04` | 3.11 | `GET` | `/api/seller/facebook/check-connected` | Spring | SELLER / ADMIN | Header: Authorization | Mặc định · ENV-11 | FR-FB-01 · BR-55 | Đối chiếu trạng thái khi shop chưa liên kết Page. |
| `API-FB-05` | 3.11 | `POST` | `/api/seller/facebook/publish/product/{productId}` | Spring | SELLER / ADMIN | Path: productId; Header: Authorization; Query: pageId*, message | Mặc định · ENV-11 | FR-FB-01 · BR-55 | Dùng sản phẩm của shop thử. Không đăng công khai. |
| `API-FB-06` | 3.11 | `POST` | `/api/user/products/publish-with-facebook` | Spring | USER/ADMIN tại SecurityConfig + kiểm tra SELLER/ADMIN trong controller | Header: Authorization; Multipart: products (JSON), file; Query: pageId*, message | Mặc định · ENV-01, ENV-05, ENV-11 | FR-FB-01, FR-PROD-02 · BR-08, BR-15, BR-55 | Đối chiếu riêng việc lưu sản phẩm và đăng bài, kể cả khi nhận HTTP 207. |
| `API-AI-01` | 3.11 | `POST` | `/api/search/embed-product` | FastAPI | Public (qua Gateway proxy) | JSON: EmbedProductRequest (product_id, product_name, description, category, price, image) | ai · ENV-14 | FR-AI-02 · BR-10, BR-55 | Bật profile ai và dùng sản phẩm thử. |
| `API-AI-02` | 3.11 | `POST` | `/api/search/embed-bulk` | FastAPI | Public (qua Gateway proxy) | JSON: BulkEmbedRequest (products[]) | ai · ENV-14 | FR-AI-02 · BR-10, BR-55 | Nạp vector thử vào Qdrant trước khi tìm kiếm. |
| `API-AI-03` | 3.11 | `GET` | `/api/search/semantic` | FastAPI | Public (qua Gateway proxy) | Query: q*, limit (10), category | ai · ENV-14 | FR-AI-02 · BR-10, BR-55 | Đối chiếu kết quả với sản phẩm đã nạp vector. |
| `API-AI-04` | 3.11 | `DELETE` | `/api/search/product/{product_id}` | FastAPI | Public (qua Gateway proxy) | Path: product_id | ai · ENV-14 | FR-AI-02 · BR-55 | Chỉ xóa vector thử do bạn tạo. |
| `API-AI-05` | 3.11 | `POST` | `/api/chatbot/message` | FastAPI | Public (qua Gateway proxy) | JSON: ChatRequest (message) | ai · ENV-10, ENV-14 | FR-AI-02 · BR-55 | Phân biệt lỗi đầu vào, phản hồi dự phòng và kết quả từ Groq. |
| `API-AI-06` | 3.11 | `POST` | `/api/ai/generate-post` | FastAPI | Public (qua Gateway proxy) | Multipart: images (List[UploadFile], tối đa 5 ảnh, 20MB/ảnh) | ai · ENV-10, ENV-14 | FR-AI-01 · BR-55 | Dùng ảnh thử. Ghi rõ nguồn sinh nội dung và kết quả dự phòng. |

### 3.12a. Hạ tầng Health Check (3)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-INFRA-01` | 3.12a | `GET` | `/health` | Gateway | Public | Gọi qua {{baseUrl}}/health | Mặc định · ENV-13 | Ngoài FR (Hạ tầng) | Đã smoke (SM-02 Pass) · Kiểm tra sẵn sàng Gateway |
| `API-INFRA-02` | 3.12a | `GET` | `/health` | Spring | Public | Gọi trực tiếp {{springUrl}}/health (không qua Gateway proxy) | Mặc định · ENV-13 | Ngoài FR (Hạ tầng) | Đã smoke (SM-01 Pass) · Kiểm tra sẵn sàng Spring |
| `API-INFRA-03` | 3.12a | `GET` | `/health` | FastAPI | Public | Gọi trực tiếp {{aiUrl}}/health (không qua Gateway proxy) | ai · ENV-14 | Ngoài FR (Hạ tầng) | Bật profile ai để kiểm tra FastAPI. |

### 3.12b. Tuyến nội bộ, Webhook & Kênh Realtime (Ngoài phạm vi Postman thuần) (5)

| Mã API | Nhóm SRS | Method | Path | Đích | Quyền | Đầu vào chính | Profile & ENV | FR / BR | Trạng thái M1 & Ghi chú |
|---|---|---|---|---|---|---|---|---|---|
| `API-EXCL-01` | 3.12b | `POST` | `/api/internal/orders/live` | Spring | Authenticated (không có trong springProxy Gateway; gọi nội bộ từ Gateway) | JSON: Map (buyerId, productId, quantity) | Mặc định / livestream · Nội bộ | FR-LIVE-02 (nội bộ) | Loại trừ khỏi luồng public Postman (gọi gián tiếp qua API-LIVE-07; giữ riêng để minh bạch M3) |
| `API-EXCL-02` | 3.12b | `POST` | `/api/livestream/auth/publish` | Gateway | Webhook nội bộ MediaMTX (không rate-limit) | JSON: path, action, ip | livestream · Nội bộ MediaMTX | FR-LIVE-01 (webhook) | Loại trừ khỏi Postman người dùng (webhook do MediaMTX gọi tự động) |
| `API-EXCL-03` | 3.12b | `POST` | `/api/livestream/auth/unpublish` | Gateway | Webhook nội bộ MediaMTX (không rate-limit) | JSON: path | livestream · Nội bộ MediaMTX | FR-LIVE-01 (webhook) | Loại trừ khỏi Postman người dùng (webhook do MediaMTX gọi tự động) |
| `API-EXCL-04` | 3.12b | `GET` | `/api/sse` | Gateway | JWT (Header Authorization hoặc query ?token=) | Header Authorization hoặc Query: token (EventSource stream keep-alive) | Mặc định · SSE stream | FR-ORD-04, FR-NOTI-01, FR-MSG-01 | Ngoài phạm vi Postman request-response thuần (kết nối streaming dài) |
| `API-EXCL-05` | 3.12b | `WS` | `/ws (Socket.io: /live, /orders, /notifications, /dm)` | Gateway | Tùy namespace (/live optional; /orders, /notifications, /dm cần handshake auth.token) | Events: join-room, chat-message, chat-pin, chat-unpin, live-order, update-products, leave-room, dm:send, dm:typing | Mặc định / livestream · Socket.io | FR-LIVE-01, FR-LIVE-02, FR-ORD-04, FR-NOTI-01, FR-MSG-01 | Ngoài phạm vi HTTP Postman thuần (kênh realtime WebSocket) |
