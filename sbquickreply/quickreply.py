import json
import discord
from discord import app_commands
from redbot.core import Config, commands
from redbot.core.utils.chat_formatting import pagify


def parse_payload(raw):
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) - {"content", "embeds"}:
        raise ValueError("Use a JSON object containing content and/or embeds.")
    content = data.get("content", "")
    embeds = data.get("embeds", [])
    if not isinstance(content, str) or len(content) > 2000:
        raise ValueError("Content must be a string of up to 2000 characters.")
    if not isinstance(embeds, list) or len(embeds) > 10:
        raise ValueError("Maximum 10 embeds.")
    result = []
    for entry in embeds:
        if not isinstance(entry, dict):
            raise ValueError("Invalid embed.")
        embed = discord.Embed.from_dict(entry)
        if len(embed.title or "") > 256 or len(embed.description or "") > 4096 or len(embed.fields) > 25:
            raise ValueError("Embed exceeds Discord limits.")
        if len(embed.author.name or "") > 256 or len(embed.footer.text or "") > 2048:
            raise ValueError("Author or footer exceeds Discord limits.")
        if any(not f.name or not f.value or len(f.name) > 256 or len(f.value) > 1024 for f in embed.fields):
            raise ValueError("Invalid embed field.")
        result.append(embed)
    if sum(map(len, result)) > 6000 or not (content.strip() or result):
        raise ValueError("Empty message or combined embed limit exceeded.")
    return content, result


class ReplyView(discord.ui.View):
    def __init__(self, cog, interaction, message, templates):
        super().__init__(timeout=120)
        self.cog, self.owner, self.message = cog, interaction.user.id, message
        self.templates = sorted(templates)
        self.page = 0
        self.selected = None
        self.refresh()

    def refresh(self):
        self.choose.options = [discord.SelectOption(label=n, value=n) for n in self.templates[self.page*25:(self.page+1)*25]]
        self.previous.disabled = self.page == 0
        self.next_page.disabled = (self.page+1)*25 >= len(self.templates)
        self.send_reply.disabled = self.send_channel.disabled = self.selected is None

    async def interaction_check(self, interaction):
        if interaction.user.id != self.owner or not await self.cog.allowed(interaction):
            await interaction.response.send_message("You are not authorised.", ephemeral=True)
            return False
        return True

    @discord.ui.select(placeholder="Choose a saved response", options=[discord.SelectOption(label="Loading", value="loading")])
    async def choose(self, interaction, select):
        self.selected = select.values[0]
        self.refresh()
        await interaction.response.edit_message(content=f"Selected: **{discord.utils.escape_markdown(self.selected)}**. Choose how to send.", view=self)

    @discord.ui.button(label="Previous")
    async def previous(self, interaction, button):
        self.page -= 1
        self.refresh()
        await interaction.response.edit_message(view=self)

    @discord.ui.button(label="Next")
    async def next_page(self, interaction, button):
        self.page += 1
        self.refresh()
        await interaction.response.edit_message(view=self)

    async def deliver(self, interaction, reply):
        await interaction.response.defer(ephemeral=True)
        if not await self.cog.allowed(interaction):
            return await interaction.followup.send("Permission denied.", ephemeral=True)
        templates = await self.cog.available_templates(interaction.guild)
        if self.selected not in templates:
            return await interaction.followup.send("Template no longer exists.", ephemeral=True)
        try:
            content, embeds = parse_payload(templates[self.selected])
            channel = self.message.channel
            user_perms = channel.permissions_for(interaction.user)
            bot_perms = channel.permissions_for(interaction.guild.me)
            thread = isinstance(channel, discord.Thread)
            if not all(p.view_channel and (p.send_messages_in_threads if thread else p.send_messages) for p in (user_perms, bot_perms)):
                raise ValueError("Missing channel permissions.")
            if embeds and not bot_perms.embed_links:
                raise ValueError("Bot needs Embed Links.")
            if reply and not bot_perms.read_message_history:
                raise ValueError("Bot needs Read Message History.")
            payload = dict(content=content or None, embeds=embeds, allowed_mentions=discord.AllowedMentions.none())
            if reply:
                payload["reference"] = self.message.to_reference(fail_if_not_exists=True)
            await channel.send(**payload)
        except (ValueError, TypeError, discord.HTTPException):
            return await interaction.followup.send("Could not send response. Check template and permissions.", ephemeral=True)
        self.stop()
        await interaction.edit_original_response(content="Response sent.", view=None)

    @discord.ui.button(label="Reply", style=discord.ButtonStyle.success, row=2)
    async def send_reply(self, interaction, button):
        await self.deliver(interaction, True)

    @discord.ui.button(label="Send to channel", row=2)
    async def send_channel(self, interaction, button):
        await self.deliver(interaction, False)

    @discord.ui.button(label="Cancel", row=2)
    async def cancel(self, interaction, button):
        self.stop()
        await interaction.response.edit_message(content="Cancelled.", view=None)


def dashboard_page(*args, **kwargs):
    def decorate(func):
        func.__dashboard_decorator_params__ = (args, kwargs)
        return func
    return decorate


class QuickReply(commands.Cog, name="sb-quickreply"):
    def __init__(self, bot):
        self.bot = bot
        self.config = Config.get_conf(self, identifier=824196031719, force_registration=True)
        self.config.register_guild(templates={}, roles=[])
        self.config.register_global(global_templates={})
        self.menu = app_commands.ContextMenu(name="Quick Reply", callback=self.quick_reply)

    @commands.Cog.listener()
    async def on_dashboard_cog_add(self, dashboard_cog):
        dashboard_cog.rpc.third_parties_handler.add_third_party(self)

    @dashboard_page(name="templates", description="Manage Quick Reply templates.", methods=("GET", "POST"))
    async def dashboard_templates(self, user_id: int, guild_id: int, **kwargs):
        import wtforms
        guild = self.bot.get_guild(int(guild_id))
        member = guild.get_member(int(user_id)) if guild else None
        if not member or not member.guild_permissions.manage_guild:
            return {"status": 1, "error_code": 403, "message": "Manage Server required."}
        config = self.config.guild(guild)
        templates = await config.templates()

        class TemplateForm(kwargs["Form"]):
            existing = wtforms.SelectField("Existing template", choices=[("", "New template")] + [(n,n) for n in sorted(templates)])
            name = wtforms.StringField("Template name", validators=[wtforms.validators.Length(max=100)])
            payload = wtforms.TextAreaField("Discord message JSON", validators=[wtforms.validators.Length(max=100000)])
            operation = wtforms.SelectField("Action", choices=[("save","Save template"),("delete","Delete selected template")])
            submit = wtforms.SubmitField("Apply")

        form = TemplateForm()
        notices = []
        if form.validate_on_submit():
            try:
                if form.operation.data == "delete":
                    if not form.existing.data:
                        raise ValueError("Select a template to delete.")
                    async with config.templates() as stored:
                        stored.pop(form.existing.data, None)
                else:
                    name = (form.name.data or "").strip()
                    if not name or len(name)>100:
                        raise ValueError("Enter a template name of 1–100 characters.")
                    parse_payload(form.payload.data)
                    async with config.templates() as stored:
                        stored[name] = form.payload.data
                return {"status": 0, "notifications": [{"message":"Templates updated.","category":"success"}], "redirect_url":kwargs["request_url"]}
            except (ValueError, TypeError, AttributeError, KeyError):
                notices.append({"message":"Invalid template name, selection or message JSON.","category":"danger"})
        from html import escape
        encoded = escape(json.dumps(templates, ensure_ascii=True), quote=True).replace("{","&#123;").replace("}","&#125;")
        source = """<div id="sb-quickreply-data" data-templates="PLACEHOLDER"></div>
<h3>Quick Reply templates</h3>
<p>Select an existing response to edit, or enter a new name and Discord message JSON. Saving an existing name replaces that template.</p>
{{ form|safe }}
<script>
(function(){
var root=document.getElementById("sb-quickreply-data");
var templates=JSON.parse(root.dataset.templates);
var select=document.getElementById("existing"), name=document.getElementById("name"), payload=document.getElementById("payload");
if(!select||!name||!payload)return;
payload.rows=16;
select.addEventListener("change",function(){
name.value=select.value;
payload.value=Object.prototype.hasOwnProperty.call(templates,select.value)?templates[select.value]:'{"content":""}';
});
})();
</script>""".replace("PLACEHOLDER", encoded)
        return {"status":0,"notifications":notices,"web_content":{"source":source,"form":form}}

    async def cog_load(self):
        self.bot.tree.add_command(self.menu)

    def cog_unload(self):
        self.bot.tree.remove_command(self.menu.name, type=self.menu.type)

    async def available_templates(self, guild):
        templates = await self.config.global_templates()
        templates.update(await self.config.guild(guild).templates())
        return templates

    async def allowed(self, interaction):
        if not interaction.guild or not isinstance(interaction.user, discord.Member):
            return False
        roles = await self.config.guild(interaction.guild).roles()
        return interaction.user.guild_permissions.manage_guild or any(r.id in roles for r in interaction.user.roles)

    async def quick_reply(self, interaction: discord.Interaction, message: discord.Message):
        if not await self.allowed(interaction):
            return await interaction.response.send_message("You are not authorised.", ephemeral=True)
        templates = await self.available_templates(interaction.guild)
        if not templates:
            return await interaction.response.send_message("No saved responses configured.", ephemeral=True)
        await interaction.response.send_message("Choose a saved response.", view=ReplyView(self, interaction, message, templates), ephemeral=True)

    @commands.group(name="sb-quickreply")
    @commands.guild_only()
    @commands.admin_or_permissions(manage_guild=True)
    async def settings(self, ctx):
        """Manage saved quick replies."""

    @settings.command(name="add")
    async def add(self, ctx, name: str, *, content: str):
        """Save a plain text response. Quote names containing spaces."""
        await self.store(ctx, name, json.dumps({"content": content}))

    @settings.command(name="json")
    async def add_json(self, ctx, name: str, *, payload: str):
        """Save Discord message JSON, including embeds."""
        await self.store(ctx, name, payload)

    async def store(self, ctx, name, payload):
        if not name.strip() or len(name) > 100:
            return await ctx.send("Template name must be 1–100 characters.")
        try:
            parse_payload(payload)
        except (ValueError, TypeError, AttributeError, KeyError):
            return await ctx.send("Invalid message payload.")
        async with self.config.guild(ctx.guild).templates() as templates:
            templates[name] = payload
        await ctx.send("Template saved.")

    @settings.command(name="globalize")
    @commands.is_owner()
    async def globalize(self, ctx, *, name: str):
        """Copy a local template into the global library."""
        local = await self.config.guild(ctx.guild).templates()
        if name not in local:
            return await ctx.send("Local template not found.")
        async with self.config.global_templates() as templates:
            templates[name] = local[name]
        await ctx.send("Global template saved.")

    @settings.command(name="globalremove")
    @commands.is_owner()
    async def globalremove(self, ctx, *, name: str):
        async with self.config.global_templates() as templates:
            templates.pop(name, None)
        await ctx.send("Global template removed.")

    @settings.command(name="remove")
    async def remove(self, ctx, *, name: str):
        async with self.config.guild(ctx.guild).templates() as templates:
            templates.pop(name, None)
        await ctx.send("Template removed.")

    @settings.command(name="list")
    async def list_templates(self, ctx):
        templates = await self.available_templates(ctx.guild)
        for page in pagify("\n".join(sorted(templates)) or "No templates."):
            await ctx.send(page, allowed_mentions=discord.AllowedMentions.none())

    @settings.command(name="role")
    async def role(self, ctx, role: discord.Role):
        """Toggle a role's permission to use Quick Reply."""
        if role.is_default():
            return await ctx.send("Choose a staff role, not everyone.")
        async with self.config.guild(ctx.guild).roles() as roles:
            if role.id in roles:
                roles.remove(role.id)
            else:
                roles.append(role.id)
        await ctx.send("Role access updated.")
