"""A minimal Red-DiscordBot cog used as a starting point."""

from redbot.core import commands


class Example(commands.Cog, name="sb-example"):
    """A simple example cog."""

    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="sb-hello")
    async def hello(self, ctx: commands.Context):
        """Reply with a greeting."""
        await ctx.send("Hello from SacBot Cogs!")
