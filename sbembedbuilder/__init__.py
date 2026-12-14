from .builder import EmbedBuilder

async def setup(bot):
    await bot.add_cog(EmbedBuilder(bot))
