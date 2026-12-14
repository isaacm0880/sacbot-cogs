from .exporter import ChannelExport


async def setup(bot):
    await bot.add_cog(ChannelExport(bot))
