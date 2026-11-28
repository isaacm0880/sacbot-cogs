# SacBot Cogs

Custom [Red-DiscordBot](https://docs.discord.red/) cogs maintained by [isaacm0880](https://github.com/isaacm0880).

## Available cogs

| Cog | Description | Command |
| --- | --- | --- |
| `example` | Minimal starter cog | `[p]hello` |

## Installation

Install the built-in Downloader cog if it is not already loaded, then add this repository and install a cog. Replace `[p]` with your bot's command prefix.

```text
[p]load downloader
[p]repo add sacbot-cogs https://github.com/isaacm0880/sacbot-cogs
[p]cog install sacbot-cogs example
[p]load example
[p]hello
```

Use `[p]cog update` to update installed cogs after changes are pushed to this repository.

## Developing a cog

Create a new directory at the repository root with a lowercase cog name. Add `__init__.py` with an async `setup(bot)` function, a Python module defining a subclass of `commands.Cog`, and `info.json` describing the cog and how it handles end-user data. The `example/` directory is a starter template.

Run the lightweight checks locally with Python 3.11 or newer:

```bash
python scripts/validate.py
```

GitHub Actions runs the same checks on pushes and pull requests. These checks validate syntax and metadata, not runtime compatibility with a running Red instance.

## Notes

- Only install cogs from repositories you trust; Red cogs run Python code with the bot's permissions.
- The example cog is intentionally minimal and does not require third-party Python dependencies.
- This repository is independent of Red-DiscordBot and its maintainers.
