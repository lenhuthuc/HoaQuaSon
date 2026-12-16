"""M1 11.1–11.4. Chỉ ghi qua Gateway local. PostgreSQL chỉ dùng để đối chiếu."""
from __future__ import annotations

import http.client
import json
import secrets
import subprocess
from pathlib import Path

POSTMAN = Path("testing/postman")
LOCAL = POSTMAN / "environments/hqs-testing.seed.local.json"
STATE = Path("testing/tmp/seed-accounts.json")
CODES = {
    "buyer01": ("01", "001", "00004"),
    "buyer02": ("79", "769", "26794"),
    "seller01": ("48", "492", "20233"),
    "seller02": ("92", "916", "31117"),
}
GHN_CODES = {
    "buyer01": (201, 1484, "1A0113"),
    "buyer02": (202, 3695, "90735"),
    "seller01": (203, 1526, "40111"),
    "seller02": (220, 1572, "550109"),
}
SHOPS = {"seller01": "KCPM Farm One", "seller02": "KCPM Farm Two"}
EMAILS = {key: key + "@example.test" for key in ["admin01", *CODES]}
DOCS = {"idCardFront": "front", "idCardBack": "back", "foodSafetyDocument": "food-safety"}
MINE = "/api/user/seller-applications"
ADMIN = "/api/admin/seller-applications"


def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def matches(record, expected, label):
    for key, value in expected.items():
        check(record.get(key) == value, f"{label}: sai trường {key}, cần kiểm tra thủ công")


def compose(cmd, *args, sql=None):
    result = subprocess.run(cmd + list(args), input=sql, capture_output=True,
                            encoding="utf-8", timeout=20)
    check(result.returncode == 0, f"Không kiểm tra được hqs-testing ({args[0]})")
    return result.stdout.strip()


def query(cmd, sql):
    return compose(cmd, "exec", "-T", "postgres", "psql", "-XqAt", "-v",
                   "ON_ERROR_STOP=1", "-U", "postgres", "-d", "hoaquason",
                   sql="BEGIN READ ONLY; SET LOCAL statement_timeout='5s';\n" + sql + ";\nCOMMIT;")


class LocalAPI:
    def __init__(self, cmd, service, port):
        binding = compose(cmd, "port", service, str(port))
        self.port = int(binding.rsplit(":", 1)[1])

    def call(self, path, token=None, method="GET", data=None, *, files=False, binary=False):
        headers = {}
        if token:
            headers["Authorization"] = "Bearer " + token
        if files:
            headers["Content-Type"] = "multipart/form-data; boundary=HQS_TEST_BOUNDARY"
        elif data is not None:
            data = json.dumps(data).encode()
            headers["Content-Type"] = "application/json"
        conn = http.client.HTTPConnection("127.0.0.1", self.port, timeout=15)
        try:
            conn.request(method, path, data, headers)
            response = conn.getresponse()
            body = response.read()
            if path == MINE + "/me" and response.status == 404:
                check("chưa có hồ sơ" in body.decode(), "404 không rõ nguyên nhân khi đọc hồ sơ")
                return None
            check(response.status == 200, f"{method} {path} HTTP {response.status}")
            return body if binary else json.loads(body)
        except (OSError, http.client.HTTPException) as exc:
            raise RuntimeError(f"{method} {path}: mất kết nối, đối chiếu trước khi thử lại") from exc
        finally:
            conn.close()


def one(items, **criteria):
    found = [row for row in items if all(row.get(k) == v for k, v in criteria.items())]
    check(len(found) == 1, f"Cần đúng một kết quả cho {list(criteria)}")
    return found[0]


def geography(api, cmd):
    provinces = api.call("/api/shipping/provinces")["data"]
    check(len(provinces) >= 63, "Chưa đủ dữ liệu tỉnh/thành")
    addresses = {}
    for key, (pc, dc, wc) in CODES.items():
        row = query(cmd, f"""SELECT p.name, d.name, w.name FROM provinces p
            JOIN districts d ON d.province_code=p.code
            JOIN wards w ON w.district_code=d.code
            WHERE p.code='{pc}' AND d.code='{dc}' AND w.code='{wc}'""")
        parts = row.split("|")
        check(len(parts) == 3, f"{key}: thiếu địa giới local {pc}/{dc}/{wc}")
        p_name, d_name, w_name = parts
        gp, gd, gw = GHN_CODES[key]
        addresses[key] = dict(province=p_name, district=d_name, ward=w_name,
                              ghnProvinceId=gp, ghnDistrictId=gd, ghnWardCode=gw,
                              streetDetail=f"TEST KCPM {key}")
    # Code lấy dòng đầu tiên theo tên nếu chưa có ánh xạ GHN. Không dùng tên mơ hồ.
    for table, index, field in [("provinces", 0, "ghn_province_id"),
                                ("districts", 1, "ghn_district_id"), ("wards", 2, "ghn_ward_code")]:
        codes = ",".join(f"'{triple[index]}'" for triple in CODES.values())
        count = query(cmd, f"""WITH chosen AS MATERIALIZED
            (SELECT name FROM {table} WHERE code IN ({codes}))
            SELECT count(*) FROM chosen c WHERE
            (SELECT count(*) FROM {table} t WHERE t.name ILIKE '%' || c.name || '%') = 1
            AND NOT EXISTS (SELECT 1 FROM {table} WHERE {field} IS NOT NULL)""")
        check(count == "4", f"{table}: địa giới mơ hồ hoặc đã có ánh xạ GHN, kiểm tra trước")
    return addresses


def preflight(cmd):
    env = dict(line.split("=", 1) for line in compose(
        cmd, "exec", "-T", "spring-service", "printenv").splitlines() if "=" in line)
    matches(env, {"SPRING_MAIL_HOST": "mailpit", "SPRING_MAIL_PORT": "1025",
                  "SPRING_DATASOURCE_URL": "jdbc:postgresql://postgres:5432/hoaquason",
                  "CLOUDFLARE_R2_ENDPOINT": "http://local.r2.cloudflarestorage.com",
                  "ADMIN_EMAILS": EMAILS["admin01"]}, "Spring local")
    ghn_mode = "GHN Staging" if env.get("GHN_TOKEN") else "local"
    api = LocalAPI(cmd, "gateway", 3000)
    for service, client in [("gateway", api), ("spring-service", LocalAPI(cmd, "spring-service", 8080))]:
        matches(client.call("/health")["data"], {"service": service, "status": "ok"}, service)
    LocalAPI(cmd, "mailpit", 8025).call("/api/v1/messages?limit=1")
    check("seaweedfs" in compose(cmd, "ps", "--status", "running", "--services").splitlines(),
          "SeaweedFS chưa chạy")
    check(len(api.call("/api/categories/all")) == 26, "Chưa đủ 26 danh mục mẫu")
    addresses = geography(api, cmd)
    existing = {}
    for line in query(cmd, """SELECT split_part(email,'@',1), id FROM users
            WHERE email IN ('admin01@example.test','buyer01@example.test','buyer02@example.test',
                            'seller01@example.test','seller02@example.test')""").splitlines():
        key, uid = line.split("|")
        existing[key] = int(uid)
    check(not existing or LOCAL.exists(), "Email đã tồn tại, thiếu file đăng nhập local")
    print(f"11.1 OK | hqs-testing ({ghn_mode}), 26 danh mục, 4 tuyến chuẩn, {len(existing)}/5 email đã có")
    return api, addresses, existing


def credentials(api):
    if not LOCAL.exists():
        template = POSTMAN / "environments/hqs-testing.example.postman_environment.json"
        env = json.loads(template.read_text(encoding="utf-8"))
        env.update(name="Hoa Qua Son - Seed LOCAL", id="hqs-testing-seed-local")
        one(env["values"], key="baseUrl")["value"] = f"http://localhost:{api.port}"
        for key in EMAILS:
            one(env["values"], key=key + "Password")["value"] = secrets.token_hex(10) + "Aa1!"
        with LOCAL.open("x", encoding="utf-8") as out:
            json.dump(env, out, ensure_ascii=False, indent=2)
    values = {v["key"]: v["value"] for v in json.loads(LOCAL.read_text(encoding="utf-8"))["values"]}
    check(values["baseUrl"] == f"http://localhost:{api.port}", "Sai baseUrl trong environment local")
    for key, email in EMAILS.items():
        check(values[key + "Email"] == email and values[key + "Password"], f"Sai cấu hình {key}")
    return {key: dict(email=email, password=values[key + "Password"]) for key, email in EMAILS.items()}


def login(api, account):
    token = api.call("/api/user/auth/login", method="POST", data=account)["token"]["access"]
    profile = api.call("/api/user/profile", token)
    matches(profile, {"email": account["email"]}, "Đăng nhập")
    return token, profile


def verify_address(api, cmd, token, uid, key, address):
    profile = api.call("/api/user/profile", token)
    matches(profile["address"] or {}, address, key)
    actual = query(cmd, f"""SELECT p.code,d.code,w.code FROM users u
        JOIN addresses a ON a.id=u.address_id JOIN provinces p ON p.code=a.province_code
        JOIN districts d ON d.code=a.district_code AND d.province_code=p.code
        JOIN wards w ON w.code=a.ward_code AND w.district_code=d.code
        WHERE u.id={int(uid)} AND a.id={int(profile['address']['id'])}""")
    check(actual == "|".join(CODES[key]), f"{key}: sai liên kết địa giới, xem RISK-01")
    return profile["address"]["id"]


def document(key, kind):
    """Một trang PDF trống có nhãn TEST, không chứa dữ liệu định danh thật."""
    content = f"BT /F1 18 Tf 40 100 Td (TEST ONLY - {key} - {kind}) Tj ET\n"
    objects = [
        "<< /Type /Catalog /Pages 2 0 R >>",
        "<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        "<< /Type /Page /Parent 2 0 R /MediaBox [0 0 450 200] "
        "/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>",
        "<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        f"<< /Length {len(content)} >>\nstream\n{content}endstream",
    ]
    pdf = "%PDF-1.4\n"
    offsets = ""
    for i, obj in enumerate(objects, 1):
        offsets += f"{len(pdf):010} 00000 n \n"
        pdf += f"{i} 0 obj\n{obj}\nendobj\n"
    trailer = f"xref\n0 6\n0000000000 65535 f \n{offsets}trailer\n<< /Size 6 /Root 1 0 R >>\n"
    return (pdf + trailer + f"startxref\n{len(pdf)}\n%%EOF\n").encode("ascii")


def save_state(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    temp = STATE.with_suffix(".tmp")
    temp.write_text(json.dumps(state, indent=2), encoding="utf-8")
    temp.replace(STATE)


def upload(api, key, token, state):
    info = state[key]
    if info.get("documents"):
        return info["documents"]
    check(not info.get("uploadPending"), f"{key}: kiểm tra upload gián đoạn trước khi gửi lại")
    body = bytearray()
    for field, kind in DOCS.items():
        body.extend((f'--HQS_TEST_BOUNDARY\r\nContent-Disposition: form-data; name="{field}"; '
                     f'filename="TEST-{key}-{kind}.pdf"\r\nContent-Type: application/pdf\r\n\r\n').encode())
        body.extend(document(key, kind) + b"\r\n")
    body.extend(b"--HQS_TEST_BOUNDARY--\r\n")
    info["uploadPending"] = True
    save_state(state)
    result = api.call(MINE + "/documents", token, "POST", bytes(body), files=True)
    urls = {field + "Url": result[field + "Url"] for field in DOCS}
    check(all(urls.values()), f"{key}: thiếu tài liệu")
    info.update(documents=urls, uploadPending=False)
    save_state(state)
    return urls


def application(key, address, contact):
    pickup = {"pickup" + k[0].upper() + k[1:]: v for k, v in address.items()}
    return dict(**pickup, shopName=SHOPS[key], contactEmail=EMAILS[key],
                contactPhone=contact["phone"], shippingProvider="GHN", sellerType="INDIVIDUAL",
                taxCode="TEST-TAX-" + key[-2:], foodSafetyDocumentType="FOOD_SAFETY_COMMITMENT",
                identityFullName=contact["fullName"], identityNumber="TEST-ID-" + key[-2:],
                identityIssueDate="2025-01-01", identityIssuePlace="KCPM TEST", agreedToTerms=True)


def review(api, admin, key, token, app):
    app_id = app["id"]
    path = f"{ADMIN}/{app_id}"
    listed = one(api.call(ADMIN, admin), id=app_id, userId=app["userId"], shopName=SHOPS[key])
    check(listed["status"] == app["status"], f"{key}: trạng thái không đồng nhất")
    status = app["status"]
    history = [status]
    if status == "SUBMITTED":
        result = api.call(path + "/start-review", admin, "PUT")
        matches(result, {"id": app_id, "status": "UNDER_REVIEW"}, key)
        status = result["status"]
        history.append(status)
    for kind in DOCS.values():
        body = api.call(path + "/documents/" + kind, admin, binary=True)
        check(body == document(key, kind), f"{key}: sai nội dung {kind}")
    if status == "UNDER_REVIEW":
        result = api.call(path + "/review", admin, "PUT", {"action": "APPROVE", "note": "KCPM TEST"})
        matches(result, {"id": app_id, "status": "APPROVED"}, key)
        history.append(result["status"])
    final = api.call(MINE + "/me", token)
    matches(final, {"id": app_id, "userId": app["userId"], "status": "APPROVED"}, key)
    print(f"11.4 {key} | hồ sơ {app_id} | {' -> '.join(history)} | 3/3 tệp đúng")


def seed_accounts(cmd, check_only):
    api, addresses, existing = preflight(cmd)
    if check_only:
        return
    accounts = credentials(api)
    state = json.loads(STATE.read_text(encoding="utf-8")) if STATE.exists() else {}
    sessions = {}
    for key, account in accounts.items():
        if key not in existing:
            api.call("/api/user/auth/register", method="POST", data=account)
            state[key] = {}
        token, profile = login(api, account)
        uid = profile["id"]
        info = state.setdefault(key, {})
        check(existing.get(key, uid) == info.get("userId", uid) == uid, f"{key}: sai ID tài khoản")
        roles = set(profile["roles"])
        expected = {"USER", "ADMIN"} if key == "admin01" else {"USER"}
        check(roles == expected or (key in SHOPS and roles == {"USER", "SELLER"}), f"{key}: sai quyền")
        sessions[key] = token, profile
        info["userId"] = uid
        save_state(state)
        print(f"11.2 {key} | ID {uid} | {'dùng lại' if key in existing else 'tạo mới'} | {sorted(roles)}")

    apps = {}
    for index, (key, address) in enumerate(addresses.items(), 1):
        token, profile = sessions[key]
        info = state[key]
        uid = profile["id"]
        contact = {"fullName": f"KCPM TEST {key}", "phone": f"00000000{index:02d}"}
        app = api.call(MINE + "/me", token) if key in SHOPS else None
        if not profile["fullName"] and not profile["phone"] and not profile["address"] and not app:
            payload = contact if key in SHOPS else {**contact, **address}
            api.call(f"/api/user/updation/{uid}", token, "PUT", payload)
            profile = api.call("/api/user/profile", token)
        matches(profile, contact, key)
        if key in SHOPS:
            payload = application(key, address, contact)
            if app is None:
                check(not profile["address"] and not info.get("applicationId")
                      and "SELLER" not in profile["roles"], f"{key}: dữ liệu cũ không khớp")
                payload.update(upload(api, key, token, state))
                api.call(MINE, token, "POST", payload)
                app = api.call(MINE + "/me", token)
                matches(app, {**payload, "userId": uid, "id": info.get("applicationId", app["id"]),
                              **info.get("documents", {})}, key)
            else:
                matches(app, {"shopName": SHOPS[key], "contactEmail": EMAILS[key],
                              "userId": uid, "id": info.get("applicationId", app["id"]),
                              **info.get("documents", {})}, key)
            check(app["status"] in ("SUBMITTED", "UNDER_REVIEW", "APPROVED"), f"{key}: dừng duyệt")
            check(("SELLER" in profile["roles"]) == (app["status"] == "APPROVED"),
                  f"{key}: quyền và trạng thái không khớp")
            apps[key] = app
            info["applicationId"] = app["id"]
        address_id = verify_address(api, cmd, token, uid, key, address)
        check(info.get("addressId", address_id) == address_id, f"{key}: đổi ID địa chỉ")
        info["addressId"] = address_id
        save_state(state)
        print(f"11.3 {key} | địa chỉ {address_id} | {'/'.join(CODES[key])} | API + DB OK")

    check(len({state[k]["addressId"] for k in CODES}) == 4, "Trùng ID địa chỉ")
    sellers = {}
    for key, app in apps.items():
        review(api, sessions["admin01"][0], key, sessions[key][0], app)
        token, profile = login(api, accounts[key])
        check(set(profile["roles"]) == {"USER", "SELLER"}, f"{key}: thiếu quyền Seller")
        items = api.call("/api/seller/products", token)
        check(isinstance(items, list), f"{key}: sai kiểu danh sách sản phẩm")
        sellers[key] = token
        state[key]["status"] = "APPROVED"
        save_state(state)
        print(f"11.4 {key} | USER + SELLER | GET /api/seller/products 200 ({len(items)})")
    print(f"Xong 11.1–11.4 | tạo {5-len(existing)}, dùng lại {len(existing)} tài khoản.")
    return api, sellers, state
