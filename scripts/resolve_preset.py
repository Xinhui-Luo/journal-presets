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
import unicodedata
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
PRESETS_DIR = REPO_ROOT / "presets"
FAMILIES_DIR = PRESETS_DIR / "_families"


ADDITIVE_LIST_KEYS = frozenset({"pitfalls"})


def _configure_utf8_stdio() -> None:
    """Reconfigure stdout/stderr to UTF-8 on Windows consoles when supported."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8")
            except Exception:
                pass


def _display_width(text: str) -> int:
    """Compute terminal display width accounting for East Asian wide characters."""
    width = 0
    for ch in text:
        if unicodedata.combining(ch):
            continue
        width += 2 if unicodedata.east_asian_width(ch) in ("W", "F") else 1
    return width


def _pad_display(text: str, width: int) -> str:
    """Right-pad text with spaces to the requested terminal display width."""
    return text + (" " * max(0, width - _display_width(text)))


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
    if (
        not isinstance(family_id, str)
        or not family_id
        or "/" in family_id
        or "\\" in family_id
        or ".." in family_id
    ):
        raise ValueError(
            f"Invalid family id '{family_id}': path separators and '..' traversal are not allowed"
        )
    families_root = FAMILIES_DIR.resolve()
    family_path = (families_root / f"{family_id}.json").resolve()
    if family_path.parent != families_root:
        raise ValueError(
            f"Invalid family id '{family_id}': resolved path escapes families directory"
        )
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


def _format_meta_lines(preset: dict[str, Any]) -> list[str]:
    meta = preset["meta"]
    lines = [
        f"- **ID**: `{preset['id']}` | **领域**: {', '.join(preset['domain'])} | **出版商**: {preset['publisher']} | **审稿制**: {meta.get('review_model', '')}",
    ]
    if meta.get("issn"):
        lines.append(f"- **ISSN**: `{meta['issn']}`")
    lines.extend([
        f"- **页数/篇幅**: {meta.get('page_limit', 'N/A')}",
        f"- **LaTeX 模板类**: `{meta.get('latex_class', 'N/A')}`",
        f"- **官网**: {meta.get('official_url', '')}",
    ])
    template_links = meta.get("template_links") or {}
    link_specs = (
        ("latex", "LaTeX"),
        ("word", "Word"),
        ("overleaf", "Overleaf"),
        ("author_guide", "Author Guide"),
    )
    rendered_links = [
        f"[{label}]({template_links[key]})"
        for key, label in link_specs
        if template_links.get(key)
    ]
    if rendered_links:
        lines.append(f"- **模板链接**: {' | '.join(rendered_links)}")
    return lines


def _format_layout_lines(preset: dict[str, Any]) -> list[str]:
    layout = preset["layout"]
    return [
        "## 版面与字体（Layout）",
        f"- 纸型: `{layout['paper_size']}` | 栏数: {layout['columns']} 栏（初稿建议 {layout.get('draft_columns', layout['columns'])} 栏）",
        f"- 物理图宽: 单栏 `{layout['single_column_width_mm']} mm` / 通栏 `{layout['double_column_width_mm']} mm`",
        f"- 正文字体: {layout['body_font_en']}"
        + (f" + {layout['body_font_zh']}" if layout.get("body_font_zh") else "")
        + f" ({layout['body_font_size_pt']} pt)",
    ]


def _format_equation_lines(preset: dict[str, Any]) -> list[str]:
    eq = preset["equation"]
    lines = [
        "## 公式规范（eq2word）",
        f"- 字体字号: {eq['font_en']}"
        + (f" + {eq['font_zh']}" if eq.get("font_zh") else "")
        + f" ({eq['font_size_pt']} pt)",
        f"- 编号与正引: `{eq['numbering_style']}` / `{eq['inline_ref_style']}`",
    ]
    if eq.get("notes"):
        lines.append(f"- 备注: {eq['notes']}")
    return lines


def _format_table_lines(preset: dict[str, Any]) -> list[str]:
    tab = preset["table"]
    font_parts = [p for p in (tab.get("font_en"), tab.get("font_zh")) if p]
    font_label = (
        f"{' + '.join(font_parts)} ({tab['font_size_pt']} pt)"
        if font_parts
        else f"{tab['font_size_pt']} pt"
    )
    meta_bits = [
        f"表内字体字号: {font_label}",
        f"表题位置: {tab['caption_position']}",
        f"双语表题: {'是' if tab.get('bilingual_caption') else '否'}",
    ]
    if "header_bold" in tab:
        meta_bits.append(f"表头加粗: {'是' if tab['header_bold'] else '否'}")
    lines = [
        "## 表格规范（tab2word）",
        f"- 风格与线宽: `{tab['style']}` (顶/底 `{tab['top_bottom_rule_pt']} pt`, 栏目线 `{tab['mid_rule_pt']} pt`)",
        f"- {' | '.join(meta_bits)}",
        f"- 表题格式: `{tab['caption_format']}`",
    ]
    if tab.get("notes"):
        lines.append(f"- 备注: {tab['notes']}")
    return lines


def _format_figure_lines(preset: dict[str, Any]) -> list[str]:
    fig = preset["figure"]
    lines = [
        "## 插图规范 — pubfig（规划中）",
        f"- 推荐字体: {', '.join(fig['recommended_fonts'])} (最小 `{fig['min_font_size_pt']} pt`)",
        f"- 分辨率与格式: 位图 ≥ `{fig['min_dpi_raster']} DPI` / 线条 ≥ `{fig.get('min_dpi_lineart', 600)} DPI` | 矢量 `{', '.join(fig['vector_formats'])}`",
        f"- 图题位置: `{fig['caption_position']}` | 图题格式: `{fig['caption_format']}` | 双语图题: {'是' if fig.get('bilingual_caption') else '否'}",
    ]
    if fig.get("color_policy"):
        lines.append(f"- 配色政策: {fig['color_policy']}")
    if fig.get("notes"):
        lines.append(f"- 备注: {fig['notes']}")
    return lines


def _format_citation_lines(preset: dict[str, Any]) -> list[str]:
    cit = preset["citation"]
    line1_parts = [f"标准: `{cit['style_name']}`"]
    if cit.get("style"):
        line1_parts.append(f"风格标识: `{cit['style']}`")
    line1_parts.extend([
        f"正文格式: `{cit['in_text_format']}`",
        f"排序: `{cit['order']}`",
    ])
    line2_parts = [
        f"CSL / BST: `{cit.get('csl', '')}` / `{cit.get('bst', '')}`",
        f"DOI 必填: {'是' if cit.get('doi_required') else '否'}",
    ]
    if "bilingual_references" in cit:
        line2_parts.append(
            f"双语参考文献: {'是' if cit['bilingual_references'] else '否'}"
        )
    return [
        "## 参考文献（cite-guard）",
        f"- {' | '.join(line1_parts)}",
        f"- {' | '.join(line2_parts)}",
    ]


def _format_pitfalls_lines(preset: dict[str, Any]) -> list[str]:
    lines = ["## 高频退修与格式避坑（Pitfalls）"]
    for idx, pit in enumerate(preset.get("pitfalls", []), 1):
        lines.append(f"{idx}. {pit}")
    return lines


_SECTION_FORMATTERS = {
    "meta": lambda p: ["## 期刊元信息（Meta）", *_format_meta_lines(p)],
    "layout": _format_layout_lines,
    "equation": _format_equation_lines,
    "table": _format_table_lines,
    "figure": _format_figure_lines,
    "citation": _format_citation_lines,
    "pitfalls": _format_pitfalls_lines,
}


def format_section_markdown(preset: dict[str, Any], section: str) -> str:
    formatter = _SECTION_FORMATTERS.get(section)
    if formatter is None:
        raise ValueError(f"Unknown section '{section}'")
    return "\n".join([
        f"# {preset['short_name']} — {preset['name']}",
        "",
        *formatter(preset),
    ])


def format_markdown(preset: dict[str, Any]) -> str:
    blocks = [
        [f"# {preset['short_name']} — {preset['name']}"],
        _format_meta_lines(preset),
        _format_layout_lines(preset),
        _format_equation_lines(preset),
        _format_table_lines(preset),
        _format_figure_lines(preset),
        _format_citation_lines(preset),
        _format_pitfalls_lines(preset),
    ]
    return "\n\n".join("\n".join(block) for block in blocks)


def main(argv: list[str] | None = None) -> int:
    _configure_utf8_stdio()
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
            id_w = max([20, *(_display_width(p["id"]) for p in presets)])
            sn_w = max([20, *(_display_width(p["short_name"]) for p in presets)])
            dom_w = max([36, *(_display_width(",".join(p["domain"])) for p in presets)])
            lang_w = max([6, *(_display_width(p["language"]) for p in presets)])
            header = (
                f"{_pad_display('ID', id_w)} "
                f"{_pad_display('Short Name', sn_w)} "
                f"{_pad_display('Domain', dom_w)} "
                f"{_pad_display('Lang', lang_w)} "
                f"Publisher"
            )
            print(header)
            print("-" * max(100, _display_width(header) + 12))
            for p in presets:
                dom = ",".join(p["domain"])
                print(
                    f"{_pad_display(p['id'], id_w)} "
                    f"{_pad_display(p['short_name'], sn_w)} "
                    f"{_pad_display(dom, dom_w)} "
                    f"{_pad_display(p['language'], lang_w)} "
                    f"{p['publisher']}"
                )
        return 0

    if args.command == "get":
        try:
            preset = find_preset(args.query)
        except (KeyError, ValueError) as exc:
            print(f"[ERROR] {exc}", file=sys.stderr)
            return 1

        if args.section:
            if args.format == "markdown":
                print(format_section_markdown(preset, args.section))
            else:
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
