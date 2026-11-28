"""Unit tests for the standalone sb-embedbuilder validator.

A small discord.py stub keeps this test independent of an installed Red bot.
"""
import importlib.util
import json
from pathlib import Path
import sys
import types
import unittest
from datetime import datetime, timezone


class StubEmbed:
    def __init__(self, **kwargs):
        self.values = kwargs
        self.fields = []
        self.author = None
        self.footer = None
        self.thumbnail = None
        self.image = None

    def set_author(self, **kwargs):
        self.author = kwargs

    def set_thumbnail(self, **kwargs):
        self.thumbnail = kwargs

    def set_image(self, **kwargs):
        self.image = kwargs

    def set_footer(self, **kwargs):
        self.footer = kwargs

    def add_field(self, **kwargs):
        self.fields.append(kwargs)


fake_discord = types.ModuleType("discord")
fake_discord.Embed = StubEmbed
fake_discord.Colour = lambda value: value
fake_discord.utils = types.SimpleNamespace(utcnow=lambda: datetime.now(timezone.utc))
sys.modules.setdefault("discord", fake_discord)
path = Path(__file__).resolve().parents[1] / "sbembedbuilder" / "embeds.py"
spec = importlib.util.spec_from_file_location("standalone_embed_validator", path)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
build_embed = module.build_embed


class EmbedValidationTests(unittest.TestCase):
    def test_rich_embed_and_multiple_fields(self):
        embed = build_embed(
            title="Hello", description="Body", author="SacBot",
            thumbnail="https://example.org/thumbnail.png",
            image="https://example.org/image.png",
            colour="#12ABEF", footer="Footer", timestamp="now",
            fields_json=json.dumps([
                {"name": "Status", "value": "Online", "inline": True},
                {"name": "Description", "value": "Info", "inline": False},
            ]),
        )
        self.assertEqual(embed.values["title"], "Hello")
        self.assertEqual(embed.values["colour"], 0x12ABEF)
        self.assertEqual(len(embed.fields), 2)
        self.assertTrue(embed.fields[0]["inline"])
        self.assertEqual(embed.image["url"], "https://example.org/image.png")
        self.assertTrue(embed.values["timestamp"].tzinfo)

    def test_reject_unsupported_url_schemes(self):
        for invalid in ("javascript:alert(1)", "http://example.org", "file:///etc/passwd"):
            with self.subTest(invalid=invalid):
                with self.assertRaises(ValueError):
                    build_embed(title="X", image=invalid)

    def test_reject_embed_over_limits(self):
        with self.assertRaises(ValueError):
            build_embed(title="X" * 257)
        with self.assertRaises(ValueError):
            build_embed(title="X", fields_json=json.dumps(
                [{"name": "A", "value": "B"}] * 26
            ))

    def test_reject_invalid_fields(self):
        for bad in ("{", "{}", '[{"name": "A", "value": ""}]'):
            with self.subTest(fields=bad):
                with self.assertRaises(ValueError):
                    build_embed(title="Good", fields_json=bad)

    def test_require_timezone_in_custom_timestamp(self):
        with self.assertRaises(ValueError):
            build_embed(title="Hello", timestamp="2026-11-28T21:00:00")
        valid = build_embed(title="Hello", timestamp="2026-11-28T21:00:00+00:00")
        self.assertEqual(valid.values["timestamp"].utcoffset().total_seconds(), 0)

    def test_reject_empty_and_bad_colour(self):
        with self.assertRaises(ValueError):
            build_embed()
        with self.assertRaises(ValueError):
            build_embed(title="Hello", colour="#ZZZZZZ")

    def test_reject_missing_author_or_footer_when_icon_is_used(self):
        with self.assertRaises(ValueError):
            build_embed(title="Hello", author_icon="https://example.org/img.png")
        with self.assertRaises(ValueError):
            build_embed(title="Hello", footer_icon="https://example.org/img.png")


if __name__ == "__main__":
    unittest.main()
