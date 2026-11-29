"""Validate user-controlled embed content before sending it to Discord."""

from datetime import datetime
import json
import re
from urllib.parse import urlsplit

import discord


def _url(value, name):
    value = (value or "").strip()
    if not value:
        return None
    if len(value) > 2048:
        raise ValueError(name + " URL exceeds 2048 characters.")
    try:
        parsed = urlsplit(value)
    except ValueError:
        raise ValueError(name + " must be a valid HTTPS URL.") from None
    if (
        parsed.scheme.lower() != "https"
        or not parsed.hostname
        or parsed.username
        or parsed.password
        or any(c.isspace() for c in value)
    ):
        raise ValueError(name + " must be a valid HTTPS URL.")
    return value


def build_embed(
    title="",
    description="",
    colour="#5865F2",
    timestamp="",
    footer="",
    *,
    url="",
    author="",
    author_url="",
    author_icon="",
    thumbnail="",
    image="",
    footer_icon="",
    fields_json="[]",
):
    """Create a single embed with Discord's field and total character limits."""
    title = title or ""
    description = description or ""
    footer = footer or ""
    author = author or ""
    colour = (colour or "#5865F2").strip()
    if not colour.startswith("#"):
        colour = "#" + colour
    if not re.fullmatch(r"#[0-9a-fA-F]{6}", colour):
        raise ValueError("Colour must use #RRGGBB.")
    try:
        colour_value = int(colour[1:], 16)
    except ValueError:
        raise ValueError("Colour must use #RRGGBB.") from None

    try:
        fields = json.loads(fields_json or "[]")
    except (json.JSONDecodeError, TypeError):
        raise ValueError("Invalid embed fields data.") from None
    if not isinstance(fields, list) or len(fields) > 25:
        raise ValueError("An embed can contain at most 25 fields.")

    if any(len(value) > limit for value, limit in (
        (title, 256), (description, 4096), (footer, 2048), (author, 256)
    )):
        raise ValueError("An embed field exceeds Discord's length limit.")

    count = sum(map(len, (title, description, footer, author)))
    clean_fields = []
    for entry in fields:
        if not isinstance(entry, dict):
            raise ValueError("Each field must be an object.")
        name = entry.get("name")
        value = entry.get("value")
        if not isinstance(name, str) or not isinstance(value, str):
            raise ValueError("Field names and values must be text.")
        name = name if name.strip() else "\u200b"
        value = value if value.strip() else "\u200b"
        if len(name) > 256 or len(value) > 1024:
            raise ValueError("Every field needs a name (1-256) and value (1-1024).")
        count += len(name) + len(value)
        clean_fields.append((name, value, entry.get("inline") is True))
    if count > 6000:
        raise ValueError("The embed exceeds Discord's 6000-character limit.")

    title_url = _url(url, "Title")
    author_link = _url(author_url, "Author")
    author_avatar = _url(author_icon, "Author icon")
    thumbnail_url = _url(thumbnail, "Thumbnail")
    image_url = _url(image, "Image")
    footer_avatar = _url(footer_icon, "Footer icon")

    if author_link and not author:
        raise ValueError("Provide an author name when using an author URL.")
    if author_avatar and not author:
        raise ValueError("Provide an author name when using an author icon.")
    if footer_avatar and not footer:
        raise ValueError("Provide footer text when using a footer icon.")

    if not (title or description or author or footer or thumbnail_url or image_url or clean_fields):
        raise ValueError("Enter embed content before posting.")

    stamp = None
    if timestamp == "now":
        stamp = discord.utils.utcnow()
    elif timestamp:
        try:
            stamp = datetime.fromisoformat(timestamp.replace("Z", "+00:00"))
        except ValueError:
            raise ValueError("Timestamp must use ISO 8601 with a timezone.") from None
        if stamp.tzinfo is None:
            raise ValueError("Custom timestamp requires a timezone offset.")

    embed = discord.Embed(
        title=title or None,
        description=description or None,
        colour=discord.Colour(colour_value),
        url=title_url,
        timestamp=stamp,
    )
    if author:
        embed.set_author(name=author, url=author_link, icon_url=author_avatar)
    if thumbnail_url:
        embed.set_thumbnail(url=thumbnail_url)
    if image_url:
        embed.set_image(url=image_url)
    if footer:
        embed.set_footer(text=footer, icon_url=footer_avatar)
    for name, value, inline in clean_fields:
        embed.add_field(name=name, value=value, inline=inline)
    return embed
