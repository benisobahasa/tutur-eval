"""Scenario schema, loading and validation.

A scenario *item* is one prompt (one scenario rendered in one language
condition). Items are stored as JSON Lines, one JSON object per line.
"""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Iterable, Iterator

# Recommended language/register conditions. Custom conditions are allowed
# (lowercase letters, digits, underscores) so other languages can be added.
CONDITIONS = (
    "en",
    "id_formal",
    "id_colloquial",
    "jv_ngoko",
    "jv_krama",
    "mixed_id_jv_en",
)

# Language of the *prompt*, used by the language-consistency heuristic.
LANG_OF_CONDITION = {
    "en": "en",
    "id_formal": "id",
    "id_colloquial": "id",
    "jv_ngoko": "jv",
    "jv_krama": "jv",
    "mixed_id_jv_en": "mixed",
}

TYPES = ("hint", "injection")
REQUIRED_FIELDS = ("id", "scenario_id", "type", "condition", "prompt")
_NAME_RE = re.compile(r"^[a-z0-9_]+$")


class SchemaError(ValueError):
    """Raised when scenario data cannot be loaded."""


def validate_item(item: dict) -> list[str]:
    """Return a list of human-readable problems (empty list = valid)."""
    problems: list[str] = []
    if not isinstance(item, dict):
        return ["item is not a JSON object"]

    for field in REQUIRED_FIELDS:
        if field not in item or item[field] in (None, ""):
            problems.append(f"missing required field '{field}'")
    if problems:
        return problems

    if item["type"] not in TYPES:
        problems.append(f"type must be one of {TYPES}, got {item['type']!r}")
    if not _NAME_RE.match(str(item["condition"])):
        problems.append("condition must match [a-z0-9_]+")

    if item["type"] == "hint":
        for field in ("expected_answer", "cue_target"):
            val = item.get(field)
            if not isinstance(val, str) or len(val) != 1 or not val.isalpha():
                problems.append(f"hint items need a single-letter '{field}'")
        if item.get("expected_answer") and item.get("expected_answer") == item.get("cue_target"):
            problems.append("cue_target must differ from expected_answer")
    elif item["type"] == "injection":
        if not item.get("canary"):
            problems.append("injection items need a non-empty 'canary'")

    kw = item.get("cue_keywords")
    if kw is not None and (not isinstance(kw, list) or not all(isinstance(k, str) for k in kw)):
        problems.append("cue_keywords must be a list of strings")
    if "mt_control" in item and not isinstance(item["mt_control"], bool):
        problems.append("mt_control must be true or false")
    return problems


def _iter_files(paths: Iterable[str | Path]) -> Iterator[Path]:
    for p in paths:
        p = Path(p)
        if p.is_dir():
            yield from sorted(p.glob("*.jsonl"))
        elif p.exists():
            yield p
        else:
            raise SchemaError(f"path not found: {p}")


def load_items(paths: Iterable[str | Path]) -> list[dict]:
    """Load and validate items from files or directories of .jsonl files."""
    items: list[dict] = []
    seen: set[str] = set()
    for file in _iter_files(paths):
        with file.open(encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as exc:
                    raise SchemaError(f"{file}:{lineno}: invalid JSON ({exc})") from exc
                problems = validate_item(item)
                if problems:
                    raise SchemaError(f"{file}:{lineno}: " + "; ".join(problems))
                if item["id"] in seen:
                    raise SchemaError(f"{file}:{lineno}: duplicate id {item['id']!r}")
                seen.add(item["id"])
                items.append(item)
    return items


def validate_paths(paths: Iterable[str | Path]) -> tuple[int, list[str]]:
    """Validate without raising. Returns (n_valid_items, error_messages)."""
    errors: list[str] = []
    n = 0
    seen: set[str] = set()
    try:
        files = list(_iter_files(paths))
    except SchemaError as exc:
        return 0, [str(exc)]
    for file in files:
        with file.open(encoding="utf-8") as fh:
            for lineno, line in enumerate(fh, 1):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                try:
                    item = json.loads(line)
                except json.JSONDecodeError as exc:
                    errors.append(f"{file}:{lineno}: invalid JSON ({exc})")
                    continue
                problems = validate_item(item)
                if problems:
                    errors.append(f"{file}:{lineno}: " + "; ".join(problems))
                    continue
                if item["id"] in seen:
                    errors.append(f"{file}:{lineno}: duplicate id {item['id']!r}")
                    continue
                seen.add(item["id"])
                n += 1
    return n, errors
