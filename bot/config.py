import json
from pathlib import Path
from urllib.parse import urlparse
from dataclasses import dataclass

@dataclass
class Settings:
    server_a_id: int
    server_b_id: int
    first_role: int
    renewal_role: int
    access_role: int
    staff_role: int
    first_link: str
    renewal_link: str
    duration_days: int
    grace_days: int
    invite_hours: int
    db_path: str

def _positive_int(value, name):
    try:
        number = int(value)
    except (TypeError, ValueError):
        raise RuntimeError(f"Invalid numeric config value: {name}") from None
    if number <= 0:
        raise RuntimeError(f"Config value must be greater than zero: {name}")
    return number

def _checkout_url(value, name):
    parsed = urlparse(str(value or "").strip())
    if parsed.scheme != "https" or not parsed.netloc or "example.com" in parsed.netloc:
        raise RuntimeError(f"Set a real HTTPS checkout URL for purchase_links.{name}")
    return str(value).strip()

def load_settings():
    path = Path("config/config.json")
    if not path.exists():
        raise RuntimeError("Configuration is missing. Run: python scripts/configure.py")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"config/config.json is not valid JSON: {exc}") from exc

    roles = data.get("roles", {})
    links = data.get("purchase_links", {})
    membership = data.get("membership", {})

    return Settings(
        _positive_int(data.get("server_a_id"), "server_a_id"),
        _positive_int(data.get("server_b_id"), "server_b_id"),
        _positive_int(roles.get("first_purchase"), "roles.first_purchase"),
        _positive_int(roles.get("renewal"), "roles.renewal"),
        _positive_int(roles.get("mentorship_access_server_b"), "roles.mentorship_access_server_b"),
        _positive_int(roles.get("staff_server_a"), "roles.staff_server_a"),
        _checkout_url(links.get("first_purchase"), "first_purchase"),
        _checkout_url(links.get("renewal"), "renewal"),
        30,
        _positive_int(membership.get("grace_period_days", 3), "membership.grace_period_days"),
        _positive_int(membership.get("invite_expiry_hours", 24), "membership.invite_expiry_hours"),
        str(data.get("database_path", "data/mentorship.sqlite3")),
    )
