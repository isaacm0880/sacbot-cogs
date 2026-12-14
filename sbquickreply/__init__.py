from .quickreply import QuickReply

async def setup(bot):
    await bot.add_cog(QuickReply(bot))
