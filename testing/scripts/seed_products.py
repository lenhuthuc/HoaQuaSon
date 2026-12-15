"""11.5 — Tạo và đối chiếu dữ liệu nền trên Gateway hqs-testing."""
import json
import re
import struct
import zlib
from typing import NamedTuple

from seed_accounts import SHOPS, check, matches, one, query, save_state

BATCHES = "/api/seller/batches"
OWN = "/api/seller/products"
PUBLIC = "/api/products"


class Sample(NamedTuple):
    code: str
    lot: str
    crop: str
    category: str
    origin: str
    days: int
    price: int
    grams: int
    kg: int
    quantity: int

    @property
    def seller(self):
        return "seller" + self.lot[:2]

    @property
    def name(self):
        size = f"{self.grams}g" if self.grams < 1000 else f"{self.grams // 1000}kg"
        return f"{self.crop} {size}"

    @property
    def batch(self):
        return f"KCPM-S{self.lot}"


SAMPLES = [
    Sample("P01", "01-XOAI", "Xoài cát", "trai-cay-nhiet-doi", "Đồng Tháp", 7, 50000, 500, 10, 20),
    Sample("P02", "01-XOAI", "Xoài cát", "trai-cay-nhiet-doi", "Đồng Tháp", 7, 95000, 1000, 15, 15),
    Sample("P03", "01-CHUOI", "Chuối sứ", "trai-cay-nhiet-doi", "Bến Tre", 5, 25000, 1000, 10, 10),
    Sample("P04", "01-CAM", "Cam sành", "cam-quyt", "Vĩnh Long", 10, 30000, 500, 5, 10),
    Sample("P05", "01-CAM", "Cam sành", "cam-quyt", "Vĩnh Long", 10, 55000, 1000, 1, 1),
    Sample("P06", "01-GAO", "Gạo ST25", "gao", "Sóc Trăng", 180, 150000, 5000, 50, 10),
    Sample("P07", "02-XOAI", "Xoài keo", "trai-cay-nhiet-doi", "An Giang", 7, 40000, 500, 10, 20),
    Sample("P08", "02-XOAI", "Xoài keo", "trai-cay-nhiet-doi", "An Giang", 7, 75000, 1000, 10, 10),
    Sample("P09", "02-BUOI", "Bưởi da xanh", "cam-quyt", "Bến Tre", 14, 100000, 1000, 20, 20),
    Sample("P10", "02-BUOI", "Bưởi da xanh", "cam-quyt", "Bến Tre", 14, 180000, 2000, 4, 2),
    Sample("P11", "02-DAU", "Đậu xanh", "dau-cac-loai", "Đồng Tháp", 180, 20000, 300, 1, 3),
    Sample("P12", "02-CAI", "Cải xanh", "rau-la", "Cần Thơ", 3, 15000, 250, 25, 100),
]


def png(code):
    """PNG thử hai màu, nhãn KCPM-Pxx vẽ bằng các hàng bit 5x7."""
    glyphs = {
        "K": [17, 18, 20, 24, 20, 18, 17], "C": [15, 16, 16, 16, 16, 16, 15],
        "P": [30, 17, 17, 30, 16, 16, 16], "M": [17, 27, 21, 21, 17, 17, 17],
        "-": [0, 0, 0, 31, 0, 0, 0], "0": [14, 17, 19, 21, 25, 17, 14],
        "1": [4, 12, 4, 4, 4, 4, 14], "2": [14, 17, 1, 2, 4, 8, 31],
        "3": [30, 1, 1, 14, 1, 1, 30], "4": [2, 6, 10, 18, 31, 2, 2],
        "5": [31, 16, 16, 30, 1, 1, 30], "6": [14, 16, 16, 30, 17, 17, 14],
        "7": [31, 1, 2, 4, 8, 8, 8], "8": [14, 17, 17, 14, 17, 17, 14],
        "9": [14, 17, 17, 15, 1, 1, 14],
    }

    def chunk(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag + data))

    n = int(code[1:])
    palette = bytes([30 + n * 8, 50 + (n * 37) % 72, 82 + (n * 23) % 85, 255, 255, 255])
    rows = bytearray(257 * 32)
    for y in range(7):
        bits = "0".join(f"{glyphs[c][y]:05b}" for c in "KCPM-" + code)
        rows += (bytes(11) + b"".join(bytes([int(bit)]) * 5 for bit in bits) + bytes(11)) * 5
    rows += bytes(257 * 32)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", 256, 99, 8, 3, 0, 0, 0))
            + chunk(b"PLTE", palette) + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def multipart(code, fields, image):
    return (b'--HQS_TEST_BOUNDARY\r\nContent-Disposition: form-data; name="products"\r\n'
            b'Content-Type: application/json\r\n\r\n' + json.dumps(fields).encode() +
            b'\r\n--HQS_TEST_BOUNDARY\r\nContent-Disposition: form-data; name="file"; '
            + f'filename="KCPM-{code}.png"\r\n'.encode() +
            b'Content-Type: image/png\r\n\r\n' + image + b'\r\n--HQS_TEST_BOUNDARY\r\n'
            b'Content-Disposition: form-data; name="publishToFacebook"\r\n\r\nfalse\r\n'
            b'--HQS_TEST_BOUNDARY--\r\n')


def ensure_batches(api, sellers, state):
    created = 0
    for key, token in sellers.items():
        lots = {s.batch: s.crop for s in SAMPLES if s.seller == key}
        saved = state[key].setdefault("batches", {})
        current = api.call(BATCHES, token)["data"]
        for name, crop in lots.items():
            fields = dict(batchName=name, cropType=crop, startDate="2026-12-01")
            if any(row["batchName"] == name for row in current):
                batch = one(current, batchName=name)
            else:
                check(name not in saved, f"{name}: lô cũ bị đổi tên hoặc đã mất")
                batch = api.call(BATCHES, token, "POST", fields)["data"]
                created += 1
            matches(batch, fields, name)
            check(batch["batchId"] and saved.get(name, batch["batchId"]) == batch["batchId"],
                  f"{name}: ID lô không khớp")
            saved[name] = batch["batchId"]
            save_state(state)
        current = api.call(BATCHES, token)["data"]
        for name in lots:
            one(current, batchName=name, batchId=saved[name])
    ids = {state[s.seller]["batches"][s.batch] for s in SAMPLES}
    check(len(ids) == 8, "Cần đúng 8 mã lô khác nhau")
    print(f"11.5b | 8 lô của 2 Seller | tạo {created}, dùng lại {8-created}")


def verify_product(api, sample, uid, pid, fields, image):
    path = f"{PUBLIC}/{pid}"
    detail = api.call(path)
    public = {k: v for k, v in fields.items() if k != "shelfLifeDays"}
    matches(detail, dict(public, id=pid, sellerId=uid, shopName=SHOPS[sample.seller],
                         imageUrl=path + "/img"), sample.code)
    urls = detail["imageUrls"]
    check(len(urls) == 1 and re.fullmatch(path + r"/images/\d+", urls[0]),
          f"{sample.code}: cần một ảnh hợp lệ")
    for link in [detail["imageUrl"], urls[0]]:
        check(api.call(link, binary=True) == image, f"{sample.code}: sai ảnh {link}")


def seed_products(cmd, api, sellers, state):
    check(set(sellers) == set(SHOPS), "Cần đủ hai Seller")
    categories = api.call("/api/categories/all")
    ids = {s.category: one(categories, slug=s.category)["id"] for s in SAMPLES}
    current = {key: api.call(OWN, token) for key, token in sellers.items()}
    print("11.5a | 2 Seller và 5 danh mục OK")
    ensure_batches(api, sellers, state)
    images = {s.code: png(s.code) for s in SAMPLES}
    check(len(set(images.values())) == 12, "Cần 12 ảnh riêng")
    created = 0
    for s in SAMPLES:
        info = state[s.seller]
        saved = info.setdefault("products", {})
        check(s.quantity == s.kg * 1000 // s.grams, f"{s.code}: sai tồn kho mẫu")
        fields = dict(productName=s.name, price=s.price, unitWeightGrams=s.grams,
                      totalStockWeightKg=s.kg, quantity=s.quantity, shelfLifeDays=s.days,
                      categoryId=ids[s.category], batchId=info["batches"][s.batch], origin=s.origin,
                      description=f"KCPM-{s.code} | {s.name} | Dữ liệu thử local")
        shop = current[s.seller]
        if any(row["productName"] == s.name for row in shop):
            row = one(shop, productName=s.name)
            matches(row, {"description": fields["description"]}, s.code)
            pid = row["id"]
        else:
            check(s.code not in saved, f"{s.code}: thiếu sản phẩm đã tạo, kiểm tra trước")
            result = api.call("/api/user/products", sellers[s.seller], "POST",
                              multipart(s.code, fields, images[s.code]), files=True)
            matches(result, {"publishStatus": "SKIPPED"}, s.code)
            pid = result["productId"]
            created += 1
        check(isinstance(pid, int) and saved.get(s.code, pid) == pid, f"{s.code}: sai ID sản phẩm")
        verify_product(api, s, info["userId"], pid, fields, images[s.code])
        saved[s.code] = pid
        save_state(state)
        print(f"{s.code} | {s.seller} | ID {pid} | {s.name} | SL {s.quantity} | ảnh OK")

    # Đối chiếu theo ID để không đếm lẫn dữ liệu do thành viên tự tạo.
    owned = {key: api.call(OWN, token) for key, token in sellers.items()}
    pids = {state[s.seller]["products"][s.code] for s in SAMPLES}
    check(len(pids) == 12, "Trùng ID sản phẩm")
    public = []
    page = 0
    while not pids.issubset({row["id"] for row in public}):
        rows = api.call(f"{PUBLIC}?noPage={page}&sizePage=30")
        check(rows and page < 100, "Danh sách công khai thiếu sản phẩm mẫu")
        public.extend(rows)
        page += 1
    for s in SAMPLES:
        info = state[s.seller]
        pid = info["products"][s.code]
        one(public, id=pid, sellerId=info["userId"], productName=s.name, quantity=s.quantity)
        one(owned[s.seller], id=pid, shelfLifeDays=s.days, isVisible=True, batchId=info["batches"][s.batch])
        check(sum(row["id"] == pid for shop in owned.values() for row in shop) == 1,
              f"{s.code}: sai chủ sản phẩm")
    linked = query(cmd, f"""SELECT count(DISTINCT b.batch_id),count(DISTINCT p.id),count(i.id)
        FROM product p JOIN farming_batches b ON p.batch_id=b.batch_id AND p.seller_id=b.seller_id
        JOIN product_images i ON i.product_id=p.id AND i.is_primary
        WHERE p.id IN ({','.join(str(int(pid)) for pid in pids)})""")
    check(linked == "8|12|12", "Sai liên kết lô, shop, sản phẩm hoặc ảnh")
    print(f"11.5 | tạo {created}, dùng lại {12-created} sản phẩm | 8 lô, 12 ảnh | API + DB OK")
