"""Dashboard-powered embed editor for Red-DiscordBot."""
from pathlib import Path

import discord
from redbot.core import commands
from .embeds import build_embed
import json
import asyncio
import re

EDITOR = Path(__file__).with_name("editor.html")


def dashboard_page(*args, **kwargs):
    def decorate(func):
        func.__dashboard_decorator_params__ = (args, kwargs)
        return func
    return decorate


class EmbedBuilder(commands.Cog, name="sb-embedbuilder"):
    """Build and post rich Discord embeds from the Red-Web-Dashboard."""

    def __init__(self, bot):
        self.bot = bot
        self.webhook_lock = asyncio.Lock()

    @commands.Cog.listener()
    async def on_dashboard_cog_add(self, dashboard_cog):
        dashboard_cog.rpc.third_parties_handler.add_third_party(self)

    @dashboard_page(
        name="builder", description="Create, preview and post an embed.",
        methods=("GET", "POST"),
    )
    async def dashboard_builder(self, user_id: int, guild_id: int, **kwargs):
        import wtforms

        guild = kwargs["guild"]
        user = kwargs["user"]
        member = guild.get_member(user.id)
        owner = await self.bot.is_owner(user)
        if not (owner or (member and member.guild_permissions.manage_guild)):
            return {"status": 1, "error_code": 403, "message": "Manage Server permission required."}
        if member is None or guild.me is None:
            return {"status": 1, "error_code": 403, "message": "You and the bot must belong to this server."}

        channels = [
            channel for channel in guild.text_channels
            if channel.permissions_for(member).view_channel
            and channel.permissions_for(member).send_messages
            and channel.permissions_for(guild.me).view_channel
            and channel.permissions_for(guild.me).send_messages
            and channel.permissions_for(guild.me).embed_links
        ]

        class BuilderForm(kwargs["Form"]):
            channel = wtforms.SelectField(
                "Destination channel",
                choices=[("", "Select a channel")] + [(str(channel.id), "#" + channel.name) for channel in channels],
            )
            sender_mode = wtforms.SelectField("Sender", choices=[("bot", "Bot"), ("webhook", "Webhook")], default="bot")
            webhook_name = wtforms.StringField("Webhook display name (optional)", validators=[wtforms.validators.Length(max=80)])
            webhook_avatar = wtforms.StringField("Webhook avatar URL (HTTPS, optional)", validators=[wtforms.validators.Length(max=2048)])
            content = wtforms.TextAreaField("Message content (optional)", validators=[wtforms.validators.Length(max=2000)])
            title = wtforms.StringField("Title")
            description = wtforms.TextAreaField("Description")
            url = wtforms.StringField("Title link (HTTPS)")
            colour = wtforms.StringField("Embed colour", default="#5865F2")
            author = wtforms.StringField("Author name")
            author_url = wtforms.StringField("Author link (HTTPS)")
            author_icon = wtforms.StringField("Author icon (HTTPS)")
            thumbnail = wtforms.StringField("Thumbnail image (HTTPS)")
            image = wtforms.StringField("Large image (HTTPS)")
            footer = wtforms.StringField("Footer text")
            footer_icon = wtforms.StringField("Footer icon (HTTPS)")
            timestamp = wtforms.SelectField(
                "Timestamp",
                choices=[
                    ("", "None"),
                    ("now", "Time of posting"),
                    ("custom", "Custom date/time"),
                ],
            )
            custom_timestamp = wtforms.StringField("Custom timestamp (ISO 8601, including timezone)")
            fields_json = wtforms.HiddenField(default="[]")
            embeds_json = wtforms.HiddenField(default="")
            quickreply_name = wtforms.StringField("Quick Reply template name", validators=[wtforms.validators.Length(max=100)])
            quickreply_scope = wtforms.SelectField("Quick Reply availability", choices=([("global", "All servers")] if owner else []) + [("guild", "This server only")], default="global" if owner else "guild")
            save_quickreply = wtforms.SubmitField("Save as Quick Reply template")
            submit = wtforms.SubmitField("Post message")

        form = BuilderForm()
        notices = []
        if form.validate_on_submit():
            try:
                channel = next((c for c in channels if str(c.id) == form.channel.data), None)
                if channel is None and not form.save_quickreply.data:
                    raise ValueError("Select a channel you can post to.")
                stamp = (
                    form.custom_timestamp.data
                    if form.timestamp.data == "custom"
                    else form.timestamp.data
                ) or ""
                if form.timestamp.data == "custom" and not stamp:
                    raise ValueError("Enter a custom timestamp with a timezone.")
                message_content = form.content.data or ""
                has_embed = any((form.title.data, form.description.data, form.author.data, form.footer.data, form.thumbnail.data, form.image.data, form.url.data, form.author_url.data, form.author_icon.data, form.footer_icon.data, stamp, (form.fields_json.data or "[]") != "[]"))
                if not message_content.strip() and not has_embed and not form.embeds_json.data:
                    raise ValueError("Enter message content or an embed.")
                embed = build_embed(
                    title=form.title.data or "",
                    description=form.description.data or "",
                    colour=form.colour.data or "",
                    timestamp=stamp,
                    footer=form.footer.data or "",
                    url=form.url.data or "",
                    author=form.author.data or "",
                    author_url=form.author_url.data or "",
                    author_icon=form.author_icon.data or "",
                    thumbnail=form.thumbnail.data or "",
                    image=form.image.data or "",
                    footer_icon=form.footer_icon.data or "",
                    fields_json=form.fields_json.data or "[]",
                ) if has_embed and not form.embeds_json.data else None
                embeds = [embed] if embed is not None else []
                if form.embeds_json.data:
                    try:
                        entries = json.loads(form.embeds_json.data)
                    except (ValueError, TypeError):
                        raise ValueError("Invalid multiple embed data.") from None
                    if not isinstance(entries, list) or len(entries) > 10:
                        raise ValueError("A message can contain at most 10 embeds.")
                    allowed = {"title", "description", "colour", "timestamp", "footer", "url", "author", "author_url", "author_icon", "thumbnail", "image", "footer_icon", "fields_json"}
                    for entry in entries:
                        if not isinstance(entry, dict) or not set(entry) <= allowed or not all(isinstance(v, str) for v in entry.values()):
                            raise ValueError("Invalid embed properties.")
                        embeds.append(build_embed(**entry))
                    if sum(len(e) for e in embeds) > 6000:
                        raise ValueError("All embeds combined must fit within 6000 characters.")
                    if not embeds and not message_content.strip():
                        raise ValueError("Enter message content or an embed.")
                if form.save_quickreply.data:
                    if not member.guild_permissions.manage_guild:
                        raise ValueError("Manage Server is required to save templates.")
                    quickreply = self.bot.get_cog("sb-quickreply")
                    if quickreply is None:
                        raise ValueError("Load sbquickreply first.")
                    name = (form.quickreply_name.data or "").strip()
                    if not name or len(name) > 100:
                        raise ValueError("Enter a Quick Reply template name.")
                    raw = json.dumps({"content": message_content, "embeds": [e.to_dict() for e in embeds]})
                    if int(guild_id) != guild.id:
                        raise ValueError("Dashboard server mismatch.")
                    if form.quickreply_scope.data == "global":
                        if not owner:
                            raise ValueError("Only the bot owner can save global templates.")
                        storage = quickreply.config.global_templates
                        scope_label = "all servers"
                    else:
                        storage = quickreply.config.guild_from_id(int(guild_id)).templates
                        scope_label = f"server {guild.id}"
                    async with storage() as templates:
                        templates[name] = raw
                    if (await storage()).get(name) != raw:
                        raise ValueError("Template storage verification failed.")
                    return {"status": 0, "notifications": [{"message": f"Quick Reply template saved to {scope_label}: {name}", "category": "success"}], "redirect_url": kwargs["request_url"]}
                # Channel and member permissions are evaluated for each request.
                payload = dict(content=message_content or None, allowed_mentions=discord.AllowedMentions.none())
                if embeds:
                    payload["embeds"] = embeds
                if form.sender_mode.data == "webhook":
                    if not channel.permissions_for(member).manage_webhooks:
                        raise ValueError("You need Manage Webhooks in the destination channel.")
                    if not channel.permissions_for(guild.me).manage_webhooks:
                        raise ValueError("The bot needs Manage Webhooks in the destination channel.")
                    name = (form.webhook_name.data or "").strip()
                    avatar = (form.webhook_avatar.data or "").strip()
                    if name and (len(name) > 80 or re.search(r"discord|clyde", name, re.I)):
                        raise ValueError("Choose a webhook name of up to 80 characters without reserved names.")
                    if avatar:
                        from urllib.parse import urlsplit
                        parsed = urlsplit(avatar)
                        if len(avatar) > 2048 or parsed.scheme != "https" or not parsed.hostname or parsed.username or parsed.password or any(c.isspace() for c in avatar):
                            raise ValueError("Enter a valid HTTPS avatar URL.")
                    async with self.webhook_lock:
                        hooks = await channel.webhooks()
                        hook = next((h for h in hooks if h.type == discord.WebhookType.incoming and h.name == "SacBot EmbedBuilder" and h.user and h.user.id == self.bot.user.id and h.token), None)
                        if hook is None:
                            hook = await channel.create_webhook(name="SacBot EmbedBuilder", reason="EmbedBuilder posting")
                    if name:
                        payload["username"] = name
                    if avatar:
                        payload["avatar_url"] = avatar
                    await hook.send(**payload, wait=True)
                else:
                    await channel.send(**payload)
                return {
                    "status": 0,
                    "notifications": [{"message": "Message posted successfully.", "category": "success"}],
                    "redirect_url": kwargs["request_url"],
                }
            except ValueError as exc:
                notices.append({"message": str(exc), "category": "danger"})
            except discord.HTTPException:
                notices.append({"message": "Discord rejected the message. Check URLs and permissions.", "category": "danger"})

        visible_channels = {str(c.id): c.name for c in guild.channels if c.permissions_for(member).view_channel}
        channel_json = json.dumps(visible_channels, ensure_ascii=True).replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")
        # Insert data after template rendering via a safe JSON string literal in an HTML attribute.
        from html import escape
        source = EDITOR.read_text(encoding="utf-8").replace("SB_CHANNEL_DATA_PLACEHOLDER", escape(channel_json, quote=True).replace("{", "&#123;").replace("}", "&#125;"))
        return {
            "status": 0,
            "notifications": notices,
            "web_content": {"source": source, "form": form, "fullscreen": True},
        }
