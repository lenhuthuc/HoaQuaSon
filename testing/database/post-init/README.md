# Hoàn tất cấu trúc database trước khi tạo dữ liệu

[Quay lại hướng dẫn cài đặt](../../README.md) · [Bước tiếp theo – tạo dữ liệu mẫu](../seed/README.md)

Chờ `spring-service` báo `healthy`. Spring dùng Hibernate tạo bảng `conversation` và `story` khi khởi động. Chạy lệnh sau ở thư mục gốc `HoaQuaSon` để bổ sung các cột cần thiết.

```sh
python testing/scripts/hqs.py post-init
```

| Kết quả kiểm tra trên database mới | Giá trị mong đợi |
|---|---|
| `categories` | 26 |
| `categories_seq_last` | 81 |
| `provinces` | 63 |
| `payment_methods` | 1 COD, 2 VNPAY, 3 MOMO |
| `conversation_soft_delete_cols` | 4 |
| `story_ttl_cols` | 3 |

Nếu lệnh báo thiếu bảng, xem trạng thái và log Spring theo [hướng dẫn xử lý lỗi](../../README.md). Nếu số liệu lệch trên database mới, ghi lại đầu ra và kiểm tra với nhóm trưởng trước khi tạo dữ liệu. Việc có tên phương thức thanh toán trong database chỉ xác nhận dữ liệu nền.

<details>
<summary>Các tệp SQL mà script chạy theo thứ tự</summary>

1. [06 – Cột xóa mềm hội thoại](../../../db/migration/postgres/06_add_conversation_soft_delete_columns.sql)
2. [07 – Thời điểm xóa hội thoại](../../../db/migration/postgres/07_add_conversation_deleted_at_columns.sql)
3. [08 – Thời hạn và dữ liệu tin ngắn](../../../db/migration/postgres/08_story_ttl_metadata.sql)

</details>
