import os
import discord
from discord.ext import commands
from dotenv import load_dotenv
from bot.config import load_settings
from bot.database import Database
from bot.views import TicketPanel,TicketControls
from bot.workflows import ExpiryLoop,activate,log,now,start_grace

class MentorshipBot(commands.Bot):
    def __init__(self,settings,db):
        intents=discord.Intents.default(); intents.members=True
        super().__init__(command_prefix="!",intents=intents)
        self.settings=settings; self.db=db; self.expiry=ExpiryLoop(self)
    async def setup_hook(self):
        await self.db.open()
        await self.load_extension("bot.extensions")
        self.add_view(TicketPanel(self)); self.add_view(TicketControls(self))
        guild = discord.Object(id=self.settings.server_a_id)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)
        self.expiry.start()
    async def on_ready(self): print(f"Ready: {self.user} ({self.user.id})")
    async def on_member_update(self,before,after):
        if after.guild.id!=self.settings.server_a_id: return
        old={r.id for r in before.roles}; new={r.id for r in after.roles}
        first_added=self.settings.first_role in new-old
        renewal_added=self.settings.renewal_role in new-old
        first_removed=self.settings.first_role in old-new
        # A renewal role addition takes priority if both role changes arrive together.
        if renewal_added or first_added:
            try: await activate(self,after,"renewal" if renewal_added else "first")
            except Exception as e: await log(self,"errors",f"Purchase role processing failed for {after.id}: {type(e).__name__}: {e}")
        elif first_removed and self.settings.renewal_role not in new:
            # SuperProfile removes the original Students role when the paid term expires.
            try: await start_grace(self,after.id)
            except Exception as e: await log(self,"errors",f"Expiry role-removal processing failed for {after.id}: {type(e).__name__}: {e}")
    async def on_member_join(self,member):
        if member.guild.id!=self.settings.server_b_id: return
        r=await self.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,)); n=now()
        if not r:
            await log(self,"errors",f"Server B joiner {member.id} has no membership record; no access role was assigned.")
            return
        if r["status"]=="grace" and r["grace_until"] and int(r["grace_until"])>n:
            return
        if r["status"]!="active" or int(r["expires_at"])<=n:
            try: await member.kick(reason="Mentorship membership is not active")
            except discord.HTTPException: await log(self,"errors",f"Could not remove expired Server B member {member.id}.")
            return
        role=member.guild.get_role(self.settings.access_role)
        if role:
            try: await member.add_roles(role,reason="Active mentorship membership")
            except discord.HTTPException as e: await log(self,"errors",f"Could not assign access role to {member.id}: {e}")
    async def close(self):
        await self.db.close(); await super().close()

def run():
    load_dotenv(); token=os.getenv("DISCORD_TOKEN")
    if not token or token=="replace_me": raise RuntimeError("Set DISCORD_TOKEN in .env")
    settings=load_settings(); db=Database(settings.db_path); MentorshipBot(settings,db).run(token)

if __name__=="__main__": run()
