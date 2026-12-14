# SacBot Cogs

Custom Red-DiscordBot cogs by isaacm0880. Installable module directories are valid Python identifiers, while visible cog names and commands are prefixed with `sb-`.

## Development preview

| Installable cog | Dashboard / Discord display name | Command group | Status |
| --- | --- | --- | --- |
| `sbvoicelog` | `sb-voicelog` | `sb!sb-voicelog` | Join/leave/move logging and initial Dashboard settings page |
| `sbexample` | `sb-example` | `sb!sb-hello` | Minimal example |

EmbedBuilder, AutoPublish, Welcomer and AutoRoom are planned. Current development changes live in `dev/cog-foundation` and are **not** on `main`.

## Install the development preview on SacBot

```text
sb!load downloader
sb!repo add sacbot-dev https://github.com/isaacm0880/sacbot-cogs dev/cog-foundation
sb!cog install sacbot-dev sbvoicelog
sb!load sbvoicelog
sb!sb-voicelog toggle true
```

Open the Dashboard Third Parties page, select your guild, and find `sb-voicelog`. A separate Dashboard companion cog must be installed and loaded. The page is available only to bot owners or guild members with Manage Server permission.

If `voicelog` from an older development commit is installed, unload and uninstall that module before installing `sbvoicelog`. These are separate Red installable module names.

## Development

```bash
python scripts/validate.py
```

This validates syntax and metadata only. Runtime/dashboard testing is required before merging or releasing. See [development roadmap](docs/ROADMAP.md).
