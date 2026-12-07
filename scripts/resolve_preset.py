#!/usr/bin/env python3
"""Zero-dependency resolver for journal-presets.

Usage:
  python3 scripts/resolve_preset.py list [--domain control] [--lang en] [--json]
  python3 scripts/resolve_preset.py get ieee-tro [--section table] [--format json|markdown]
"""

from __future__ import annotations

import argparse
import copy
import json
import sys
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PRESETS_DIR = REPO_ROOT / "presets"
FAMILIES_DIR = PRESETS_DIR / "_families"


ADDITIVE_LIST_KEYS = frozenset({"pitfalls"})


def _strip_internal(obj: Any) -> Any:
    """Recursively strip underscore-prefixed internal keys from dicts."""
    if isinstance(obj, dict):
        return {k: _strip_internal(v) for k, v in obj.items() if not k.startswith("_")}
    if isinstance(obj, list):
        return [_strip_internal(item) for item in obj]
    return copy.deepcopy(obj)


def _merge_unique_list(primary: list[Any], secondary: list[Any]) -> list[Any]:
    """Concatenate two lists preserving order and removing exact duplicates."""
    merged: list[Any] = []
    for item in (*primary, *secondary):
        if item not in merged:
            merged.append(copy.deepcopy(item))
    return merged


def deep_merge(base: dict[str, Any], override: dict[str, Any]) -> dict[str, Any]:
    """Recursively merge override onto base.

    Dicts merge recursively, additive list keys (pitfalls) keep child specifics first
    followed by unique base entries, and other lists/scalars replace.
    """
    merged = _strip_internal(base)
    for key, value in override.items():
        if key.startswith("_"):
            continue
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        elif (
            key in ADDITIVE_LIST_KEYS
            and isinstance(value, list)
            and isinstance(merged.get(key), list)
        ):
            merged[key] = _merge_unique_list(_strip_internal(value), merged[key])
        else:
            merged[key] = _strip_internal(value)
    return merged


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as f:
        return json.load(f)


def load_family(family_id: str) -> dict[str, Any]:
    family_path = FAMILIES_DIR / f"{family_id}.json"
    if not family_path.exists():
        raise FileNotFoundError(f"Base family '{family_id}' not found at {family_path}")
    return _strip_internal(load_json(family_path))


def iter_preset_files() -> list[Path]:
    files: list[Path] = []
    for path in sorted(PRESETS_DIR.rglob("*.json")):
        if "_families" in path.parts:
            continue
        files.append(path)
    return files


def resolve_file(path: Path) -> dict[str, Any]:
    raw = load_json(path)
    extends = raw.get("extends")
    if extends:
        base = load_family(extends)
        resolved = deep_merge(base, raw)
    else:
        resolved = _strip_internal(raw)
    resolved["_source_file"] = str(path.relative_to(REPO_ROOT).as_posix())
    return resolved


def load_all_presets() -> list[dict[str, Any]]:
    return [resolve_file(p) for p in iter_preset_files()]


def find_preset(query: str, presets: list[dict[str, Any]] | None = None) -> dict[str, Any]:
    all_presets = presets if presets is not None else load_all_presets()
    q = query.strip().lower()
    if not q:
        raise KeyError(f"No preset found matching empty query '{query}'. Run 'list' to see available IDs.")

    # 1. Exact id match
    for p in all_presets:
        if p["id"].lower() == q:
            return p

    # 2. Exact short_name, name, name_zh, or alias match
    for p in all_presets:
        candidates = [p.get("short_name", ""), p.get("name", ""), p.get("name_zh", "")] + p.get("aliases", [])
        if any(c.strip().lower() == q for c in candidates if c):
            return p

    # 3. Substring match on individual searchable fields (avoiding synthetic join delimiters)
    matches = []
    for p in all_presets:
        fields = [
            p["id"],
            p.get("short_name", ""),
            p.get("name", ""),
            p.get("name_zh", ""),
            *p.get("aliases", []),
        ]
        if any(q in field.lower() for field in fields if field):
            matches.append(p)

    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        ids = ", ".join(m["id"] for m in matches)
        raise ValueError(f"Ambiguous query '{query}'. Matching preset IDs: {ids}")

    raise KeyError(f"No preset found matching '{query}'. Run 'list' to see available IDs.")


def format_markdown(preset: dict[str, Any]) -> str:
    meta = preset["meta"]
    layout = preset["layout"]
    eq = preset["equation"]
    tab = preset["table"]
    fig = preset["figure"]
    cit = preset["citation"]

    lines = [
        f"# {preset['short_name']} — {preset['name']}",
        "",
        f"- **ID**: `{preset['id']}` | **领域**: {', '.join(preset['domain'])} | **出版商**: {preset['publisher']} | **审稿制**: {meta.get('review_model', '')}",
        f"- **页数/篇幅**: {meta.get('page_limit', 'N/A')}",
        f"- **LaTeX 模板类**: `{meta.get('latex_class', 'N/A')}`",
        f"- **官网**: {meta.get('official_url', '')}",
        "",
        "## 版面与字体（Layout）",
        f"- 纸型: `{layout['paper_size']}` | 栏数: {layout['columns']} 栏（初稿建议 {layout.get('draft_columns', layout['columns'])} 栏）",
        f"- 物理图宽: 单栏 `{layout['single_column_width_mm']} mm` / 通栏 `{layout['double_column_width_mm']} mm`",
        f"- 正文字体: {layout['body_font_en']}" + (f" + {layout['body_font_zh']}" if layout.get("body_font_zh") else "") + f" ({layout['body_font_size_pt']} pt)",
        "",
        "## 公式规范（eq2word）",
        f"- 字体字号: {eq['font_en']}" + (f" + {eq['font_zh']}" if eq.get("font_zh") else "") + f" ({eq['font_size_pt']} pt)",
        f"- 编号与正引: `{eq['numbering_style']}` / `{eq['inline_ref_style']}`",
        "",
        "## 表格规范（tab2word）",
        f"- 风格与线宽: `{tab['style']}` (顶/底 `{tab['top_bottom_rule_pt']} pt`, 栏目线 `{tab['mid_rule_pt']} pt`)",
        f"- 表内字号: {tab['font_size_pt']} pt | 表题位置: {tab['caption_position']} | 双语表题: {'是' if tab.get('bilingual_caption') else '否'}",
        f"- 表题格式: `{tab['caption_format']}`",
        "",
        "## 插图规范（pubfig）",
        f"- 推荐字体: {', '.join(fig['recommended_fonts'])} (最小 `{fig['min_font_size_pt']} pt`)",
        f"- 分辨率与格式: 位图 ≥ `{fig['min_dpi_raster']} DPI` / 线条 ≥ `{fig.get('min_dpi_lineart', 600)} DPI` | 矢量 `{', '.join(fig['vector_formats'])}`",
        f"- 图题格式: `{fig['caption_format']}` | 双语图题: {'是' if fig.get('bilingual_caption') else '否'}",
        "",
        "## 参考文献（cite-guard）",
        f"- 标准: `{cit['style_name']}` | 正文格式: `{cit['in_text_format']}` | 排序: `{cit['order']}`",
        f"- CSL / BST: `{cit.get('csl', '')}` / `{cit.get('bst', '')}` | DOI 必填: {'是' if cit.get('doi_required') else '否'}",
        "",
        "## 高频退修与格式避坑（Pitfalls）",
    ]
    for idx, pit in enumerate(preset.get("pitfalls", []), 1):
        lines.append(f"{idx}. {pit}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Resolve and inspect journal formatting presets.")
    sub = parser.add_subparsers(dest="command", required=True)

    p_list = sub.add_parser("list", help="List available presets")
    p_list.add_argument("--domain", choices=["control", "robotics", "aerospace", "general"])
    p_list.add_argument("--lang", choices=["en", "zh", "zh-en"])
    p_list.add_argument("--json", action="store_true", dest="as_json")

    p_get = sub.add_parser("get", help="Resolve a single preset by ID, short name, or alias")
    p_get.add_argument("query", help="Preset id, short_name, or alias (e.g. ieee-tro, JGCD, 航空学报)")
    p_get.add_argument(
        "--section",
        choices=["meta", "layout", "equation", "table", "figure", "citation", "pitfalls"],
        help="Return only a specific section",
    )
    p_get.add_argument("--format", choices=["json", "markdown"], default="json")

    args = parser.parse_args(argv)

    if args.command == "list":
        presets = load_all_presets()
        if args.domain:
            presets = [p for p in presets if args.domain in p.get("domain", [])]
        if args.lang:
            presets = [p for p in presets if p.get("language") == args.lang]
        if args.as_json:
            summary = [
                {
                    "id": p["id"],
                    "short_name": p["short_name"],
                    "name": p["name"],
                    "domain": p["domain"],
                    "language": p["language"],
                    "publisher": p["publisher"],
                }
                for p in presets
            ]
            print(json.dumps(summary, ensure_ascii=False, indent=2))
        else:
            print(f"{'ID':<20} {'Short Name':<18} {'Domain':<24} {'Lang':<6} {'Publisher'}")
            print("-" * 92)
            for p in presets:
                dom = ",".join(p["domain"])
                print(f"{p['id']:<20} {p['short_name']:<18} {dom:<24} {p['language']:<6} {p['publisher']}")
        return 0

    if args.command == "get":
        try:
            preset = find_preset(args.query)
        except (KeyError, ValueError) as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1

        if args.section:
            print(json.dumps(preset[args.section], ensure_ascii=False, indent=2))
            return 0

        if args.format == "markdown":
            print(format_markdown(preset))
        else:
            clean = {k: v for k, v in preset.items() if not k.startswith("_")}
            print(json.dumps(clean, ensure_ascii=False, indent=2))
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
