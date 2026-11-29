"""Administrator-only HTML channel history export."""
import asyncio
import html
import re
from typing import Optional
import tempfile
from urllib.parse import urlsplit

import discord
from redbot.core import commands


def esc(value):
    return html.escape(str(value), quote=True)


def link(url, label):
    try:
        parsed = urlsplit(str(url))
        if parsed.scheme == "https" and parsed.hostname and not parsed.username and not parsed.password:
            return f'<a href="{esc(url)}" rel="noreferrer">{esc(label)}</a>'
    except ValueError:
        pass
    return esc(label)


def render_message(message):
    parts = [
        f'<article><header><strong>{esc(message.author.display_name)}</strong> '
        f'({esc(message.author)}; {message.author.id}) · '
        f'{esc(message.created_at.isoformat())} · ID {message.id}</header>',
        f'<div class="content">{esc(message.content)}</div>',
    ]
    if message.edited_at:
        parts.append(f'<small>Edited: {esc(message.edited_at.isoformat())}</small>')
    for attachment in message.attachments:
        parts.append(f'<p>Attachment: {link(attachment.url, attachment.filename)}</p>')
    for embed in message.embeds:
        parts.append('<section class="embed">')
        if embed.author.name:
            parts.append(f'<strong>{esc(embed.author.name)}</strong>')
        if embed.title:
            parts.append(f'<h3>{link(embed.url, embed.title) if embed.url else esc(embed.title)}</h3>')
        if embed.description:
            parts.append(f'<div class="content">{esc(embed.description)}</div>')
        for field in embed.fields:
            parts.append(f'<h4>{esc(field.name)}</h4><div class="content">{esc(field.value)}</div>')
        for media in (embed.image, embed.thumbnail):
            if media.url:
                parts.append(f'<p>{link(media.url, "Embed image")}</p>')
        if embed.footer.text:
            parts.append(f'<small>{esc(embed.footer.text)}</small>')
        parts.append('</section>')
    parts.append('</article>')
    return "".join(parts)


class ChannelExport(commands.Cog, name="sb-channelexport"):
    """Export Discord channel history as a static HTML document."""

    def __init__(self, bot):
        self.bot = bot
        self.lock = asyncio.Lock()

    @commands.hybrid_group(name="sb-channelexport")
    @commands.guild_only()
    @commands.admin_or_permissions(administrator=True)
    async def channel_export(self, ctx):
        """Export channel history."""

    @channel_export.command(name="export")
    @commands.guild_only()
    @commands.admin_or_permissions(administrator=True)
    async def export(self, ctx, source: discord.TextChannel, output: Optional[discord.TextChannel] = None):
        """Export all accessible messages from source and upload to output."""
        guild = ctx.guild
        if output is None:
            output = ctx.channel
        if not isinstance(output, discord.TextChannel):
            return await ctx.send("Choose a text channel as the output.", ephemeral=True)
        if source.guild.id != guild.id or output.guild.id != guild.id:
            return await ctx.send("Both channels must belong to this server.", ephemeral=True)
        if not ctx.author.guild_permissions.administrator:
            return await ctx.send("Administrator permission required.", ephemeral=True)
        for member in (ctx.author, guild.me):
            perms = source.permissions_for(member)
            if not (perms.view_channel and perms.read_message_history):
                return await ctx.send("Source channel history permission is missing.", ephemeral=True)
            perms = output.permissions_for(member)
            if not (perms.view_channel and perms.send_messages and perms.attach_files):
                return await ctx.send("Output channel requires View Channel, Send Messages and Attach Files.", ephemeral=True)
        # Prevent accidental disclosure to a wider audience.
        for member in guild.members:
            if output.permissions_for(member).view_channel and not source.permissions_for(member).view_channel:
                return await ctx.send("Output is visible to members who cannot view the source. Choose a restricted output channel.", ephemeral=True)
        if not guild.chunked:
            return await ctx.send("Member cache is incomplete; cannot verify output visibility safely.", ephemeral=True)
        if self.lock.locked():
            return await ctx.send("An export is already running. Try again later.", ephemeral=True)
        await ctx.defer(ephemeral=True)
        async with self.lock:
            count = 0
            limit = guild.filesize_limit
            try:
                with tempfile.TemporaryFile(mode="w+b") as archive:
                    def write(value):
                        archive.write(value.encode("utf-8"))
                    write('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Channel export</title><style>body{background:#313338;color:#eee;font:15px system-ui;margin:24px}article{border-bottom:1px solid #555;padding:14px 0}header,small{color:#bbb}.content{white-space:pre-wrap;overflow-wrap:anywhere}.embed{background:#26272b;border-left:4px solid #5865f2;padding:12px;margin:8px 0}a{color:#8bbaff}</style><body>')
                    write(f'<h1>{esc(guild.name)} / #{esc(source.name)}</h1><p>Channel ID: {source.id} · Times in UTC</p>')
                    async for message in source.history(limit=None, oldest_first=True):
                        write(render_message(message))
                        count += 1
                        if archive.tell() + 256 > limit:
                            return await ctx.send("Export exceeds Discord's upload limit. No partial export was uploaded.", ephemeral=True)
                    write(f'<p>Total messages: {count}</p></body></html>')
                    archive.seek(0)
                    safe_name = re.sub(r"[^\w-]", "_", source.name)[:100]
                    await output.send(file=discord.File(archive, filename=f"channel-{safe_name}-{source.id}.html"), allowed_mentions=discord.AllowedMentions.none())
                await ctx.send(f"Exported {count} messages to {output.mention}.", ephemeral=True, allowed_mentions=discord.AllowedMentions.none())
            except discord.HTTPException:
                await ctx.send("Export failed: Discord rejected history access or the upload.", ephemeral=True)
