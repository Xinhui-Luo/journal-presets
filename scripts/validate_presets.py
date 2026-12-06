#!/usr/bin/env python3
"""Zero-dependency validator for all journal presets against schema/journal.schema.json."""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path
from typing import Any

from resolve_preset import FAMILIES_DIR, REPO_ROOT, iter_preset_files, load_json, resolve_file

SCHEMA_PATH = REPO_ROOT / "schema" / "journal.schema.json"

REQUIRED_TOP = [
    "id",
    "name",
    "short_name",
    "domain",
    "language",
    "publisher",
    "meta",
    "layout",
    "equation",
    "table",
    "figure",
    "citation",
    "pitfalls",
]

VALID_DOMAINS = {"control", "robotics", "aerospace", "general"}
VALID_LANGUAGES = {"en", "zh", "zh-en"}
VALID_REVIEW_MODELS = {"single-blind", "double-blind", "open", "varies"}
VALID_PAPER_SIZES = {"Letter", "A4", "Letter/A4"}
VALID_TABLE_STYLES = {"three-line", "booktabs", "ieee-three-line", "custom"}
VALID_ORDERS = {"citation-order", "alphabetical"}


def validate_preset(data: dict[str, Any], rel_path: str) -> list[str]:
    errors: list[str] = []

    for field in REQUIRED_TOP:
        if field not in data:
            errors.append(f"{rel_path}: missing required top-level field '{field}'")

    if errors:
        return errors

    if not re.match(r"^[a-z0-9][a-z0-9-]*$", str(data["id"])):
        errors.append(f"{rel_path}: invalid id '{data['id']}'")

    if not isinstance(data["domain"], list) or not data["domain"]:
        errors.append(f"{rel_path}: 'domain' must be a non-empty list")
    else:
        for d in data["domain"]:
            if d not in VALID_DOMAINS:
                errors.append(f"{rel_path}: invalid domain '{d}'")

    if data["language"] not in VALID_LANGUAGES:
        errors.append(f"{rel_path}: invalid language '{data['language']}'")

    meta = data["meta"]
    if meta.get("review_model") not in VALID_REVIEW_MODELS:
        errors.append(f"{rel_path}: invalid meta.review_model '{meta.get('review_model')}'")
    if not str(meta.get("official_url", "")).startswith(("http://", "https://")):
        errors.append(f"{rel_path}: meta.official_url must start with http(s)://")

    layout = data["layout"]
    if layout.get("paper_size") not in VALID_PAPER_SIZES:
        errors.append(f"{rel_path}: invalid layout.paper_size '{layout.get('paper_size')}'")
    if layout.get("columns") not in (1, 2):
        errors.append(f"{rel_path}: layout.columns must be 1 or 2")
    for k in ("single_column_width_mm", "double_column_width_mm", "body_font_size_pt"):
        if not isinstance(layout.get(k), (int, float)):
            errors.append(f"{rel_path}: layout.{k} must be numeric")

    eq = data["equation"]
    for k in ("font_en", "numbering_style", "inline_ref_style"):
        if not eq.get(k):
            errors.append(f"{rel_path}: equation.{k} is required")
    if not isinstance(eq.get("font_size_pt"), (int, float)):
        errors.append(f"{rel_path}: equation.font_size_pt must be numeric")

    tab = data["table"]
    if tab.get("style") not in VALID_TABLE_STYLES:
        errors.append(f"{rel_path}: invalid table.style '{tab.get('style')}'")
    if tab.get("caption_position") not in ("top", "bottom"):
        errors.append(f"{rel_path}: invalid table.caption_position '{tab.get('caption_position')}'")
    for k in ("top_bottom_rule_pt", "mid_rule_pt", "font_size_pt"):
        if not isinstance(tab.get(k), (int, float)):
            errors.append(f"{rel_path}: table.{k} must be numeric")

    fig = data["figure"]
    if not isinstance(fig.get("recommended_fonts"), list) or not fig["recommended_fonts"]:
        errors.append(f"{rel_path}: figure.recommended_fonts must be a non-empty list")
    if not isinstance(fig.get("vector_formats"), list) or not fig["vector_formats"]:
        errors.append(f"{rel_path}: figure.vector_formats must be a non-empty list")
    if fig.get("caption_position") not in ("top", "bottom"):
        errors.append(f"{rel_path}: invalid figure.caption_position '{fig.get('caption_position')}'")

    cit = data["citation"]
    if cit.get("order") not in VALID_ORDERS:
        errors.append(f"{rel_path}: invalid citation.order '{cit.get('order')}'")
    for k in ("style_name", "in_text_format"):
        if not cit.get(k):
            errors.append(f"{rel_path}: citation.{k} is required")

    if not isinstance(data["pitfalls"], list) or not data["pitfalls"]:
        errors.append(f"{rel_path}: pitfalls must be a non-empty list")

    return errors


def validate_all() -> tuple[int, list[str]]:
    errors: list[str] = []

    # Check schema file itself is valid JSON
    try:
        load_json(SCHEMA_PATH)
    except Exception as exc:
        errors.append(f"schema/journal.schema.json invalid JSON: {exc}")

    # Check family JSON files parse cleanly
    for fam in sorted(FAMILIES_DIR.glob("*.json")):
        try:
            load_json(fam)
        except Exception as exc:
            errors.append(f"{fam.relative_to(REPO_ROOT)}: invalid JSON: {exc}")

    seen_ids: dict[str, str] = {}
    files = iter_preset_files()
    for path in files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        try:
            resolved = resolve_file(path)
        except Exception as exc:
            errors.append(f"{rel}: failed to resolve: {exc}")
            continue

        pid = resolved.get("id")
        if pid in seen_ids:
            errors.append(f"{rel}: duplicate id '{pid}' (already defined in {seen_ids[pid]})")
        elif isinstance(pid, str):
            seen_ids[pid] = rel

        # Ensure filename stem matches id
        if path.stem != pid:
            errors.append(f"{rel}: filename stem '{path.stem}' does not match id '{pid}'")

        errors.extend(validate_preset(resolved, rel))

    return len(files), errors


def main() -> int:
    count, errors = validate_all()
    if errors:
        print(f"[FAIL] Validated {count} presets with {len(errors)} error(s):", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"[PASS] All {count} journal presets validated cleanly against schema.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
