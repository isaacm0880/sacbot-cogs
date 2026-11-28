"""Initial voice activity logging implementation."""
import logging

from .dashboard_integration import DashboardIntegration

import discord
from redbot.core import Config, commands

log = logging.getLogger("red.sacbot.sbvoicelog")


class VoiceLog(DashboardIntegration, commands.Cog, name="sb-voicelog"):
    """Log voice activity in the voice channel's own text chat."""

    def __init__(self, bot):
        self.bot = bot
        self.config = Config.get_conf(self, identifier=824196031705, force_registration=True)
        self.config.register_guild(enabled=False, include_bots=False, excluded=[], joins=True, leaves=True)

    @commands.group(name="sb-voicelog")
    @commands.guild_only()
    @commands.admin_or_permissions(manage_guild=True)
    async def voicelog(self, ctx):
        """Configure voice activity logging."""

    @voicelog.command(name="toggle")
    async def toggle(self, ctx, enabled: bool):
        """Enable or disable voice logging."""
        await self.config.guild(ctx.guild).enabled.set(enabled)
        await ctx.send(f"Voice logging {'enabled' if enabled else 'disabled'}.")

    @voicelog.command(name="bots")
    async def bots(self, ctx, enabled: bool):
        """Include or exclude bot activity."""
        await self.config.guild(ctx.guild).include_bots.set(enabled)
        await ctx.send(f"Bot logging {'enabled' if enabled else 'disabled'}.")

    @voicelog.command(name="exclude")
    async def exclude(self, ctx, channel: discord.VoiceChannel):
        """Toggle exclusion for a voice channel."""
        async with self.config.guild(ctx.guild).excluded() as excluded:
            if channel.id in excluded:
                excluded.remove(channel.id)
                status = "included"
            else:
                excluded.append(channel.id)
                status = "excluded"
        await ctx.send(f"**{discord.utils.escape_markdown(channel.name)}** is now {status}.", allowed_mentions=discord.AllowedMentions.none())

    @voicelog.command(name="events")
    async def events(self, ctx, joins: bool, leaves: bool):
        """Set whether joins and leaves are logged."""
        group = self.config.guild(ctx.guild)
        await group.joins.set(joins)
        await group.leaves.set(leaves)
        await ctx.send(f"Joins: {joins}; leaves: {leaves}.")

    @voicelog.command(name="settings")
    async def settings(self, ctx):
        """Show current configuration."""
        data = await self.config.guild(ctx.guild).all()
        await ctx.send(
            f"Enabled: {data['enabled']} | Bots: {data['include_bots']} | "
            f"Joins: {data['joins']} | Leaves: {data['leaves']} | "
            f"Excluded channels: {len(data['excluded'])}"
        )

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if before.channel == after.channel:
            return
        # Snapshot names before awaiting configuration: temporary rooms may disappear.
        previous_name = before.channel.name if before.channel else None
        next_name = after.channel.name if after.channel else None
        data = await self.config.guild(member.guild).all()
        if not data["enabled"] or (member.bot and not data["include_bots"]):
            return
        for channel, channel_name, event, enabled in (
            (before.channel, previous_name, "left", data["leaves"]),
            (after.channel, next_name, "joined", data["joins"]),
        ):
            if not enabled or not isinstance(channel, discord.VoiceChannel):
                continue
            if channel.id in data["excluded"]:
                continue
            me = member.guild.me
            if me is None:
                continue
            perms = channel.permissions_for(me)
            if not (perms.view_channel and perms.send_messages):
                continue
            name = discord.utils.escape_markdown(member.display_name)
            try:
                await channel.send(
                    f"**{name}** {event} **{discord.utils.escape_markdown(channel_name)}**.",
                    allowed_mentions=discord.AllowedMentions.none(),
                )
            except discord.HTTPException:
                log.warning("Voice log delivery failed for channel %s", channel.id, exc_info=True)
