"""Load editable EcoSphere learning content from UTF-8 JSON files."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

CONTENT_DIR = Path(__file__).resolve().parent / "content"


class ContentFileError(RuntimeError):
    """Raised when an educational content file is missing or invalid."""


def load_content(filename: str) -> dict[str, Any]:
    """Read a content JSON file each time it is requested (no stale cache)."""
    path = CONTENT_DIR / filename
    try:
        with path.open("r", encoding="utf-8") as content_file:
            data = json.load(content_file)
    except FileNotFoundError as exc:
        raise ContentFileError(
            f"Required content file was not found: {path}. Restore it from the content folder."
        ) from exc
    except json.JSONDecodeError as exc:
        raise ContentFileError(
            f"The file {path.name} contains invalid JSON at line {exc.lineno}, column {exc.colno}: {exc.msg}"
        ) from exc
    if not isinstance(data, dict):
        raise ContentFileError(f"The top level of {path.name} must be a JSON object.")
    return data


def load_ecosystem_story() -> dict[str, Any]:
    return load_content("ecosystem_story.json")


def load_event_templates() -> dict[str, str]:
    return load_content("event_templates.json")


def load_knowledge_check() -> dict[str, Any]:
    return load_content("knowledge_check.json")


def render_template(templates: dict[str, str], key: str, **values: Any) -> str:
    """Format one named event template and report editable-content mistakes clearly."""
    try:
        template = templates[key]
        return template.format(**values)
    except KeyError as exc:
        raise ContentFileError(
            f"Missing event template or placeholder {exc!s} in event_templates.json (key: {key})."
        ) from exc
    except (AttributeError, ValueError) as exc:
        raise ContentFileError(f"Invalid event template for '{key}': {exc}") from exc
