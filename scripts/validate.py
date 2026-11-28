"""Validate Red-DiscordBot cog layout, JSON metadata and Python syntax."""

import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REQUIRED = {"author", "name", "short", "description", "end_user_data_statement"}


def read_json(path):
    with path.open(encoding="utf-8") as source:
        return json.load(source)


def main():
    root_metadata = read_json(ROOT / "info.json")
    if not root_metadata.get("author"):
        raise ValueError("Root info.json must list an author")

    cogs = []
    for directory in sorted(ROOT.iterdir()):
        if not directory.is_dir() or directory.name.startswith("."):
            continue
        metadata_file = directory / "info.json"
        if not metadata_file.exists():
            continue
        metadata = read_json(metadata_file)
        missing = REQUIRED - metadata.keys()
        if missing:
            raise ValueError(f"{metadata_file}: missing {sorted(missing)}")
        if metadata.get("type", "COG") != "COG":
            continue
        if not (directory / "__init__.py").exists():
            raise ValueError(f"{directory}: missing __init__.py")
        if not any(path.name not in {"__init__.py"} for path in directory.glob("*.py")):
            raise ValueError(f"{directory}: missing cog module")
        cogs.append(directory.name)

    if not cogs:
        raise ValueError("No cogs found")

    for path in ROOT.rglob("*.py"):
        if any(part.startswith(".") for part in path.relative_to(ROOT).parts):
            continue
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    print(f"Validated {len(cogs)} cog(s): {', '.join(cogs)}")


if __name__ == "__main__":
    main()
