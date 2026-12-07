#!/usr/bin/env python3
"""Zero-dependency schema-driven validator for all journal presets and base families."""

from __future__ import annotations

import math
import re
import sys
from typing import Any

from resolve_preset import (
    FAMILIES_DIR,
    REPO_ROOT,
    _configure_utf8_stdio,
    iter_preset_files,
    load_json,
    resolve_file,
)

SCHEMA_PATH = REPO_ROOT / "schema" / "journal.schema.json"


def _is_int(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _is_number(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def _matches_type(value: Any, expected_type: str) -> bool:
    if expected_type == "object":
        return isinstance(value, dict)
    if expected_type == "array":
        return isinstance(value, list)
    if expected_type == "string":
        return isinstance(value, str)
    if expected_type == "boolean":
        return isinstance(value, bool)
    if expected_type == "integer":
        return _is_int(value)
    if expected_type == "number":
        return _is_number(value)
    if expected_type == "null":
        return value is None
    return False


def _in_enum(value: Any, allowed: list[Any]) -> bool:
    for option in allowed:
        if isinstance(value, bool) != isinstance(option, bool):
            continue
        if value == option:
            return True
    return False


def load_schema() -> dict[str, Any]:
    return load_json(SCHEMA_PATH)


def validate_against_schema(
    value: Any,
    schema: dict[str, Any],
    rel_path: str,
    field_path: str = "",
    *,
    check_required: bool = True,
) -> list[str]:
    """Recursively validate a JSON value against a JSON Schema subset using stdlib only."""
    errors: list[str] = []
    loc = field_path or "<root>"

    expected_type = schema.get("type")
    if expected_type is not None:
        allowed_types = expected_type if isinstance(expected_type, list) else [expected_type]
        if not any(_matches_type(value, t) for t in allowed_types):
            errors.append(
                f"{rel_path}: {loc} expected type '{expected_type}', got {type(value).__name__} ({value!r})"
            )
            return errors

    if "enum" in schema and not _in_enum(value, schema["enum"]):
        errors.append(f"{rel_path}: {loc} value {value!r} not in allowed enum {schema['enum']}")

    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            errors.append(f"{rel_path}: {loc} must have length >= {schema['minLength']}")
        if "pattern" in schema and re.search(schema["pattern"], value) is None:
            errors.append(f"{rel_path}: {loc} value {value!r} does not match pattern {schema['pattern']!r}")

    if _is_number(value):
        if "minimum" in schema and value < schema["minimum"]:
            errors.append(f"{rel_path}: {loc} value {value} is below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            errors.append(f"{rel_path}: {loc} value {value} exceeds maximum {schema['maximum']}")

    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            errors.append(f"{rel_path}: {loc} must have at least {schema['minItems']} item(s)")
        item_schema = schema.get("items")
        if isinstance(item_schema, dict):
            for idx, item in enumerate(value):
                item_path = f"{field_path}[{idx}]" if field_path else f"[{idx}]"
                errors.extend(
                    validate_against_schema(
                        item,
                        item_schema,
                        rel_path,
                        item_path,
                        check_required=check_required,
                    )
                )

    if isinstance(value, dict):
        if check_required:
            for req in schema.get("required", []):
                if req not in value:
                    req_path = f"{field_path}.{req}" if field_path else req
                    errors.append(f"{rel_path}: missing required field '{req_path}'")

        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            for key in value:
                if key not in props:
                    extra_path = f"{field_path}.{key}" if field_path else key
                    errors.append(f"{rel_path}: unexpected property '{extra_path}'")

        for key, prop_schema in props.items():
            if key in value and isinstance(prop_schema, dict):
                child_path = f"{field_path}.{key}" if field_path else key
                errors.extend(
                    validate_against_schema(
                        value[key],
                        prop_schema,
                        rel_path,
                        child_path,
                        check_required=check_required,
                    )
                )

    return errors


def _validate_layout_semantics(data: dict[str, Any], rel_path: str) -> list[str]:
    errors: list[str] = []
    layout = data.get("layout")
    if isinstance(layout, dict):
        single = layout.get("single_column_width_mm")
        double = layout.get("double_column_width_mm")
        if _is_number(single) and _is_number(double) and double < single:
            errors.append(
                f"{rel_path}: layout.double_column_width_mm ({double}) must be >= "
                f"layout.single_column_width_mm ({single})"
            )
    return errors


def validate_family(
    raw: dict[str, Any],
    family_stem: str,
    rel_path: str,
    schema: dict[str, Any] | None = None,
) -> list[str]:
    """Validate a base family JSON file against the schema without requiring child-only fields."""
    errors: list[str] = []
    if not isinstance(raw, dict):
        return [f"{rel_path}: family preset must be a JSON object"]

    active_schema = schema if schema is not None else load_schema()

    family_id = raw.get("_family_id")
    if not isinstance(family_id, str) or not re.match(r"^[a-z0-9][a-z0-9-]*$", family_id):
        errors.append(f"{rel_path}: missing or invalid '_family_id'")
    elif family_id != family_stem:
        errors.append(f"{rel_path}: _family_id '{family_id}' does not match filename stem '{family_stem}'")

    if "_description" in raw and (not isinstance(raw["_description"], str) or not raw["_description"].strip()):
        errors.append(f"{rel_path}: '_description' must be a non-empty string")

    body = {k: v for k, v in raw.items() if k not in ("_family_id", "_description")}
    errors.extend(validate_against_schema(body, active_schema, rel_path, check_required=False))
    errors.extend(_validate_layout_semantics(body, rel_path))
    return errors


def validate_preset(
    data: dict[str, Any],
    rel_path: str,
    schema: dict[str, Any] | None = None,
) -> list[str]:
    """Validate a single resolved preset against journal.schema.json and semantic rules."""
    if not isinstance(data, dict):
        return [f"{rel_path}: preset must be a JSON object"]

    active_schema = schema if schema is not None else load_schema()
    clean = {k: v for k, v in data.items() if k != "_source_file"}

    errors = validate_against_schema(clean, active_schema, rel_path, check_required=True)
    errors.extend(_validate_layout_semantics(clean, rel_path))
    return errors


def validate_all() -> tuple[int, list[str]]:
    errors: list[str] = []

    # Load schema file itself
    try:
        schema = load_schema()
    except Exception as exc:
        return 0, [f"schema/journal.schema.json invalid JSON: {exc}"]

    # Validate base family JSON files against schema (partial / non-required mode)
    for fam in sorted(FAMILIES_DIR.glob("*.json")):
        rel_fam = fam.relative_to(REPO_ROOT).as_posix()
        try:
            raw_fam = load_json(fam)
        except Exception as exc:
            errors.append(f"{rel_fam}: invalid JSON: {exc}")
            continue
        errors.extend(validate_family(raw_fam, fam.stem, rel_fam, schema=schema))

    seen_ids: dict[str, str] = {}
    seen_short_names: dict[str, str] = {}
    seen_aliases: dict[str, str] = {}

    files = iter_preset_files()
    for path in files:
        rel = path.relative_to(REPO_ROOT).as_posix()
        try:
            resolved = resolve_file(path)
        except Exception as exc:
            errors.append(f"{rel}: failed to resolve: {exc}")
            continue

        pid = resolved.get("id")
        if isinstance(pid, str):
            pid_key = pid.lower()
            if pid_key in seen_ids:
                errors.append(f"{rel}: duplicate id '{pid}' (already defined in {seen_ids[pid_key]})")
            else:
                seen_ids[pid_key] = rel
        if path.stem != pid:
            errors.append(f"{rel}: filename stem '{path.stem}' does not match id '{pid}'")

        short_name = resolved.get("short_name")
        if isinstance(short_name, str) and short_name.strip():
            sn_key = short_name.strip().lower()
            if sn_key in seen_short_names:
                errors.append(
                    f"{rel}: duplicate short_name '{short_name}' (already defined in {seen_short_names[sn_key]})"
                )
            else:
                seen_short_names[sn_key] = rel

        aliases = resolved.get("aliases")
        if isinstance(aliases, list):
            local_aliases: set[str] = set()
            for alias in aliases:
                if not isinstance(alias, str) or not alias.strip():
                    continue
                al_key = alias.strip().lower()
                if al_key in local_aliases:
                    errors.append(f"{rel}: duplicate alias '{alias}' within preset")
                else:
                    local_aliases.add(al_key)
                if al_key in seen_aliases:
                    errors.append(
                        f"{rel}: duplicate alias '{alias}' (already defined in {seen_aliases[al_key]})"
                    )
                else:
                    seen_aliases[al_key] = rel

        errors.extend(validate_preset(resolved, rel, schema=schema))

    return len(files), errors


def main() -> int:
    _configure_utf8_stdio()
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
