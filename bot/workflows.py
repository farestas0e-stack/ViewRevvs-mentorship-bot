import time
import discord
from discord.ext import tasks

def now(): return int(time.time())
def ts(v): return f"<t:{int(v)}:F>" if v else "—"

async def log(bot,key,text):
    cid=await bot.db.setting("channel_"+key); ch=bot.get_channel(int(cid)) if cid else None
    if ch:
        try: await ch.send(text,allowed_mentions=discord.AllowedMentions.none())
        except discord.HTTPException: pass

async def activate(bot,member,purchase_type):
    s=bot.settings; old=await bot.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,)); n=now()
    start=max(n,int(old["expires_at"])) if purchase_type=="renewal" and old else n
    expiry=start+s.duration_days*86400
    await bot.db.execute("""INSERT INTO memberships VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET
      expires_at=excluded.expires_at,grace_until=NULL,status='active',last_type=excluded.last_type,updated_at=excluded.updated_at""",
      (member.id,start,expiry,None,"active",purchase_type,n))
    g=bot.get_guild(s.server_b_id); m=g.get_member(member.id) if g else None
    if m:
        role=g.get_role(s.access_role)
        if role: await m.add_roles(role,reason="Mentorship purchase confirmed")
    else:
        if not g: raise RuntimeError("Bot cannot access Server B.")
        ch=g.system_channel or next((x for x in g.text_channels if x.permissions_for(g.me).create_instant_invite),None)
        if not ch: raise RuntimeError("No Server B channel allows the bot to create invites.")
        inv=await ch.create_invite(max_age=s.invite_hours*3600,max_uses=1,unique=True,reason="Mentorship access")
        try: await member.send(f"Your mentorship purchase was confirmed. Join Server B within {s.invite_hours} hours using this one-use invite: {inv.url}")
        except discord.Forbidden: await log(bot,"errors",f"Could not DM invite to user {member.id}: {inv.url}")
    await log(bot,"renewals" if purchase_type=="renewal" else "role_assigned",
      f"**{'Renewal confirmed' if purchase_type=='renewal' else 'Purchase role assigned'}**\nMember: {member.mention} ({member.id})\nType: {purchase_type}\nNew expiry: {ts(expiry)}")
    return expiry

async def on_expiry(bot):
    n=now(); s=bot.settings
    due=await bot.db.all("SELECT * FROM memberships WHERE (status='active' AND expires_at<=?) OR (status='grace' AND grace_until<=?)",(n,n))
    for r in due:
        uid=int(r["user_id"]); g=bot.get_guild(s.server_b_id); m=g.get_member(uid) if g else None
        if r["status"]=="active":
            until=n+s.grace_days*86400
            await bot.db.execute("UPDATE memberships SET status='grace',grace_until=?,updated_at=? WHERE user_id=?",(until,n,uid))
            if m:
                role=g.get_role(s.access_role)
                if role and role in m.roles: await m.remove_roles(role,reason="Membership expired; grace period")
            await log(bot,"role_removed",f"**Membership expired — grace started**\nMember: <@{uid}>\nExpiry: {ts(r['expires_at'])}\nGrace ends: {ts(until)}")
            try:
                u=bot.get_user(uid) or await bot.fetch_user(uid)
                await u.send(f"Your one-month mentorship has expired. Your access role has been removed. Renew within {s.grace_days} days: {s.renewal_link}")
            except discord.HTTPException: await log(bot,"errors",f"Could not DM expiry notice to {uid}.")
        else:
            if m:
                try: await m.kick(reason="Mentorship grace period ended without renewal")
                except discord.HTTPException: await log(bot,"errors",f"Could not kick expired member {uid}.")
            await bot.db.execute("UPDATE memberships SET status='expired',updated_at=? WHERE user_id=?",(n,uid))
            await log(bot,"role_removed",f"**Grace ended — membership expired**\nMember: <@{uid}> ({uid})")

class ExpiryLoop:
    def __init__(self,bot): self.bot=bot
    def start(self):
        if not self.loop.is_running(): self.loop.start()
    @tasks.loop(minutes=1)
    async def loop(self):
        try: await on_expiry(self.bot)
        except Exception as e: await log(self.bot,"errors",f"Expiry scheduler error: {type(e).__name__}: {e}")
    @loop.before_loop
    async def before(self): await self.bot.wait_until_ready()
