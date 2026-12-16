#!/usr/bin/env python3
"""Script điều phối môi trường testing cho Hoa Quả Sơn (D5.3–D5.5).
Chỉ dùng thư viện chuẩn Python 3, không cần cài thêm package ngoài.
"""

from __future__ import annotations

import argparse
import os
import secrets
import string
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parents[2]
ENV_EXAMPLE = ROOT_DIR / ".env.testing.example"
ENV_LOCAL = ROOT_DIR / ".env.testing.local"
COMPOSE_FILE = ROOT_DIR / "docker-compose.testing.yml"
PROJECT_NAME = "hqs-testing"

POST_INIT_SQLS = [
    ROOT_DIR / "db/migration/postgres/06_add_conversation_soft_delete_columns.sql",
    ROOT_DIR / "db/migration/postgres/07_add_conversation_deleted_at_columns.sql",
    ROOT_DIR / "db/migration/postgres/08_story_ttl_metadata.sql",
]


def _random_alnum(length: int, upper_only: bool = False) -> str:
    alphabet = (string.ascii_uppercase + string.digits) if upper_only else (
        string.ascii_letters + string.digits
    )
    return "".join(secrets.choice(alphabet) for _ in range(length))


def _generate_local_secrets() -> dict[str, str]:
    return {
        "JWT_SECRET": secrets.token_urlsafe(36),  # >= 48 ký tự
        "S3_ACCESS_KEY": f"hqs_{_random_alnum(12).lower()}",
        "S3_SECRET_KEY": secrets.token_hex(20),
        "FACEBOOK_TOKEN_ENCRYPTION_KEY": _random_alnum(32),
        "VNPAY_TMN_CODE": _random_alnum(8, upper_only=True),
        "VNPAY_HASH_SECRET": secrets.token_hex(16).upper(),
        "MOMO_PARTNER_CODE": f"MOMO{_random_alnum(6, upper_only=True)}",
        "MOMO_ACCESS_KEY": _random_alnum(16),
        "MOMO_SECRET_KEY": secrets.token_hex(16),
    }


def _load_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    if not path.exists():
        return values
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, val = line.split("=", 1)
        values[key.strip()] = val.strip()
    return values


def _compose_base_cmd() -> list[str]:
    return [
        "docker",
        "compose",
        "-p",
        PROJECT_NAME,
        "-f",
        str(COMPOSE_FILE),
        "--env-file",
        str(ENV_LOCAL),
    ]


def cmd_init_env(args: argparse.Namespace) -> int:
    if not ENV_EXAMPLE.exists():
        print(f"Không tìm thấy tệp mẫu: {ENV_EXAMPLE}", file=sys.stderr)
        return 1
    if ENV_LOCAL.exists() and not args.force:
        print(
            f"Đã có {ENV_LOCAL.name}. Giữ nguyên file hiện có (dùng --force nếu muốn tạo lại)."
        )
        return 0

    generated = _generate_local_secrets()
    out_lines: list[str] = []
    filled_keys: list[str] = []

    for raw_line in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        stripped = raw_line.strip()
        if stripped and not stripped.startswith("#") and "=" in stripped:
            key, val = stripped.split("=", 1)
            key = key.strip()
            if not val.strip() and key in generated:
                out_lines.append(f"{key}={generated[key]}")
                filled_keys.append(key)
                continue
        out_lines.append(raw_line)

    ENV_LOCAL.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
    print(f"Đã tạo {ENV_LOCAL.name} từ {ENV_EXAMPLE.name}.")
    print(f"Đã tự sinh {len(filled_keys)} khóa local: {', '.join(filled_keys)}")
    print("GHN, AI và Facebook dùng cấu hình từ file mẫu. Các khóa thanh toán tự sinh chỉ dùng để thử local.")
    return 0


def _ensure_env_local() -> bool:
    if not ENV_LOCAL.exists():
        print(
            f"Chưa có {ENV_LOCAL.name}. Hãy chạy: python testing/scripts/hqs.py init-env",
            file=sys.stderr,
        )
        return False
    return True


def _run_psql(sql_text: str) -> subprocess.CompletedProcess[str]:
    cmd = _compose_base_cmd() + [
        "exec",
        "-T",
        "postgres",
        "psql",
        "-v",
        "ON_ERROR_STOP=1",
        "-U",
        "postgres",
        "-d",
        "hoaquason",
    ]
    return subprocess.run(cmd, input=sql_text, text=True, capture_output=True)


def cmd_post_init(_args: argparse.Namespace) -> int:
    if not _ensure_env_local():
        return 1

    check_sql = (
        "SELECT COUNT(*) FROM information_schema.tables "
        "WHERE table_schema = 'public' AND table_name IN ('conversation', 'story');"
    )
    res = subprocess.run(
        _compose_base_cmd()
        + [
            "exec",
            "-T",
            "postgres",
            "psql",
            "-tAc",
            check_sql,
            "-U",
            "postgres",
            "-d",
            "hoaquason",
        ],
        text=True,
        capture_output=True,
    )
    if res.returncode != 0:
        print("Không kết nối được PostgreSQL trong cụm hqs-testing:", res.stderr.strip(), file=sys.stderr)
        return 1
    if res.stdout.strip() != "2":
        print(
            "Chưa thấy đủ cả hai bảng 'conversation' và 'story'. "
            "Hãy đợi spring-service (Đợt B - Hibernate) khởi động healthy rồi chạy lại post-init.",
            file=sys.stderr,
        )
        return 1

    for sql_path in POST_INIT_SQLS:
        if not sql_path.exists():
            print(f"Thiếu file SQL: {sql_path}", file=sys.stderr)
            return 1
        print(f"Đang áp dụng {sql_path.name}...")
        apply_res = _run_psql(sql_path.read_text(encoding="utf-8"))
        if apply_res.returncode != 0:
            print(f"Lỗi khi chạy {sql_path.name}:\n{apply_res.stderr.strip()}", file=sys.stderr)
            return 1

    verify_sql = """
    SELECT 'categories' AS item, COUNT(*)::text AS val FROM categories
    UNION ALL SELECT 'provinces', COUNT(*)::text FROM provinces
    UNION ALL SELECT 'payment_methods', string_agg(id || ':' || method_name, ', ' ORDER BY id) FROM payment_method
    UNION ALL SELECT 'categories_seq_last', last_value::text FROM categories_id_seq
    UNION ALL SELECT 'conversation_soft_delete_cols', COUNT(*)::text
        FROM information_schema.columns
        WHERE table_name='conversation' AND column_name IN ('deleted_by_buyer','deleted_by_seller','deleted_at_buyer','deleted_at_seller')
    UNION ALL SELECT 'story_ttl_cols', COUNT(*)::text
        FROM information_schema.columns
        WHERE table_name='story' AND column_name IN ('media_url','expires_at','metadata_missing');
    """
    ver_res = _run_psql(verify_sql)
    if ver_res.returncode != 0:
        print(ver_res.stderr.strip(), file=sys.stderr)
        return 1
    print("Hoàn tất Đợt C (post-init). Kiểm tra nhanh schema:")
    print(ver_res.stdout.strip())
    return 0


def cmd_seed(args: argparse.Namespace) -> int:
    if not _ensure_env_local():
        return 1
    if args.with_ai:
        print("Chưa hỗ trợ --with-ai ở Bước 11.", file=sys.stderr)
        return 2
    from seed_accounts import seed_accounts
    from seed_products import seed_products
    from seed_vouchers import seed_vouchers, verify_handoff

    try:
        cmd = _compose_base_cmd()
        result = seed_accounts(cmd, args.check_only)
        if result is not None:
            api, sellers, state = result
            seed_products(cmd, api, sellers, state)
            seed_vouchers(cmd, api, sellers, state)
            verify_handoff(cmd, state)
    except (OSError, subprocess.SubprocessError, ValueError, KeyError, RuntimeError) as exc:
        print(f"Dừng seed ({type(exc).__name__}): {exc}", file=sys.stderr)
        return 1
    return 0


def cmd_reset(args: argparse.Namespace) -> int:
    if not _ensure_env_local():
        return 1
    env = _load_env_file(ENV_LOCAL)

    if args.cache_only:
        mailpit_port = env.get("MAILPIT_HOST_PORT", "8025")
        mailpit_url = f"http://localhost:{mailpit_port}/api/v1/messages"
        req = urllib.request.Request(mailpit_url, method="DELETE")
        try:
            with urllib.request.urlopen(req, timeout=5) as resp:
                print(f"Đã xóa hộp thư Mailpit (HTTP {resp.status}).")
        except urllib.error.URLError as exc:
            print(f"Bỏ qua Mailpit ({exc.reason}).")

        redis_pw = env.get("REDIS_PASSWORD", "redis123")
        red_res = subprocess.run(
            _compose_base_cmd() + ["exec", "-T", "redis", "redis-cli", "-a", redis_pw, "FLUSHDB"],
            text=True,
            capture_output=True,
        )
        if red_res.returncode == 0:
            print(f"Đã chạy Redis FLUSHDB: {red_res.stdout.strip()}")
        else:
            print(f"Lỗi Redis FLUSHDB: {red_res.stderr.strip()}", file=sys.stderr)
            return 1
        return 0

    if not args.yes:
        print(
            "Hard Reset sẽ xóa toàn bộ container và volume dữ liệu của project 'hqs-testing'. "
            "Chạy lại kèm cờ --yes để xác nhận.",
            file=sys.stderr,
        )
        return 2

    cmd = _compose_base_cmd() + [
        "--profile",
        "ai",
        "--profile",
        "livestream",
        "--profile",
        "frontend",
        "down",
        "-v",
    ]
    res = subprocess.run(cmd)
    return res.returncode


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="hqs.py",
        description="Công cụ điều phối môi trường testing Hoa Quả Sơn (hqs-testing).",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init-env", help="Tạo .env.testing.local và sinh khóa local")
    p_init.add_argument("--force", action="store_true", help="Ghi đè .env.testing.local nếu đã có")
    p_init.set_defaults(func=cmd_init_env)

    p_post = sub.add_parser("post-init", help="Chạy SQL Đợt C (06 -> 07 -> 08) sau Hibernate")
    p_post.set_defaults(func=cmd_post_init)

    p_seed = sub.add_parser("seed", help="Tạo và đối chiếu tài khoản, địa chỉ, Seller, lô, sản phẩm và voucher local (Bước 11)")
    p_seed.add_argument("--check-only", action="store_true", help="Chỉ kiểm tra điều kiện 11.1")
    p_seed.add_argument("--with-ai", action="store_true", help="Dự kiến hỗ trợ sau")
    p_seed.set_defaults(func=cmd_seed)

    p_reset = sub.add_parser("reset", help="Hard Reset (down -v) hoặc dọn Mailpit/Redis")
    p_reset.add_argument("--cache-only", action="store_true", help="Chỉ dọn Mailpit và Redis FLUSHDB")
    p_reset.add_argument("--yes", action="store_true", help="Xác nhận thực hiện Hard Reset (-v)")
    p_reset.set_defaults(func=cmd_reset)

    return parser


def main() -> int:
    os.chdir(ROOT_DIR)
    parser = build_parser()
    args = parser.parse_args()
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
