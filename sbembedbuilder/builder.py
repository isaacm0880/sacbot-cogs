import discord
from redbot.core import commands
from .embeds import build_embed

def dashboard_page(*args, **kwargs):
    def decorate(func):
        func.__dashboard_decorator_params__ = (args, kwargs)
        return func
    return decorate

class EmbedBuilder(commands.Cog, name="sb-embedbuilder"):
    """Build Discord embeds from the dashboard."""
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_dashboard_cog_add(self, dashboard_cog):
        dashboard_cog.rpc.third_parties_handler.add_third_party(self)

    @dashboard_page(name="builder", description="Create and post an embed.", methods=("GET", "POST"))
    async def dashboard_builder(self, user_id, guild_id, **kwargs):
        import wtforms
        user, guild = kwargs["user"], kwargs["guild"]
        if not (await self.bot.is_owner(user) or (isinstance(user, discord.Member) and user.guild_permissions.manage_guild)):
            return {"status": 1, "error_code": 403, "message": "Manage Server permission required."}
        member = guild.get_member(user.id)
        channels = [c for c in guild.text_channels if guild.me and member is not None and
                    c.permissions_for(member).view_channel and c.permissions_for(member).send_messages and
                    c.permissions_for(guild.me).view_channel and c.permissions_for(guild.me).send_messages and
                    c.permissions_for(guild.me).embed_links]
        class BuilderForm(kwargs["Form"]):
            channel = wtforms.SelectField("Channel", choices=[(str(c.id), c.name) for c in channels])
            title = wtforms.StringField("Title")
            description = wtforms.TextAreaField("Description")
            colour = wtforms.StringField("Colour (#RRGGBB)", default="#5865F2")
            footer = wtforms.StringField("Footer")
            timestamp = wtforms.StringField("Timestamp (blank, now, or ISO 8601 with timezone)")
            submit = wtforms.SubmitField("Post embed")
        form = BuilderForm()
        notices = []
        if form.validate_on_submit():
            try:
                channel = next((c for c in channels if str(c.id) == form.channel.data), None)
                if channel is None:
                    raise ValueError("Select an accessible channel.")
                embed = build_embed(form.title.data or "", form.description.data or "",
                                    form.colour.data or "", form.timestamp.data or "", form.footer.data or "")
                await channel.send(embed=embed, allowed_mentions=discord.AllowedMentions.none())
                return {"status": 0, "notifications": [{"message": "Embed posted.", "category": "success"}],
                        "redirect_url": kwargs["request_url"]}
            except (ValueError, discord.HTTPException) as exc:
                notices.append({"message": str(exc) if isinstance(exc, ValueError) else "Discord rejected the message.", "category": "danger"})
        return {"status": 0, "notifications": notices, "web_content": {
            "source": "<h3>Embed builder — development preview</h3>{{ form|safe }}", "form": form}}
