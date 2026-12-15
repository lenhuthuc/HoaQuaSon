-- Testing init fixes (D5.4): giữ nguyên file SQL gốc trong db/migration/postgres/
-- 1. Đồng bộ sequence của categories sau khi 02_data.sql chèn ID tường minh tới 81
SELECT setval(
    pg_get_serial_sequence('categories', 'id'),
    COALESCE((SELECT MAX(id) FROM categories), 1),
    true
);

-- 2. Bổ sung phương thức thanh toán MOMO (ID 3) khớp OrderServiceImpl
INSERT INTO payment_method (id, method_name)
VALUES (3, 'MOMO')
ON CONFLICT DO NOTHING;

SELECT setval(
    pg_get_serial_sequence('payment_method', 'id'),
    COALESCE((SELECT MAX(id) FROM payment_method), 1),
    true
);
