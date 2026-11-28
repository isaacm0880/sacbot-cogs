# sb-embedbuilder (development preview)

A Discord-style embed editor available under **Red-Web-Dashboard → Third Parties → sb-embedbuilder → Builder**. Its live preview is independent of Discord messages; posting happens only after submitting the form.

## Editor features

- Responsive live preview for title, description, colour, author, author icon, thumbnail and main image.
- Optional title/author links, footer/footer icon, native timestamp (off, posting time, or timezone-aware ISO 8601).
- Up to 25 inline or full-width embed fields, with add/remove controls.
- Colour picker, 6000-character counter and seven-format inline Discord timestamp code generator.
- Post directly to a selectable guild channel with server-side input/URL/Discord-limit validation and permission checks.
- Suppresses message mentions by default and uses `textContent` for previewing user text.

## Update

```text
sb!repo update sacbot-dev
sb!cog update sbembedbuilder
sb!reload sbembedbuilder
```

The preview is approximate (Discord renders Markdown differently). Enter **HTTPS** URLs for links and images, and timezone-aware ISO 8601 for custom embed dates, such as `2026-11-28T21:00:00+00:00`.

## Coming later

Post editing/deletion/duplicate, saved drafts/templates, JSON import/export, dropdowns/buttons, and reuse in sb-voicelog and sb-welcomer. These are not implemented yet and no posted-message references are persisted in this preview.

Inspired by the editor approach in [AAA3A EmbedUtils](https://github.com/AAA3A-AAA3A/AAA3A-cogs/tree/main/embedutils); this uses original code and styling.
