import asyncio
import logging

from .dashboard_integration import DashboardIntegration

import discord
from redbot.core import Config, commands

log = logging.getLogger("red.sacbot.sbautoroom")


class AutoRoom(DashboardIntegration, commands.Cog, name="sb-autoroom"):
    def __init__(self, bot):
        self.bot = bot
        self.config = Config.get_conf(self, identifier=824196031706, force_registration=True)
        self.config.register_guild(sources={}, rooms={})
        self.locks = {}
        self.recovery = asyncio.create_task(self.recover())

    def cog_unload(self):
        self.recovery.cancel()

    def lock(self, guild):
        return self.locks.setdefault(guild.id, asyncio.Lock())

    async def recover(self):
        await self.bot.wait_until_ready()
        for guild in self.bot.guilds:
            async with self.lock(guild):
                await self.cleanup(guild)

    async def cleanup(self, guild):
        async with self.config.guild(guild).rooms() as rooms:
            for key in list(rooms):
                channel = guild.get_channel(int(key))
                if channel is None:
                    rooms.pop(key)
                elif isinstance(channel, discord.VoiceChannel) and not channel.members:
                    try:
                        await channel.delete(reason="Empty AutoRoom")
                    except discord.HTTPException:
                        log.warning("Could not delete AutoRoom %s", key)
                    else:
                        rooms.pop(key)

    @commands.hybrid_group(name="sb-autoroom")
    @commands.guild_only()
    @commands.admin_or_permissions(manage_guild=True)
    async def autoroom(self, ctx):
        """Configure join-to-create rooms."""

    @autoroom.command(name="add")
    async def add(self, ctx, source: discord.VoiceChannel, category: discord.CategoryChannel):
        """Configure a creation channel and destination category."""
        async with self.config.guild(ctx.guild).sources() as sources:
            sources[str(source.id)] = {"category": category.id, "name": "{user}'s Room"}
        await ctx.send(f"Set {source.mention} as an AutoRoom creation channel.")

    @autoroom.command(name="remove")
    async def remove(self, ctx, source: discord.VoiceChannel):
        async with self.config.guild(ctx.guild).sources() as sources:
            sources.pop(str(source.id), None)
        await ctx.send(f"Unset {source.mention} as an AutoRoom creation channel.")

    @autoroom.command(name="name")
    async def name(self, ctx, source: discord.VoiceChannel, *, template: str):
        """Set a room name template using {user}."""
        if not template.strip() or len(template) > 100:
            return await ctx.send("Use a name template of 1–100 characters.")
        async with self.config.guild(ctx.guild).sources() as sources:
            if str(source.id) not in sources:
                return await ctx.send("Configure that creation channel first.")
            sources[str(source.id)]["name"] = template
        await ctx.send("Room naming template updated.")

    @commands.Cog.listener()
    async def on_voice_state_update(self, member, before, after):
        if member.bot or before.channel == after.channel:
            return
        guild = member.guild
        async with self.lock(guild):
            config = self.config.guild(guild)
            sources = await config.sources()
            source = after.channel
            if source and str(source.id) in sources and member.voice and member.voice.channel == source:
                settings = sources[str(source.id)]
                category = guild.get_channel(settings["category"]) if settings["category"] is not None else None
                if settings["category"] is not None and not isinstance(category, discord.CategoryChannel):
                    return
                name = settings["name"].replace("{user}", member.display_name)[:100]
                room = None
                try:
                    room = await guild.create_voice_channel(name, category=category, reason="AutoRoom creation")
                    async with config.rooms() as rooms:
                        rooms[str(room.id)] = {"owner": member.id, "source": source.id}
                    if member.voice and member.voice.channel == source:
                        await member.move_to(room, reason="AutoRoom creation")
                        self.bot.dispatch("sb_autoroom_created", member, room, source)
                except discord.HTTPException:
                    log.exception("AutoRoom creation or move failed")
            await self.cleanup(guild)
