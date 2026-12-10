"""Interactive local setup for the ViewRevvs Mentorship Bot.

Writes config/config.json locally. This file is gitignored and must not be committed.
"""
import json
from pathlib import Path
from urllib.parse import urlparse

def ask_id(label):
    while True:
        value = input(f"{label} ID: ").strip()
        if value.isdigit() and int(value) > 0:
            return value
        print("Enter the numeric Discord ID, not the server/role name.")

def ask_url(label):
    while True:
        value = input(f"{label} HTTPS checkout URL: ").strip()
        parsed = urlparse(value)
        if parsed.scheme == "https" and parsed.netloc and "example.com" not in parsed.netloc:
            return value
        print("Enter the full, real HTTPS checkout URL.")

def main():
    path = Path("config/config.json")
    if path.exists():
        answer = input("config/config.json already exists. Replace it? Type YES: ").strip()
        if answer != "YES":
            print("Kept existing configuration.")
            return
    print("\nViewRevvs Mentorship Bot configuration")
    print("Use Discord Developer Mode to copy server and role IDs.\n")
    data = {
        "server_a_id": ask_id("Server A (main server)"),
        "server_b_id": ask_id("Server B (mentorship server)"),
        "roles": {
            "first_purchase": ask_id("Students / first-purchase role in Server A"),
            "renewal": ask_id("Students renewal role in Server A"),
            "mentorship_access_server_b": ask_id("Mentorship access role in Server B"),
            "staff_server_a": ask_id("Staff role in Server A"),
        },
        "purchase_links": {
            "first_purchase": ask_url("First-time purchase"),
            "renewal": ask_url("Renewal"),
        },
        "membership": {
            "default_duration_days": 30,
            "grace_period_days": 3,
            "invite_expiry_hours": 24,
            "invite_max_uses": 1,
        },
        "database_path": "data/mentorship.sqlite3",
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("\nSaved config/config.json. It is excluded from Git by .gitignore.")
    print("Next: create .env from .env.example and set DISCORD_TOKEN locally.")

if __name__ == "__main__":
    main()
