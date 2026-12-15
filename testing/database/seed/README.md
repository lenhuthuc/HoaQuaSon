# Seed dữ liệu nghiệp vụ mẫu (D5.4)

## Phạm vi hiện tại 11.1–11.7

Chạy từ thư mục gốc sau khi 7 dịch vụ `hqs-testing` sẵn sàng và đã hoàn tất `post-init`. Dùng cấu hình local mặc định, `ADMIN_EMAILS=admin01@example.test`, Mailpit và SeaweedFS (chạy được cả khi để trống `GHN_TOKEN` lẫn khi đã bật GHN Staging).

1. `python testing/scripts/hqs.py seed --check-only` kiểm tra môi trường và 4 tuyến địa giới chuẩn, chưa tạo tài khoản.
2. `python testing/scripts/hqs.py seed` tạo 1 Admin, 2 Buyer, 2 ứng viên bán hàng, 4 địa chỉ và duyệt 2 hồ sơ cá nhân. Mỗi hồ sơ có 3 PDF chỉ chứa nhãn TEST. Sau đó mỗi shop tạo 4 lô, 6 sản phẩm có ảnh và 2 voucher. Script đối chiếu dữ liệu mẫu rồi dừng trước khi áp mã hay tạo đơn. Chưa hỗ trợ `--with-ai`.
3. Dùng `testing/postman/collections/00-auth-and-smoke.postman_collection.json` với **environment riêng trên máy** `testing/postman/environments/hqs-testing.seed.local.json`. Chạy riêng thư mục `00 - Auth`. Thư mục smoke sẽ tạo tài khoản khác nếu chạy toàn bộ. Ba request đăng nhập dùng admin01, buyer01 và seller01. Để thử tài khoản thứ hai, dùng các biến `buyer02Email`, `buyer02Password` hoặc `seller02Email`, `seller02Password` khi tạo request riêng.

Mật khẩu được tạo ngẫu nhiên trên từng máy. Giữ file local và `testing/tmp/seed-accounts.json` trên máy, không commit, chia sẻ hay tải lên dịch vụ bên ngoài. File example để trống mật khẩu. Tên địa chỉ khớp duy nhất trong bảng địa giới local (`Hà Nội / Ba Đình / Trúc Bạch`, `TP.HCM / Thủ Đức / Linh Xuân`, `Đà Nẵng / Hải Châu / Thạch Thang`, `Cần Thơ / Ninh Kiều / Cái Khế`), đồng thời các trường `ghnProvinceId / ghnDistrictId / ghnWardCode` dùng **mã GHN Staging tương ứng** (`201/1484/1A0113`, `202/3695/90735`, `203/1526/40111`, `220/1572/550109`) để bộ dữ liệu mẫu chạy đồng nhất trên cả máy không bật `GHN_TOKEN` và máy bật GHN Staging. Ca kiểm tra lỗi `RISK-02` (gửi nhầm mã local vào trường `ghn*`) được thực hiện riêng ở M2 bằng tài khoản/dữ liệu thử phụ.

Chạy lại sau khi kiểm tra nguyên nhân gián đoạn. Script đọc lại tài khoản và hồ sơ, tiếp tục từ SUBMITTED hoặc UNDER_REVIEW, chỉ kiểm tra lại APPROVED. Nếu thiếu thông tin đăng nhập cũ, hồ sơ không khớp hoặc cờ `uploadPending` còn bật, kiểm tra dữ liệu và tệp đã ghi trước khi tiếp tục. Không tự reset hay nộp lại. Dữ liệu ghi qua API, SQL chỉ đọc để đối chiếu. Kết quả seed không thay thế kiểm thử bằng Postman.

## Sản phẩm mẫu ở bước 11.5

[Danh sách P01–P12](../../scripts/seed_products.py) quy định giá, trọng lượng và tồn kho mong đợi. Hai quy cách cùng loại của cùng shop có thể chung lô. Tên lô, mã sản phẩm và ID trên mỗi máy được ánh xạ trong `testing/tmp/seed-accounts.json`. Khi làm việc với Postman, lấy ID trên máy đang chạy. Ảnh PNG được tạo trong bộ nhớ, lưu qua API tạo sản phẩm với Facebook tắt. Dữ liệu xuất xứ và hạn sử dụng chỉ phục vụ kiểm thử.

Chạy lại seed sẽ đối chiếu dữ liệu với mẫu. Nếu sản phẩm đã đổi tên, sai ảnh, khác tồn kho hoặc trùng tên không khớp, kiểm tra nguyên nhân trước khi tiếp tục. Để giữ bộ mẫu, nên tạo sản phẩm riêng cho kịch bản thay đổi dữ liệu. Script chỉ phục vụ chuẩn bị M1. Thành viên vẫn tự xây dựng và chạy các collection theo module trong M2.

## Voucher và kiểm tra bàn giao 11.6–11.7

[Script voucher](../../scripts/seed_vouchers.py) dùng `POST /api/vouchers` và đọc lại `GET /api/vouchers/my-vouchers` theo từng Seller. Các mức tiền trong bảng tính bằng đồng.

| Seller | Mã | Mức giảm | Đơn tối thiểu | Trần giảm theo phần trăm |
|---|---|---:|---:|---:|
| seller01 | KCPM10 | 10% | 100.000 | 50.000 |
| seller01 | KCPM20K | 20.000 | 150.000 | — |
| seller02 | KCPM15 | 15% | 200.000 | 75.000 |
| seller02 | KCPM30K | 30.000 | 300.000 | — |

Mỗi mã có 100 lượt, hiệu lực 90 ngày tính từ một phút trước lúc tạo trên máy đó. Mốc thời gian lưu theo UTC trong `testing/tmp/seed-accounts.json`. Chạy lại giữ nguyên ID, thời hạn và số lượt đã dùng. Nếu trùng mã khác chủ, sai điều kiện, bị vô hiệu, hết hạn, hết lượt hoặc mất mã đã ghi nhận, script dừng để kiểm tra. Không tự gia hạn hay xóa dữ liệu.

Khi tái tạo trên máy mới, chạy lại `python testing/scripts/hqs.py seed` ngay sau lượt đầu. Đối chiếu kết quả 11.7 với 5 tài khoản mẫu, 4 địa chỉ, 2 shop, 8 lô, 12 sản phẩm, 12 ảnh chính và 4 voucher. Lượt hai phải báo tạo mới 0 tài khoản, 0 lô, 0 sản phẩm, 0 voucher. Dữ liệu ngoài bộ mẫu được đếm riêng. Trong Postman chạy riêng `00 - Auth` theo hướng dẫn trên, kiểm tra 3 phản hồi HTTP 200 và mỗi phản hồi có access token. Khi bàn giao, không đính kèm mật khẩu, token hay file môi trường riêng.

Giữ các ca kiểm tra ngưỡng, số tiền giảm, áp mã vào đơn, lượt sử dụng và phân quyền cho thành viên phụ trách M2. Dùng mã thử riêng khi cần thay đổi dữ liệu.

## Phạm vi dự kiến sau Bước 11

- Dữ liệu mẫu thông thường (Admin, Buyer, Seller, Sản phẩm, Địa chỉ, Voucher) **ưu tiên tạo qua API** bằng `python testing/scripts/hqs.py seed`.
- Thư mục `testing/database/seed/` chỉ dành cho **ngoại lệ SQL seed** khi luồng tạo qua API bị chặn bởi phụ thuộc ngoài.
- Khi viết seed đơn hàng, tuân thủ đúng `OrderStatus` của hệ thống (`SHIPPED` để test nhận hàng, `FINISHED` kèm `buyer_confirmed_at` trong vòng 24 giờ theo `BR-37` để test đánh giá/trả hàng, `PENDING_PAYMENT` cho `retry-payment` — **không có `DELIVERED`**) và ghi rõ trong báo cáo là dữ liệu nạp sẵn.
