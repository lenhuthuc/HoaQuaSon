# Kiểm thử API bằng Postman

**Bạn cần làm gì?** Tìm tên mình trong bảng phân công, import đúng collection, chạy thử đăng nhập rồi kiểm tra từng API theo yêu cầu. Cuối task, nộp các collection đã bổ sung kiểm tra, kết quả và bằng chứng.

[Chạy môi trường lần đầu](../README.md) · [Dữ liệu mẫu](../database/seed/README.md) · [SRS 0.4](https://bengame2006.atlassian.net/wiki/spaces/K/pages/21430460) · [Danh mục API](../inventory/api-inventory.md) · [Ghi kết quả](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22609951) · [Báo lỗi](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22675460)

## 1. Tìm phần việc của bạn

M2 là giai đoạn mỗi thành viên kiểm thử phần nghiệp vụ được giao. Có **5 task, 13 collection nghiệp vụ và 158 endpoint**. Trong [thư mục collections](collections/), lấy các file có số đầu trùng với dòng của bạn. Ai cũng dùng thêm bộ `00` để đăng nhập và kiểm tra môi trường. Bộ này không tính vào số API được giao.

| Thành viên | Collection | API | Phạm vi theo tiền tố mã API | Nhánh đề xuất |
|---|---|---:|---|---|
| TV1 · Nhân (nhóm trưởng) | 01, 03, 04, 13 | 30 | AUTH (10), CAT (4), CART (7), MSG (5), NOTI (4) | `test/tv1-auth-cart` |
| TV2 · Thơ | 02, 09, 12 | 30 | PROD (17), SHOP (7), FB (6) | `test/tv2-products-shop-fb` |
| TV3 · Tiến | 08, 10 | 34 | REV (16), ADM (18) | `test/tv3-reviews-admin` |
| TV4 · Hải | 05, 06, 07 | 29 | ORD (11), PAY (14), SHIP (4) | `test/tv4-orders-payments` |
| TV5 · Huy | 11 | 35 | TRACE (11), STORY (5), COIN (2), TRUST (2), UPL (2), LIVE (7), AI (6) | `test/tv5-extensions` |

Mỗi API có một request mẫu. Một API có thể cần nhiều kịch bản. Ví dụ, xem giỏ hàng khi đã đăng nhập và khi thiếu token là hai kịch bản của cùng `API-CART-01`.

## 2. Import và đăng nhập

1. Hoàn tất [khởi chạy và tạo dữ liệu](../README.md). Mở Postman Desktop trên máy của bạn và dùng nơi làm việc local để giữ thông tin đăng nhập riêng.
2. Chọn **Import** và mở `testing/postman/environments/hqs-testing.seed.local.json` do lệnh `seed` tạo. File `hqs-testing.example.postman_environment.json` chỉ là mẫu, chưa có mật khẩu.
3. Import [00-auth-and-smoke](collections/00-auth-and-smoke.postman_collection.json) và các collection ở mục 1. Chọn môi trường **Hoa Qua Son - Seed LOCAL**.
4. Lần đầu, chạy cả thư mục **01 - Smoke Test (SM-01..SM-10)** theo thứ tự. Mốc tham khảo là 10 request và 20 kiểm tra đạt. SM-07 tạo một tài khoản thử mới và SM-08 ghi token của tài khoản này vào `buyerToken`.
5. **Chạy riêng thư mục 00 - Auth sau cùng.** Ba lệnh đăng nhập phải trả HTTP 200 và lưu `adminToken`, `buyerToken`, `sellerToken` của admin01, buyer01, seller01. Khi token hết hạn hoặc vừa chạy smoke, chỉ cần chạy lại thư mục này.

## 3. Từ request mẫu đến kịch bản kiểm thử

- Tra mã `API-*` trong [danh mục](../inventory/api-inventory.md) để xem quyền, đầu vào, yêu cầu chức năng (FR) và quy tắc nghiệp vụ (BR). Đọc kỳ vọng trong SRS trước khi gửi.
- Điền giá trị còn thiếu trong Environment như `productId`, `orderId`, `otherUserId`. Lấy ID từ phản hồi trên máy bạn hoặc [bộ dữ liệu mẫu](../database/seed/README.md). Với tệp đính kèm, chọn tệp thử trên máy. Giữ biến `{{...}}` trong request để người khác chạy lại được.
- Gửi từng request theo thứ tự nghiệp vụ. Đọc mã HTTP, nội dung phản hồi và kiểm tra thay đổi thực tế, chẳng hạn đọc lại qua GET hoặc xem thư trong [Mailpit](http://localhost:8025).
- Bổ sung `pm.test(...)` trong phần script sau phản hồi. Giữ mã API trong tên request, thêm mô tả khi nhân bản cho ca dữ liệu sai, thiếu quyền, tài nguyên không tồn tại hoặc trạng thái không hợp lệ. Chọn các ca phù hợp với từng API.
- Dùng dữ liệu thử riêng cho thao tác sửa, xóa, đổi mật khẩu, thay tồn kho hoặc tiêu lượt voucher. Đọc lại tham số trước khi chạy cả thư mục để tránh các request làm thay đổi dữ liệu của nhau.

**Ví dụ với API-CART-01.** Chạy `00 - Auth`, mở `GET {{baseUrl}}/api/cart/items` và gửi với `buyerToken`. Giỏ mới có thể rỗng. Sau khi thêm một sản phẩm thử bằng API-CART-02, gọi lại API-CART-01 và đối chiếu đúng sản phẩm, số lượng và tài khoản. HTTP 200 chỉ là một phần của kết quả cần kiểm tra.

## 4. Nội dung từng task

### TV1 · Nhân (nhóm trưởng) — Tài khoản, danh mục, giỏ hàng, tin nhắn và thông báo

Kiểm tra đăng nhập, refresh, OTP qua Mailpit, hồ sơ và avatar. Kiểm tra danh mục, trang shop, giỏ và yêu thích. Dùng hai tài khoản để gửi, đọc và xóa hội thoại cá nhân. Đối chiếu số thông báo chưa đọc trước và sau khi đánh dấu từng tin hoặc toàn bộ. Chat trong livestream thuộc Huy (TV5).

### TV2 · Thơ — Sản phẩm, quản lý shop và Facebook

Kiểm tra tìm kiếm, ảnh, tồn kho, hiển thị và tương tác. Nộp hồ sơ Seller, kiểm tra cài đặt và dashboard. Phân biệt API-PROD-09, API-FB-05 và API-FB-06. Kiểm tra quyền và phản hồi khi chưa liên kết Page. Không đăng công khai. Thử riêng lô không hợp lệ, tồn kho chỉ có quantity và tệp ảnh sau khi tạo sản phẩm thất bại (RISK-04–06).

### TV3 · Tiến — Đánh giá, đổi trả và quản trị

Tạo đơn COD riêng qua GHN Staging, chuẩn bị trạng thái FINISHED và thời điểm người mua xác nhận phù hợp. Kiểm tra đánh giá, bằng chứng, đổi trả và xử lý tranh chấp qua các vai trò. Kiểm tra quản trị tài khoản, sản phẩm, duyệt Seller (RISK-03), thống kê và OCOP. Ghi riêng phần phụ thuộc dịch vụ ngoài.

### TV4 · Hải — Đơn hàng, thanh toán, hóa đơn, voucher và vận chuyển

Đối chiếu địa giới, phí GHN, đặt từ giỏ và mua ngay, chuyển trạng thái đơn, hóa đơn và voucher. Kiểm tra lại OBS-001 bằng cách so sánh orderNumber khi tạo và đọc cùng đơn. Chú ý địa giới trùng tên, mã GHN, ngưỡng voucher và mã viết hoa/thường (RISK-01–02, RISK-07–08). Tách kết quả callback mô phỏng khỏi giao dịch sandbox. Không giao dịch thật.

### TV5 · Huy — Truy xuất, tin ngắn, xu, uy tín, tải ảnh, livestream và AI

Kiểm tra lô, nhật ký canh tác, QR, tin ngắn, xu, điểm uy tín và tải ảnh. Kiểm tra phiên livestream nội bộ, lịch sử chat phòng (API-LIVE-03), gắn sản phẩm và đặt hàng. Dùng profile `ai` cho API-AI-01 đến API-AI-04. Tách riêng kết quả chatbot, tạo bài từ ảnh và phát video MediaMTX. Facebook thuộc Thơ (TV2).

### Phạm vi tích hợp

**Làm trước** các luồng local và GHN Staging bằng cấu hình thử chung của nhóm. Khi thiếu quyền hoặc dịch vụ ngoài, kiểm tra cách ứng dụng xử lý đầu vào và báo lỗi. Một phản hồi từ chối đúng kỳ vọng chỉ chứng minh kịch bản từ chối đó.

**Khi phạm vi được xác nhận**, ghi riêng VNPay Sandbox, MoMo Test, Groq, OpenRouter, Facebook OAuth và phát video qua MediaMTX. Phân biệt kết quả chạy trên máy (Local), hệ thống thử của nhà cung cấp (Sandbox), dịch vụ mô phỏng (Mock) và cơ chế dự phòng (Fallback). Không thanh toán thật hoặc đăng công khai.

## 5. Ghi kết quả và nộp bài

| Kết quả | Khi sử dụng |
|---|---|
| Pass | Kết quả thực tế phù hợp kỳ vọng của kịch bản. |
| Fail | Đã tái hiện sai lệch trong điều kiện hợp lệ, có bằng chứng. |
| Blocked | Đã kiểm tra và xác nhận một trở ngại khiến kịch bản không thể tiếp tục. Ghi nguyên nhân và điều kiện chạy lại. |
| Not Run | Chưa chạy, kể cả khi còn bước cấu hình thông thường. |

1. Ghi từng kịch bản vào [Page 05](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22609951). Nêu mã API, vai trò, đầu vào, kỳ vọng, thực tế, môi trường và bằng chứng đã che thông tin riêng. Số endpoint và số kịch bản được tính riêng.
   - Khi cộng theo endpoint, mỗi API chỉ tính một lần. Theo quy ước đề xuất ở Page 05, ưu tiên Fail, rồi Blocked, rồi Not Run nếu còn kịch bản bắt buộc tương ứng. Chỉ ghi Pass khi mọi ca bắt buộc đều đạt.
2. Nếu có lỗi tái hiện được, ghi bước tái hiện và liên kết Jira tại [Page 06](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22675460). Nếu một tích hợp ngoài phạm vi, ghi rõ giới hạn đó.
3. Export collection của bạn về đúng tên trong `testing/postman/collections/`. Chỉ đưa file được giao vào pull request. Giữ nguyên collection `00`, mã ứng dụng và cấu hình chung.
4. Kiểm tra `git status --short` và `git diff` trước khi commit. Không đưa Environment local, token, OTP, khóa API, mật khẩu hoặc đường dẫn cá nhân vào Git hay ảnh chụp. Gửi pull request từ nhánh ở mục 1 về `main` sau khi nhóm trưởng xác nhận nhánh nền và đính kèm liên kết kết quả trong task.
