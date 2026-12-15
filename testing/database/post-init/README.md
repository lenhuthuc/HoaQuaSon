# Post-init SQL (Đợt C — D5.4)

Các script dưới đây chỉ chạy **sau Đợt B** (khi `spring-service` đã khởi động và Hibernate `ddl-auto=update` tạo xong bảng `conversation` và `story`):

1. `db/migration/postgres/06_add_conversation_soft_delete_columns.sql`
2. `db/migration/postgres/07_add_conversation_deleted_at_columns.sql`
3. `db/migration/postgres/08_story_ttl_metadata.sql`

Thực thi qua lệnh:
```bash
python testing/scripts/hqs.py post-init
```
