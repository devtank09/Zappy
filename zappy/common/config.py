from __future__ import annotations

import os
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def _load_dotenv() -> None:
    env_file = ROOT / ".env"
    if not env_file.is_file():
        return
    for raw_line in env_file.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]
        os.environ.setdefault(key, value)


_load_dotenv()

STATIC_DIR = ROOT / "static"
DATA_DIR = Path(os.environ.get("ZAPPY_DATA_DIR", ROOT / "data"))

SERVICE_PORTS = {
    "gateway": int(os.environ.get("PORT", "8000")),
    "catalog": int(os.environ.get("ZAPPY_CATALOG_PORT", "8101")),
    "cart": int(os.environ.get("ZAPPY_CART_PORT", "8102")),
    "identity": int(os.environ.get("ZAPPY_IDENTITY_PORT", "8103")),
    "orders": int(os.environ.get("ZAPPY_ORDERS_PORT", "8104")),
    "checkout": int(os.environ.get("ZAPPY_CHECKOUT_PORT", "8105")),
}

SERVICE_URLS = {
    name: os.environ.get(
        f"ZAPPY_{name.upper()}_URL",
        f"http://127.0.0.1:{port}",
    )
    for name, port in SERVICE_PORTS.items()
    if name != "gateway"
}

GATEWAY_PORT = int(os.environ.get("PORT", SERVICE_PORTS["gateway"]))
INTERNAL_SECRET = os.environ.get("ZAPPY_INTERNAL_SECRET", "")
TOKEN_SECRET = os.environ.get("ZAPPY_SECRET", "")
REQUEST_TIMEOUT_SECONDS = float(os.environ.get("ZAPPY_REQUEST_TIMEOUT", "2.0"))


def database_path(service: str) -> Path:
    override = os.environ.get(f"ZAPPY_{service.upper()}_DB_PATH")
    data_dir = Path(os.environ.get("ZAPPY_DATA_DIR", DATA_DIR))
    return Path(override) if override else data_dir / f"{service}.sqlite3"


def require_secrets() -> None:
    if len(TOKEN_SECRET) < 32:
        raise RuntimeError("Set ZAPPY_SECRET to a random secret of at least 32 characters.")
    if len(INTERNAL_SECRET) < 32:
        raise RuntimeError("Set ZAPPY_INTERNAL_SECRET to a separate random secret of at least 32 characters.")
