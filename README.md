# ViewRevvs Mentorship Bot

A private Discord bot for managing mentorship applications, purchase-role detection, cross-server access, membership expiry, renewals, and staff notifications.

## Planned workflow

1. A student submits the application form in Server A with their Whop email, Whop username, and purchase type.
2. The bot creates a private ticket and displays the relevant SuperProfile purchase link.
3. SuperProfile assigns either the `Students` or `Students renewal` role in Server A.
4. The bot detects the role assignment, records the membership, and creates a one-use Server B invite that expires after 24 hours.
5. When the student joins Server B, the bot assigns the mentorship access role.
6. At membership expiry, the bot removes that access role and starts a three-day grace period.
7. A confirmed renewal restores access and updates the expiry. Otherwise, the bot removes the member from Server B after the grace period.

## Staff channels in Server A

- `#role-assigned`
- `#role-removed`
- `#renewals`
- `#errors`

## Tech stack

- Python 3.12+
- discord.py 2.x
- SQLite via aiosqlite
- Environment variables for secrets
- Persistent timestamps for membership scheduling

## Setup

1. Install Python 3.12 or newer.
2. Clone this repository.
3. Create a virtual environment and install dependencies:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -r requirements.txt
   ```
4. Copy `.env.example` to `.env` and add the Discord bot token.
5. Copy `config/config.example.json` to `config/config.json` and fill in the server, role, channel, and purchase-link IDs/values.
6. Start the bot:
   ```bash
   python run.py
   ```

Do not commit `.env`, `config/config.json`, database files, or logs.

## Current status

Initial project scaffold only. Discord workflows and database operations will be implemented in the next development steps after the required server IDs, role IDs, channel IDs, and purchase links are configured.
