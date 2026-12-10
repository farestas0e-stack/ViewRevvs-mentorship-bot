import discord
from discord import app_commands
from discord.ext import commands
from bot.views import TicketPanel
from bot.workflows import activate,ts,now,log

class Commands(commands.Cog):
    def __init__(self,bot): self.bot=bot
    @app_commands.command(name="ticket_panel",description="Post the mentorship application panel.")
    @app_commands.guild_only()
    @app_commands.default_permissions(manage_guild=True)
    async def panel(self,i):
        if i.guild_id!=self.bot.settings.server_a_id: return await i.response.send_message("Use this in Server A.",ephemeral=True)
        await i.channel.send(embed=discord.Embed(title="Mentorship access",description="Apply privately. Membership lasts one month.",color=discord.Color.blurple()),view=TicketPanel(self.bot))
        await i.response.send_message("Panel posted.",ephemeral=True)
    @app_commands.command(name="mentorship_setup",description="Create the private staff log channels.")
    @app_commands.guild_only()
    @app_commands.default_permissions(administrator=True)
    async def setup(self,i):
        if i.guild_id!=self.bot.settings.server_a_id: return await i.response.send_message("Use this in Server A.",ephemeral=True)
        staff=i.guild.get_role(self.bot.settings.staff_role)
        if not staff: return await i.response.send_message("Configured staff role was not found.",ephemeral=True)
        await i.response.defer(ephemeral=True); g=i.guild
        perms={g.default_role:discord.PermissionOverwrite(view_channel=False),staff:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True),g.me:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True,manage_channels=True)}
        made=[]
        for key in ("role_assigned","role_removed","renewals","errors"):
            old=await self.bot.db.setting("channel_"+key); ch=g.get_channel(int(old)) if old else None
            if not ch: ch=await g.create_text_channel(key.replace("_","-"),overwrites=perms); await self.bot.db.set_setting("channel_"+key,ch.id)
            made.append(ch.mention)
        await i.followup.send("Staff channels ready: "+", ".join(made),ephemeral=True)
    async def staff(self,i):
        role=i.guild.get_role(self.bot.settings.staff_role)
        return i.user.guild_permissions.administrator or bool(role and role in i.user.roles)
    @app_commands.command(name="mentorship_status",description="Check your own mentorship membership status.")
    @app_commands.guild_only()
    async def status(self,i):
        r=await self.bot.db.one("SELECT * FROM memberships WHERE user_id=?",(i.user.id,))
        if not r: return await i.response.send_message("No mentorship membership is registered for you yet.",ephemeral=True)
        await i.response.send_message(f"Status: **{r['status']}**\\nMembership expiry: {ts(r['expires_at'])}\\nGrace ends: {ts(r['grace_until'])}",ephemeral=True)
    @app_commands.command(name="member_info",description="View a member's membership status.")
    @app_commands.guild_only()
    async def info(self,i,member:discord.Member):
        if not await self.staff(i): return await i.response.send_message("Staff only.",ephemeral=True)
        r=await self.bot.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,))
        if not r: return await i.response.send_message("No membership record.",ephemeral=True)
        await i.response.send_message(f"Member: {member.mention}\nStatus: **{r['status']}**\nExpiry: {ts(r['expires_at'])}\nGrace ends: {ts(r['grace_until'])}",ephemeral=True)
    @app_commands.command(name="member_extend",description="Manually extend a membership by 30 days.")
    @app_commands.guild_only()
    async def extend(self,i,member:discord.Member):
        if not await self.staff(i): return await i.response.send_message("Staff only.",ephemeral=True)
        n=now(); r=await self.bot.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,)); start=max(n,int(r["expires_at"])) if r else n; expiry=start+30*86400
        await self.bot.db.execute("INSERT INTO memberships VALUES(?,?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET expires_at=excluded.expires_at,grace_until=NULL,status='active',last_type='manual',updated_at=excluded.updated_at",(member.id,int(r["started_at"]) if r else n,expiry,None,"active","manual",n))
        g=self.bot.get_guild(self.bot.settings.server_b_id); m=g.get_member(member.id) if g else None
        if m:
            role=g.get_role(self.bot.settings.access_role)
            if role: await m.add_roles(role,reason="Manual 30-day extension")
        await i.response.send_message(f"Extended. New expiry: {ts(expiry)}",ephemeral=True)
        await log(self.bot,"renewals",f"Manual extension: {member.mention}; new expiry {ts(expiry)}")
    @app_commands.command(name="member_resync",description="Reapply access for an active member in Server B.")
    @app_commands.guild_only()
    async def resync(self,i,member:discord.Member):
        if not await self.staff(i): return await i.response.send_message("Staff only.",ephemeral=True)
        r=await self.bot.db.one("SELECT * FROM memberships WHERE user_id=?",(member.id,)); g=self.bot.get_guild(self.bot.settings.server_b_id); m=g.get_member(member.id) if g else None
        if not r or r["status"]!="active" or int(r["expires_at"])<=now() or not m: return await i.response.send_message("Member is not active in both the database and Server B.",ephemeral=True)
        role=g.get_role(self.bot.settings.access_role)
        if not role: return await i.response.send_message("Access role missing in Server B.",ephemeral=True)
        await m.add_roles(role,reason="Staff resync"); await i.response.send_message("Access role resynced.",ephemeral=True)

async def setup(bot): await bot.add_cog(Commands(bot))
