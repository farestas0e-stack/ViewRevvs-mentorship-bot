# ViewRevvs Mentorship Bot

A Discord bot for mentorship applications and membership access across Server A and Server B.

## Features
- Private ticket application with first-time and renewal paths.
- Required Whop email and Whop username collection.
- Ticket displays the matching SuperProfile checkout link.
- Purchase is confirmed when the matching role is added in Server A.
- Membership duration is fixed at 30 days.
- One-use Server B invite, configured to expire after 24 hours.
- Active members receive the Server B access role.
- Expiry removes the access role and starts a three-day grace period.
- Renewal role assignment extends membership by 30 days and clears grace.
- At the end of grace, the member is kicked from Server B.
- Private staff logs: role-assigned, role-removed, renewals, errors.
- SQLite-backed memberships and expiry state survive restarts.

## Install
1. Python 3.12+.
2. Run pip install -r requirements.txt.
3. Copy .env.example to .env and set DISCORD_TOKEN.
4. Copy config/config.example.json to config/config.json and fill all IDs and checkout URLs.
5. Enable Server Members Intent in the Discord Developer Portal.
6. Invite the bot to both servers with View Channels, Send Messages, Read Message History, Embed Links, Manage Channels, Create Instant Invite, Manage Roles and Kick Members. Put its role above the access role in Server B.
7. Run python run.py.
8. In Server A run /mentorship_setup, then /ticket_panel.

## Commands
- /mentorship_setup — create private staff log channels.
- /ticket_panel — post the application panel.
- /member_info — inspect a membership.
- /member_extend — manually add 30 days.
- /member_resync — reapply access for an active member already in Server B.

## Configuration
The first_purchase role, renewal role, Server B access role and Server A staff role must be IDs, not names. Both checkout links must be valid URLs. The bot treats role assignment as purchase confirmation; it does not query Whop or SuperProfile APIs directly.

Protect config/config.json, .env and data/mentorship.sqlite3. They contain operational secrets or personal application data and must never be committed.
