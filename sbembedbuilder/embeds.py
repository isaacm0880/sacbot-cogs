"""Validate and construct a single embed without executing templates."""
from datetime import datetime
import discord

def build_embed(title="", description="", colour="#5865F2", timestamp="", footer=""):
    if len(title) > 256 or len(description) > 4096 or len(footer) > 2048:
        raise ValueError("Embed field exceeds Discord's length limit.")
    if len(title) + len(description) + len(footer) > 6000:
        raise ValueError("Embed exceeds 6000 characters.")
    if not (title or description):
        raise ValueError("Enter a title or description.")
    if len(colour) != 7 or not colour.startswith("#"):
        raise ValueError("Colour must be #RRGGBB.")
    try:
        colour_value = int(colour[1:], 16)
    except ValueError:
        raise ValueError("Invalid colour.") from None
    stamp = None
    if timestamp == "now":
        stamp = discord.utils.utcnow()
    elif timestamp:
        stamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            raise ValueError("Custom timestamp requires a timezone offset.")
    embed = discord.Embed(title=title or None, description=description or None,
                          colour=colour_value, timestamp=stamp)
    if footer:
        embed.set_footer(text=footer)
    return embed
