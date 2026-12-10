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

## Local setup
1. Install Python 3.12 or newer.
2. Install dependencies: `python -m pip install -r requirements.txt`.
3. Run `python configure.py` and enter your two server IDs, four role IDs and two SuperProfile checkout URLs. This creates the ignored local file `config/config.json`.
4. Copy `.env.example` to `.env` and set `DISCORD_TOKEN` locally. Never commit or share the token.
5. Enable **Server Members Intent** in the Discord Developer Portal.
6. Invite the bot to both servers with View Channels, Send Messages, Read Message History, Embed Links, Manage Channels, Create Instant Invite, Manage Roles and Kick Members. Put the bot's role above the mentorship access role in Server B.
7. Run `python run.py`.
8. In Server A, run `/mentorship_setup`, then `/ticket_panel`.

## Commands
- `/mentorship_setup` — create private staff log channels.
- `/ticket_panel` — post the application panel.
- `/mentorship_status` — let a member inspect their own membership.
- `/member_info` — inspect a member's membership (staff).
- `/member_extend` — manually add 30 days (staff).
- `/member_resync` — reapply access for an active member already in Server B (staff).

## SuperProfile role flow
- SuperProfile adds the Students/first-purchase role after a first successful purchase.
- When the original membership expires, SuperProfile removes the Students role.
- After a successful renewal payment, SuperProfile assigns the Students renewal role.
- The bot treats those role additions as payment confirmation. It does not independently verify payments with Whop or SuperProfile APIs.
- The renewal role must be newly added for Discord's role-update event to trigger.

## Configuration and privacy
- Membership duration is fixed at 30 days; the grace period is 3 days.
- The invite is single-use and expires after 24 hours.
- `config/config.json`, `.env` and `data/mentorship.sqlite3` are local-only and gitignored.
- Whop email and username are collected in private tickets. Restrict staff access to those channels.
