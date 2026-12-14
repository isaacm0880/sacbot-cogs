"""Guild-scoped AutoRoom dashboard settings."""
import discord
from redbot.core import commands


def dashboard_page(*args, **kwargs):
    def decorate(func):
        func.__dashboard_decorator_params__ = (args, kwargs)
        return func
    return decorate


class DashboardIntegration:
    @commands.Cog.listener()
    async def on_dashboard_cog_add(self, dashboard_cog):
        dashboard_cog.rpc.third_parties_handler.add_third_party(self)

    @dashboard_page(name="settings", description="Manage AutoRoom sources and active rooms.", methods=("GET", "POST"))
    async def dashboard_settings(self, user_id: int, guild_id: int, **kwargs):
        user = kwargs["user"]
        guild = self.bot.get_guild(int(guild_id))
        if guild is None:
            return {"status": 1, "error_code": 404, "message": "Server not found."}
        member = guild.get_member(user.id)
        if not (await self.bot.is_owner(user) or (member and member.guild_permissions.manage_guild)):
            return {"status": 1, "error_code": 403, "message": "Manage Server permission is required."}

        import wtforms

        config = self.config.guild(guild)
        current = await config.all()
        voice_choices = [(str(c.id), (c.category.name + " / " if c.category else "") + c.name) for c in guild.voice_channels if str(c.id) not in current["rooms"]]
        category_choices = [(str(c.id), c.name) for c in guild.categories]
        if not category_choices:
            try:
                category_choices = [(str(c.id), c.name) for c in await guild.fetch_channels() if isinstance(c, discord.CategoryChannel)]
            except discord.HTTPException:
                pass

        class SettingsForm(kwargs["Form"]):
            def __init__(self):
                super().__init__(prefix="autoroom_settings_")

            action = wtforms.SelectField("Action", choices=[("save", "Add or update source"), ("remove", "Remove source")])
            source = wtforms.SelectField("Creation channel", choices=voice_choices, validators=[wtforms.validators.InputRequired()])
            category = wtforms.SelectField("Destination category", choices=[("0", "No category")] + category_choices)
            template = wtforms.StringField("Room name template", default="{user}'s Room", validators=[wtforms.validators.Length(max=100)])
            submit = wtforms.SubmitField("Apply changes")

        form = SettingsForm()
        if form.validate_on_submit():
            async with self.lock(guild):
                source = guild.get_channel(int(form.source.data))
                rooms = await config.rooms()
                if not isinstance(source, discord.VoiceChannel) or str(source.id) in rooms:
                    return {"status": 1, "message": "Select a permanent voice channel."}
                async with config.sources() as sources:
                    if form.action.data == "remove":
                        sources.pop(str(source.id), None)
                    else:
                        category = guild.get_channel(int(form.category.data)) if form.category.data != "0" else None
                        template = (form.template.data or "").strip()
                        if (form.category.data != "0" and not isinstance(category, discord.CategoryChannel)) or not template:
                            return {"status": 1, "message": "Select a destination category and enter a room name template."}
                        sources[str(source.id)] = {"category": category.id if category else None, "name": template}
            return {"status": 0, "notifications": [{"message": "AutoRoom settings saved.", "category": "success"}], "redirect_url": kwargs["request_url"]}

        def channel_name(channel_id):
            if channel_id is None:
                return "No category"
            channel = guild.get_channel(int(channel_id))
            return channel.name if channel else "Missing channel (" + str(channel_id) + ")"

        sources = [{"source": channel_name(key), "category": channel_name(value["category"]), "template": value["name"]} for key, value in current["sources"].items()]
        rooms = []
        for key, value in current["rooms"].items():
            channel = guild.get_channel(int(key))
            owner = guild.get_member(value["owner"])
            if isinstance(channel, discord.VoiceChannel):
                rooms.append({"name": channel.name, "owner": owner.display_name if owner else str(value["owner"]), "members": len(channel.members)})

        from html import escape
        source_rows = "".join("<tr><td>" + escape(x["source"]) + "</td><td>" + escape(x["category"]) + "</td><td>" + escape(x["template"]) + "</td></tr>" for x in sources) or '<tr><td colspan="3">No sources configured.</td></tr>'
        room_rows = "".join("<tr><td>" + escape(x["name"]) + "</td><td>" + escape(x["owner"]) + "</td><td>" + str(x["members"]) + "</td></tr>" for x in rooms) or '<tr><td colspan="3">No active rooms.</td></tr>'
        return {"status": 0, "web_content": {"source": """
<h3>AutoRoom settings</h3>
<p>Configure join-to-create voice channels. Use <code>{user}</code> for the creator's display name. To edit a source, select it and enter its updated settings.</p>
{{ form|safe }}
<h4 class="mt-4">Configured sources</h4>
<table class="table"><thead><tr><th>Source</th><th>Destination</th><th>Room name</th></tr></thead><tbody>
""" + source_rows + """
</tbody></table>
<h4 class="mt-4">Active AutoRooms</h4>
<table class="table"><thead><tr><th>Room</th><th>Owner</th><th>Members</th></tr></thead><tbody>
""" + room_rows + """
</tbody></table>
""", "form": form}}
