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

        # Server A purchase roles are the source of truth for access. A missing
        # database row must not block a verified role holder from getting access.
        source_guild=self.get_guild(self.settings.server_a_id)
        if not source_guild:
            await log(self,"errors",f"Could not check Server A roles for Server B joiner {member.id}: Server A is unavailable.")
            return
        source_member=source_guild.get_member(member.id)
        if source_member is None:
            try:
                source_member=await source_guild.fetch_member(member.id)
            except discord.NotFound:
                await log(self,"errors",f"Server B joiner {member.id} has no matching member in Server A; access not assigned.")
                return
            except discord.HTTPException as exc:
                await log(self,"errors",f"Could not fetch Server A member {member.id}: {type(exc).__name__}: {exc}")
                return

        source_roles={r.id for r in source_member.roles}
        if self.settings.renewal_role in source_roles:
            purchase_type="renewal"
        elif self.settings.first_role in source_roles:
            purchase_type="first"
        else:
            await log(self,"errors",f"Server B joiner {member.id} has neither Students nor Students renewal role in Server A; access not assigned.")
            return

        try:
            # Rebuild/synchronize the membership record from the authoritative
            # Server A role and grant Server B access.
            await activate(self,source_member,purchase_type)
        except Exception as exc:
            await log(self,"errors",f"Could not activate Server B joiner {member.id} from Server A role: {type(exc).__name__}: {exc}")
    async def close(self):
        await self.db.close(); await super().close()

def run():
    load_dotenv(); token=os.getenv("DISCORD_TOKEN")
    if not token or token=="replace_me": raise RuntimeError("Set DISCORD_TOKEN in .env")
    settings=load_settings(); db=Database(settings.db_path); MentorshipBot(settings,db).run(token)

if __name__=="__main__": run()
