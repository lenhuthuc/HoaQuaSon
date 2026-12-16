# Tạo dữ liệu mẫu và tìm ID cho Postman

[Chạy môi trường](../../README.md) · [Kiểm tra cấu trúc database](../post-init/README.md) · [Mở hướng dẫn Postman](../../postman/README.md)

## 1. Tạo dữ liệu trên máy của bạn

Sau khi `post-init` thành công, chạy lần lượt ở thư mục gốc `HoaQuaSon`.

```sh
python testing/scripts/hqs.py seed --check-only
python testing/scripts/hqs.py seed
```

Lệnh đầu kiểm tra điều kiện và số tài khoản hiện có. Lệnh sau tạo dữ liệu qua API, đối chiếu lại bằng API và database. Khi hoàn tất, bạn có **5 tài khoản, 4 địa chỉ, 2 shop đã duyệt, 8 lô, 12 sản phẩm có ảnh và 4 voucher**. Chưa có đơn mẫu, đánh giá hoặc dữ liệu vector. Khi cần kiểm tra khả năng chạy lại, chạy `seed` thêm một lần ngay sau lượt đầu, trước khi sửa dữ liệu. Lượt sau phải dùng lại bộ mẫu và không tạo trùng.

## 2. Chọn tài khoản và lấy ID

| Tài khoản | Mục đích | Dữ liệu có sẵn |
|---|---|---|
| `admin01` | Quản trị và duyệt hồ sơ | Quyền Admin, biến `adminToken` |
| `buyer01` | Giỏ hàng, mua, đánh giá | Hà Nội, biến `buyerToken` |
| `buyer02` | Kiểm tra dữ liệu của người dùng khác | TP.HCM |
| `seller01` | Quản lý KCPM Farm One | Đà Nẵng, P01–P06, biến `sellerToken` |
| `seller02` | Quản lý KCPM Farm Two | Cần Thơ, P07–P12 |

- **Đăng nhập.** `testing/postman/environments/hqs-testing.seed.local.json` chứa mật khẩu ngẫu nhiên cho máy bạn. Trong Postman, `00 - Auth` đăng nhập `admin01`, `buyer01` và `seller01`. Muốn dùng tài khoản thứ hai, tạo request đăng nhập riêng với `{{buyer02Email}}` và `{{buyer02Password}}` hoặc `{{seller02Email}}` và `{{seller02Password}}`. Lưu token thứ hai vào biến local riêng.
- **Tra ID.** Xem `testing/tmp/seed-accounts.json` trên máy mình. Chẳng hạn, lấy `seller01.products.P01` làm `productId` và `seller01.userId` làm `sellerId`. Xem `batches` để tìm ID lô. Mã P01 là nhãn dữ liệu thử. ID thực tế phụ thuộc máy.
- **Giữ bộ mẫu.** Tạo tài khoản phụ cho ca đổi mật khẩu, nộp hồ sơ Seller, khóa hoặc xóa tài khoản. Tạo sản phẩm và voucher riêng cho ca thay đổi kho, đặt hàng hoặc tiêu lượt. Không chia sẻ hai tệp local kể trên.

## 3. Địa chỉ và đơn hàng

Cấu hình nhóm đã chuẩn bị GHN Staging. Có thể lưu địa chỉ bằng dữ liệu địa giới local, còn việc tính phí và đặt đơn COD cần phương thức vận chuyển khả dụng. Dùng các mã GHN trong bảng khi request yêu cầu mã giao hàng.

| Tài khoản | Địa chỉ mẫu | Tỉnh GHN | Quận/huyện GHN | Phường/xã GHN |
|---|---|---:|---:|---|
| buyer01 | Hà Nội / Ba Đình / Trúc Bạch | 201 | 1484 | `1A0113` |
| buyer02 | TP.HCM / Thủ Đức / Linh Xuân | 202 | 3695 | `90735` |
| seller01 | Đà Nẵng / Hải Châu / Thạch Thang | 203 | 1526 | `40111` |
| seller02 | Cần Thơ / Ninh Kiều / Cái Khế | 220 | 1572 | `550109` |

Ví dụ, buyer01 mua hàng của seller01 thì nhập `toDistrictId=1484` và `toWardCode=1A0113` nếu request có hai tham số này. Kiểm tra `API-SHIP-04` rồi xem trước đơn. Ghi lại `orderId` từ lần tạo đơn của bạn. Đánh giá hoặc trả hàng cần chuẩn bị đơn đủ điều kiện theo SRS.

## 4. Voucher mẫu

Các mức tiền tính bằng đồng. Mỗi mã có 100 lượt, hiệu lực 90 ngày tính từ một phút trước khi tạo. ID và hạn dùng được lưu trên máy bạn.

| Seller | Mã | Mức giảm | Đơn tối thiểu | Trần giảm theo phần trăm |
|---|---|---:|---:|---:|
| seller01 | KCPM10 | 10% | 100.000 | 50.000 |
| seller01 | KCPM20K | 20.000 | 150.000 | — |
| seller02 | KCPM15 | 15% | 200.000 | 75.000 |
| seller02 | KCPM30K | 30.000 | 300.000 | — |

## 5. Nếu tạo dữ liệu bị gián đoạn

Giữ nguyên file môi trường và `testing/tmp/seed-accounts.json`. Xem bước cuối cùng thành công, kiểm tra container và xử lý nguyên nhân trước khi chạy lại. Script có thể tiếp tục hồ sơ đang duyệt nhưng sẽ dừng nếu dữ liệu không khớp, thiếu thông tin đăng nhập, có tệp đang chờ xác minh hoặc voucher hết hạn. Không tự xóa volume hoặc nộp lại hồ sơ.

Để tra chính xác trường dữ liệu, xem các script [tài khoản](../../scripts/seed_accounts.py), [sản phẩm](../../scripts/seed_products.py) và [voucher](../../scripts/seed_vouchers.py).
