import asyncio
import discord
from bot.workflows import now, log

class ApplicationModal(discord.ui.Modal):
    def __init__(self,bot,kind):
        super().__init__(title="Mentorship application"); self.bot=bot; self.kind=kind
        self.email=discord.ui.TextInput(label="Whop email used to purchase",max_length=254,placeholder="you@example.com")
        self.username=discord.ui.TextInput(label="Whop username",max_length=100)
        self.add_item(self.email); self.add_item(self.username)
    async def on_submit(self,i):
        await i.response.defer(ephemeral=True,thinking=True)
        g=i.guild; staff=g.get_role(self.bot.settings.staff_role)
        perms={g.default_role:discord.PermissionOverwrite(view_channel=False),
          i.user:discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True),
          g.me:discord.PermissionOverwrite(view_channel=True,send_messages=True,manage_channels=True,read_message_history=True)}
        if staff: perms[staff]=discord.PermissionOverwrite(view_channel=True,send_messages=True,read_message_history=True,manage_messages=True)
        ch=await g.create_text_channel(f"mentorship-{i.user.name[:18]}".lower().replace(" ","-"),overwrites=perms)
        await self.bot.db.execute("INSERT INTO applications(user_id,guild_id,channel_id,email,whop_username,purchase_type,created_at) VALUES(?,?,?,?,?,?,?)",
          (i.user.id,g.id,ch.id,str(self.email.value).strip(),str(self.username.value).strip(),self.kind,now()))
        link=self.bot.settings.first_link if self.kind=="first" else self.bot.settings.renewal_link
        e=discord.Embed(title="Application received",description=f"Applicant: {i.user.mention}\\nType: **{'First-time purchase' if self.kind=='first' else 'Renewal'}**\\n\\nUse the purchase link below. Access is granted after the matching SuperProfile role is assigned in Server A.",color=discord.Color.blurple())
        e.add_field(name="Purchase link",value=link,inline=False)
        e.add_field(name="Whop email",value=str(self.email.value).strip(),inline=True)
        e.add_field(name="Whop username",value=str(self.username.value).strip(),inline=True)
        await ch.send(embed=e,view=TicketControls(self.bot))
        await i.followup.send(f"Private ticket created: {ch.mention}",ephemeral=True)

class TicketPanel(discord.ui.View):
    def __init__(self,bot):
        super().__init__(timeout=None); self.bot=bot
    @discord.ui.button(label="First-time purchase",style=discord.ButtonStyle.primary,custom_id="vr:apply:first")
    async def first(self,i,b):
        message="Mentorship tickets and purchases are temporarily paused. Mentorship can't be bought right now. Please try again later."
        try:
            await i.user.send(message)
            await i.response.send_message("I've sent you a DM with the current purchase status.",ephemeral=True)
        except discord.Forbidden:
            await i.response.send_message("Mentorship purchases are temporarily paused. I couldn't DM you, so please check your Discord message settings.",ephemeral=True)
        except discord.HTTPException as exc:
            await i.response.send_message("Mentorship purchases are temporarily paused. Please try again later.",ephemeral=True)
            await log(self.bot,"errors",f"Could not send purchase-paused DM to {i.user.id}: {type(exc).__name__}: {exc}")

class TicketControls(discord.ui.View):
    def __init__(self,bot): super().__init__(timeout=None); self.bot=bot
    @discord.ui.button(label="Close ticket",style=discord.ButtonStyle.danger,custom_id="vr:ticket:close")
    async def close(self,i,b):
        app=await self.bot.db.one("SELECT user_id FROM applications WHERE channel_id=?",(i.channel_id,))
        staff=i.guild.get_role(self.bot.settings.staff_role)
        if not (i.user.guild_permissions.manage_channels or (staff and staff in i.user.roles) or (app and int(app["user_id"])==i.user.id)):
            return await i.response.send_message("You cannot close this ticket.",ephemeral=True)
        await self.bot.db.execute("UPDATE applications SET status='closed' WHERE channel_id=?",(i.channel_id,))
        await i.response.send_message("Ticket closed. Deleting this channel.")
        await asyncio.sleep(5)
        await i.channel.delete(reason=f"Ticket closed by {i.user}")
