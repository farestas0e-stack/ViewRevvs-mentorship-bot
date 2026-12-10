import time
import discord
from discord.ext import tasks

def now(): return int(time.time())
def ts(v): return f"<t:{int(v)}:F>" if v else "—"

async def log(bot,key,message):
    cid=await bot.db.setting("channel_"+key)
    channel=bot.get_channel(int(cid)) if cid else None
    if channel:
        try: await channel.send(message,allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException: pass

async def get_server_b_member(bot, guild, user_id):
    """Use the cache first, then the API; get_member() alone can miss uncached members."""
    if not guild:
        return None
    member = guild.get_member(int(user_id))
    if member:
        return member
    try:
        return await guild.fetch_member(int(user_id))
    except discord.NotFound:
        return None

async def activate(bot,member,purchase_type):
    s=bot.settings
    old=await bot.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,))
    n=now()
    start=max(n,int(old["expires_at"])) if purchase_type=="renewal" and old else n
    expiry=start+s.duration_days*86400
    await bot.db.execute("""INSERT INTO memberships VALUES(?,?,?,?,?,?,?)
      ON CONFLICT(user_id) DO UPDATE SET expires_at=excluded.expires_at,
      grace_until=NULL,status='active',last_type=excluded.last_type,updated_at=excluded.updated_at""",
      (member.id,start,expiry,None,"active",purchase_type,n))
    guild=bot.get_guild(s.server_b_id)
    target=await get_server_b_member(bot,guild,member.id)
    if target:
        role=guild.get_role(s.access_role)
        if role: await target.add_roles(role,reason="Mentorship purchase confirmed")
    else:
        if not guild: raise RuntimeError("Bot cannot access Server B.")
        channel=next((c for c in guild.text_channels if c.permissions_for(guild.me).create_instant_invite),None)
        if not channel: raise RuntimeError("Bot needs Create Invite permission in a Server B text channel.")
        invite=await channel.create_invite(max_age=s.invite_hours*3600,max_uses=1,unique=True,reason="Mentorship access")
        try:
            await member.send(f"Your mentorship purchase was confirmed. Join Server B within {s.invite_hours} hours using this one-use invite: {invite.url}")
        except discord.HTTPException:
            await log(bot,"errors",f"Could not DM invite to user {member.id}. One-use invite for staff recovery: {invite.url}")
    application=await bot.db.one("SELECT email,whop_username FROM applications WHERE user_id=? ORDER BY created_at DESC LIMIT 1",(member.id,))
    details=f"\nWhop email: ||{application['email']}||\nWhop username: ||{application['whop_username']}||" if application else ""
    await log(bot,"renewals" if purchase_type=="renewal" else "role_assigned",
      f"**{'Renewal confirmed' if purchase_type=='renewal' else 'Purchase role assigned'}**\nMember: {member.mention} ({member.id})\nType: {purchase_type}\nNew expiry: {ts(expiry)}{details}")
    if purchase_type=="renewal" and old:
        await log(bot,"renewals",f"Grace/pending removal cleared for {member.mention}. New expiry: {ts(expiry)}")
    return expiry

async def start_grace(bot, user_id, expiry_value=None):
    """Start the renewal grace period once, removing Server B access and DMing the link."""
    n=now()
    s=bot.settings
    record=await bot.db.one("SELECT * FROM memberships WHERE user_id=?",(int(user_id),))
    if not record or record["status"]!="active":
        return False
    until=n+s.grace_days*86400
    await bot.db.execute("UPDATE memberships SET status='grace',grace_until=?,updated_at=? WHERE user_id=? AND status='active'",(until,n,int(user_id)))
    guild=bot.get_guild(s.server_b_id)
    member=await get_server_b_member(bot,guild,user_id)
    if member:
        role=guild.get_role(s.access_role) if guild else None
        if role and role in member.roles:
            try:
                await member.remove_roles(role,reason="Source membership role expired; grace period started")
            except discord.HTTPException as exc:
                await log(bot,"errors",f"Could not remove Server B access role for {user_id}: {type(exc).__name__}: {exc}")
    else:
        await log(bot,"errors",f"Expired member {user_id} was not found in Server B; could not remove access role.")
    expiry_value = expiry_value or record["expires_at"]
    await log(bot,"role_removed",f"**Membership expired — grace period started**\\nMember: <@{user_id}> ({user_id})\\nExpiry: {ts(expiry_value)}\\nGrace ends: {ts(until)}")
    try:
        user=bot.get_user(int(user_id)) or await bot.fetch_user(int(user_id))
        await user.send(f"Your one-month mentorship membership has expired. Your Server B access role has been removed. You have {s.grace_days} days to renew: {s.renewal_link}")
    except discord.HTTPException as exc:
        await log(bot,"errors",f"Could not DM expiry and renewal notice to user {user_id}: {type(exc).__name__}: {exc}")
    return True

async def on_expiry(bot):
    n=now()
    s=bot.settings
    due=await bot.db.all("SELECT * FROM memberships WHERE (status='active' AND expires_at<=?) OR (status='grace' AND grace_until<=?)",(n,n))
    for record in due:
        uid=int(record["user_id"])
        guild=bot.get_guild(s.server_b_id)
        member=await get_server_b_member(bot,guild,uid)
        if record["status"]=="active":
            await start_grace(bot,uid,record["expires_at"])
        else:
            if member:
                try: await member.kick(reason="Mentorship grace period ended without renewal")
                except discord.HTTPException as exc: await log(bot,"errors",f"Could not kick expired member {uid} from Server B: {type(exc).__name__}: {exc}")
            await bot.db.execute("UPDATE memberships SET status='expired',updated_at=? WHERE user_id=? AND status='grace'",(n,uid))
            await log(bot,"role_removed",f"**Grace period ended — membership expired**\nMember: <@{uid}> ({uid})")

class ExpiryLoop:
    def __init__(self,bot): self.bot=bot
    def start(self):
        if not self.loop.is_running(): self.loop.start()
    @tasks.loop(minutes=1)
    async def loop(self):
        try: await on_expiry(self.bot)
        except Exception as exc:
            await log(self.bot,"errors",f"Expiry scheduler error: {type(exc).__name__}: {exc}")
    @loop.before_loop
    async def before(self): await self.bot.wait_until_ready()
