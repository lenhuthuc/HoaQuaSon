"""11.6–11.7. Chỉ tạo và đọc voucher mẫu, không áp mã hoặc đặt hàng."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import NamedTuple

from seed_accounts import CODES, EMAILS, SHOPS, check, matches, one, query, save_state
from seed_products import SAMPLES


class Voucher(NamedTuple):
    seller: str
    code: str
    kind: str
    discount: int
    minimum: int
    cap: int | None

    def fields(self):
        return dict(code=self.code, description=f"KCPM TEST {self.code}",
                    discountType=self.kind, discountValue=self.discount,
                    minOrderAmount=self.minimum, maxDiscount=self.cap, usageLimit=100)


VOUCHERS = (
    Voucher("seller01", "KCPM10", "PERCENTAGE", 10, 100000, 50000),
    Voucher("seller01", "KCPM20K", "FIXED_AMOUNT", 20000, 150000, None),
    Voucher("seller02", "KCPM15", "PERCENTAGE", 15, 200000, 75000),
    Voucher("seller02", "KCPM30K", "FIXED_AMOUNT", 30000, 300000, None),
)
PATH = "/api/vouchers"
DURATION = timedelta(days=90)


def read_shops(api, sellers):
    return {key: api.call(PATH + "/my-vouchers", token) for key, token in sellers.items()}


def timestamp(value):
    if isinstance(value, int):  # java.util.Date dạng epoch milliseconds
        return datetime.fromtimestamp(value / 1000, timezone.utc)
    check(isinstance(value, str), "Voucher thiếu mốc thời gian")
    date = datetime.fromisoformat(value.replace("Z", "+00:00"))
    check(date.tzinfo is not None, "Thiếu múi giờ của voucher")
    return date.astimezone(timezone.utc)


def verify_voucher(v, row, info, now, expected_dates=None):
    matches(row, dict(v.fields(), sellerId=info["userId"], isActive=True), v.code)
    check(isinstance(row["id"], int) and row["id"] > 0, f"{v.code}: ID không hợp lệ")
    check(0 <= row["usedCount"] < row["usageLimit"], f"{v.code}: kiểm tra số lượt còn lại")
    start, end = timestamp(row["startDate"]), timestamp(row["endDate"])
    check(start <= now < end and end - start == DURATION, f"{v.code}: kiểm tra thời hạn")
    if expected_dates:
        check((start, end) == expected_dates and row["usedCount"] == 0,
              f"{v.code}: sai hạn hoặc lượt dùng khi tạo")
    record = dict(id=row["id"], startDate=start.isoformat(), endDate=end.isoformat())
    saved = info.get("vouchers", {}).get(v.code)
    check(saved is None or saved == record, f"{v.code}: ID hoặc thời hạn đã thay đổi")
    return record


def seed_vouchers(cmd, api, sellers, state):
    check(set(sellers) == set(SHOPS), "Cần đủ hai shop để tạo voucher")
    now = datetime.now(timezone.utc).replace(microsecond=0)
    start = now - timedelta(minutes=1)
    end = start + DURATION
    # Kiểm tra cả mã trùng của shop ngoài bộ mẫu trước khi ghi bất kỳ mã mới nào.
    codes = ",".join(f"'{v.code}'" for v in VOUCHERS)
    occupied = query(cmd, f"SELECT upper(code),id,seller_id FROM vouchers WHERE upper(code) IN ({codes})")
    db = {}
    for line in occupied.splitlines():
        code, vid, owner = line.split("|")
        check(code not in db and owner, f"{code}: trùng mã hoặc thiếu chủ sở hữu")
        db[code] = (int(vid), int(owner))

    shops = read_shops(api, sellers)
    pending = []
    for v in VOUCHERS:
        info = state[v.seller]
        found = [r for r in shops[v.seller] if r["code"].upper() == v.code]
        if v.code in db:
            check(len(found) == 1 and db[v.code] == (found[0]["id"], info["userId"]),
                  f"{v.code}: mã đã có ở shop khác hoặc API và DB không khớp")
            verify_voucher(v, found[0], info, now)
        else:
            check(not found and v.code not in info.get("vouchers", {}),
                  f"{v.code}: thiếu mã đã lưu, cần đối chiếu trước khi tạo lại")
            pending.append(v)

    for v in pending:
        fields = dict(v.fields(), startDate=start.isoformat(), endDate=end.isoformat())
        row = api.call(PATH, sellers[v.seller], "POST", fields)
        info = state[v.seller]
        record = verify_voucher(v, row, info, now, (start, end))
        info.setdefault("vouchers", {})[v.code] = record
        save_state(state)

    shops = read_shops(api, sellers)
    for v in VOUCHERS:
        info = state[v.seller]
        row = one(shops[v.seller], code=v.code)
        check(sum(r["code"] == v.code for rows in shops.values() for r in rows) == 1,
              f"{v.code}: mã xuất hiện nhiều lần")
        record = verify_voucher(v, row, info, now)
        info.setdefault("vouchers", {})[v.code] = record
        print(f"11.6 {v.seller} | {v.code} | ID {row['id']} | "
              f"{row['usedCount']}/{row['usageLimit']} | đến {record['endDate']}")
    save_state(state)
    print(f"11.6 | tạo {len(pending)}, dùng lại {len(VOUCHERS)-len(pending)} voucher")


def verify_handoff(cmd, state):
    """Kiểm tra số lượng và các cặp ID thuộc bộ mẫu, bỏ qua dữ liệu ngoài seed."""
    users = [state[k]["userId"] for k in EMAILS]
    addresses = [state[k]["addressId"] for k in CODES]
    apps = [state[k]["applicationId"] for k in SHOPS]
    batches = [state[s.seller]["batches"][s.batch] for s in SAMPLES]
    products = [state[s.seller]["products"][s.code] for s in SAMPLES]
    vouchers = [state[v.seller]["vouchers"][v.code]["id"] for v in VOUCHERS]
    groups = (users, addresses, apps, batches, products, vouchers)
    check([len(set(ids)) for ids in groups] == [5, 4, 2, 8, 12, 4], "Trùng ID trong bộ mẫu")

    def ids(values):
        return ",".join(str(int(x)) for x in values)

    owners = ",".join(f"({int(vid)},{int(state[v.seller]['userId'])},'{v.code}')"
                      for vid, v in zip(vouchers, VOUCHERS))
    counts = query(cmd, f"""WITH expected(id, seller_id, code) AS (VALUES {owners})
        SELECT (SELECT count(*) FROM users WHERE id IN ({ids(users)})),
               (SELECT count(DISTINCT address_id) FROM users WHERE id IN ({ids(users)})
                    AND address_id IN ({ids(addresses)})),
               (SELECT count(*) FROM seller_applications WHERE id IN ({ids(apps)})
                    AND user_id IN ({ids(users)}) AND status='APPROVED'),
               count(DISTINCT b.batch_id), count(DISTINCT p.id), count(i.id),
               (SELECT count(*) FROM vouchers v JOIN expected e USING (id, seller_id, code)
                    WHERE v.is_active AND v.used_count < v.usage_limit)
        FROM product p JOIN farming_batches b ON b.batch_id=p.batch_id AND b.seller_id=p.seller_id
        JOIN product_images i ON i.product_id=p.id AND i.is_primary
        WHERE p.id IN ({ids(products)})""")
    check(counts == "5|4|2|8|12|12|4", f"Đối chiếu dữ liệu mẫu thất bại ({counts})")
    print("11.7 | API + DB OK | 5 tài khoản, 4 địa chỉ, 2 shop, 8 lô, 12 sản phẩm, 12 ảnh, 4 voucher")
