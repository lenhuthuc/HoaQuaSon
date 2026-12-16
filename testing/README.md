# Kiểm thử API Hoa Quả Sơn trên máy cá nhân

**Lần đầu tham gia nhóm?** Làm lần lượt các bước dưới đây từ thư mục gốc `HoaQuaSon`, nơi có `docker-compose.testing.yml`. Sau khi đăng nhập thành công, mở [bảng phân công và hướng dẫn Postman](postman/README.md). Mỗi người tự dựng dữ liệu trên máy mình trong task được giao.

[Phân công](postman/README.md) · [Tra cứu API](inventory/api-inventory.md) · [Dữ liệu mẫu](database/seed/README.md) · [Hướng dẫn trên Confluence](https://bengame2006.atlassian.net/wiki/spaces/K/pages/22609926)

## 1. Kiểm tra trước khi chạy

- Trước khi tạo nhánh cá nhân, đối chiếu kết quả `git rev-parse HEAD` với mã commit nhóm trưởng gửi cho cả nhóm. Mỗi người tạo [nhánh của mình](postman/README.md) từ cùng mốc này.
- Kiểm tra thư mục `testing/postman/collections/` có đủ 14 file. Bộ `00` dùng chung. Các file `01–13` chứa 158 API nghiệp vụ, trong đó `11` có 35 request và `13` có 9 request. Nếu thiếu file, kiểm tra lại phiên bản trước khi import.
- Chuẩn bị Git, Docker Engine 24+ và Compose v2 (nếu dùng Docker Desktop, bật Linux containers), Python 3.10 trở lên và Postman Desktop. Script dùng thư viện chuẩn của Python.
- Chỉ cần cụm mặc định để bắt đầu. Dự trù khoảng 4 GB RAM trống và 5 GB đĩa trống cho cụm mặc định. Chưa cần chạy frontend, cài Java, Node.js, mở tunnel hoặc đăng ký tài khoản dịch vụ bên ngoài.

```sh
git status -sb
git rev-parse HEAD
git ls-tree --name-only HEAD testing/postman/collections/
docker compose version
python --version
```

Nếu máy dùng `python3` hoặc `py -3`, thay `python` trong các lệnh dưới đây bằng lệnh tương ứng.

## 2. Tạo cấu hình và bật 7 dịch vụ

```sh
python testing/scripts/hqs.py init-env
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local up -d --build
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local ps
```

`init-env` tạo `.env.testing.local` cho máy bạn. Nếu tệp đã tồn tại, lệnh giữ nguyên cấu hình. Nhóm dùng chung GHN Staging để thử phí giao hàng. Spring gửi thư vào Mailpit và lưu tệp qua SeaweedFS trong Docker. Khóa thanh toán tự sinh chỉ phục vụ mô phỏng local.

| Dịch vụ | Cổng mặc định trên máy | Cách nhận biết đã sẵn sàng |
|---|---|---|
| Gateway | 3000 | [Health Gateway](http://localhost:3000/health) trả `ok` |
| Spring Boot | 8080 | [Health Spring](http://localhost:8080/health) trả `ok` |
| PostgreSQL, MongoDB, Redis | 5432, 27017, 6379 | Cả ba báo `healthy` |
| Mailpit | 8025 | Mở được [hộp thư thử](http://localhost:8025) |
| SeaweedFS | 8333 | Hiện `Up`. Dịch vụ này không có healthcheck trong Compose |

Đợi Spring và Gateway báo `healthy`. Nếu còn `starting`, chạy lại lệnh `ps`. Giữ nguyên tên dự án `hqs-testing` để script tìm đúng container.

## 3. Chuẩn bị database và dữ liệu mẫu

Chạy từng lệnh. Nếu có lỗi, dừng ở lệnh đó và xem bảng xử lý phía dưới.

```sh
python testing/scripts/hqs.py post-init
python testing/scripts/hqs.py seed --check-only
python testing/scripts/hqs.py seed
```

1. [Post-init](database/post-init/README.md) bổ sung các cột sau khi Spring đã tạo bảng. Kiểm tra có 26 danh mục và 63 tỉnh, thành theo dữ liệu của dự án.
2. `seed --check-only` kiểm tra điều kiện trước khi tạo dữ liệu. Máy mới có thể báo `0/5 email đã có`. Đây là trạng thái bình thường.
3. [Seed](database/seed/README.md) tạo 5 tài khoản, 4 địa chỉ, 2 shop, 8 lô, 12 sản phẩm có ảnh và 4 voucher. Đơn hàng do người kiểm thử tự tạo theo kịch bản.

## 4. Chạy Postman

Mở [hướng dẫn Postman](postman/README.md). Import môi trường `testing/postman/environments/hqs-testing.seed.local.json`, collection `00` và đúng các file ở dòng mang tên bạn. Khi kiểm tra môi trường lần đầu, chạy thư mục **01 - Smoke Test** trước rồi chạy **00 - Auth** để lấy token của bộ mẫu.

**Mốc bắt đầu kiểm thử** là khi ba request đăng nhập Admin, Buyer và Seller đều trả HTTP 200 và lưu được token. Hãy kiểm tra đúng môi trường trước khi chạy request có thay đổi dữ liệu.

## 5. Khi nào cần bật thêm dịch vụ?

Chỉ chạy dòng phù hợp. Nếu cần đồng thời nhiều profile, đặt các cờ `--profile` cạnh nhau trước `up`.

```sh
# TV5 · Huy · FastAPI và Qdrant cho tìm kiếm vector
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local --profile ai up -d --build

# TV5 · Huy · MediaMTX cho livestream nội bộ
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local --profile livestream up -d --build

# Tùy chọn · Giao diện tại http://localhost:3001
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local --profile frontend up -d --build
```

[FastAPI health](http://localhost:8000/health) và [danh sách collection Qdrant](http://localhost:6333/collections) giúp kiểm tra dịch vụ. Nếu bật profile AI, nên dùng máy có 16 GB RAM và dự trù thêm 8–12 GB dung lượng trống. Bộ seed mặc định không nạp vector. Huy (TV5) tự chuẩn bị dữ liệu bằng API-AI-01 hoặc API-AI-02 trước khi đánh giá tìm kiếm.

## 6. Khi gặp vướng mắc

| Hiện tượng | Cách xử lý |
|---|---|
| Docker báo cổng đã bị chiếm | Kiểm tra dịch vụ đang dùng cổng đó. Đổi biến `*_HOST_PORT` tương ứng trong `.env.testing.local`, chạy lại lệnh `up` và kiểm tra các URL trong Postman. |
| Spring chưa sẵn sàng hoặc post-init báo thiếu bảng | Xem log bên dưới. Chờ Spring khởi động xong trước khi chạy lại `post-init`. |
| Thiếu file môi trường Postman hoặc seed dừng giữa chừng | Xem [hướng dẫn dữ liệu mẫu](database/seed/README.md). Giữ nguyên file riêng và dữ liệu để tìm nguyên nhân. |
| Giỏ hàng hoặc đơn hàng khác tài khoản mong đợi | Chọn môi trường **Hoa Qua Son - Seed LOCAL**, chạy lại riêng `00 - Auth` rồi kiểm tra vai trò và ID trên máy. |
| Không có phương thức vận chuyển | Kiểm tra địa chỉ mẫu, mã GHN và kết quả API-SHIP-04 trước khi thử COD. Không dùng mã địa giới nội bộ thay mã GHN. |

```sh
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local logs --tail 60 spring-service gateway
```

Để tạm dừng cụm mặc định và giữ dữ liệu, dùng lệnh sau. Nếu đã bật thêm profile, thêm cùng cờ `--profile` trước `stop`. Lần sau chạy lại lệnh `up` ở mục 2. Không cần tạo lại dữ liệu mỗi phiên.

```sh
docker compose -p hqs-testing -f docker-compose.testing.yml --env-file .env.testing.local stop
```

**Giữ riêng trên máy** các file môi trường, nội dung `testing/tmp/`, mật khẩu, OTP và token. Khi báo vấn đề, gửi tên lệnh hoặc mã API, bước đã thử và phần lỗi đã che thông tin riêng. Không dùng `reset`, `down -v` hoặc `init-env --force` để xử lý lỗi thông thường vì có thể mất dữ liệu hoặc khóa local.
