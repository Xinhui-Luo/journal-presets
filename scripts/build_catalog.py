#!/usr/bin/env python3
"""Generate human-readable docs/CATALOG.md from presets/*.json."""

from __future__ import annotations

from typing import Any

from resolve_preset import REPO_ROOT, _configure_utf8_stdio, load_all_presets

CATALOG_PATH = REPO_ROOT / "docs" / "CATALOG.md"

CN_NUMERALS = ("一", "二", "三", "四", "五", "六", "七", "八", "九", "十")

GROUPS = [
    ("control", "控制领域（Control）", lambda p: "control" in p["domain"] and p["language"] == "en", False),
    ("robotics", "机器人领域（Robotics）", lambda p: "robotics" in p["domain"] and p["language"] == "en", False),
    ("aerospace", "航空航天领域（Aerospace）", lambda p: "aerospace" in p["domain"] and p["language"] == "en", False),
    ("cn", "国内权威中文期刊与学位论文（Chinese Journals & Thesis）", lambda p: p["language"] in ("zh", "zh-en"), False),
    ("general", "通用英文规范（General English）", lambda p: "general" in p["domain"] and p["language"] == "en", True),
]

GROUP_ORDER = {key: idx for idx, (key, _, _, _) in enumerate(GROUPS)}


def _primary_group_rank(preset: dict[str, Any]) -> int:
    if preset.get("language") in ("zh", "zh-en"):
        return GROUP_ORDER["cn"]
    for dom in preset.get("domain", []):
        if dom in GROUP_ORDER:
            return GROUP_ORDER[dom]
    return GROUP_ORDER["general"]


def _section_label(index: int) -> str:
    return CN_NUMERALS[index] if index < len(CN_NUMERALS) else str(index + 1)


def render_table(items: list[dict[str, Any]]) -> list[str]:
    lines = [
        "| ID | 简称 / 名称 | 出版商 / 模板类 | 栏宽 (单/双 mm) | 公式 / 表格字号 | 引用标准 | 官网 |",
        "| :--- | :--- | :--- | :---: | :---: | :--- | :---: |",
    ]
    for p in items:
        lay = p["layout"]
        eq = p["equation"]
        tab = p["table"]
        cit = p["citation"]
        meta = p["meta"]
        width = f"{lay['single_column_width_mm']:.1f} / {lay['double_column_width_mm']:.1f}"
        sizes = f"{eq['font_size_pt']}pt / {tab['font_size_pt']}pt"
        name_col = f"**{p['short_name']}**<br>{p.get('name_zh') or p['name']}"
        pub_col = f"{p['publisher']}<br>`{meta.get('latex_class', '-')}`"
        url = f"[官网]({meta['official_url']})" if meta.get("official_url") else "-"
        lines.append(f"| `{p['id']}` | {name_col} | {pub_col} | {width} | {sizes} | {cit['style_name']} | {url} |")
    return lines


def build_catalog(presets: list[dict[str, Any]] | None = None) -> str:
    active_presets = list(presets) if presets is not None else load_all_presets()
    lines = [
        "# 控制 · 机器人 · 航空航天 期刊排版规范总览（Auto-Generated）",
        "",
        f"> 本文档由 `scripts/build_catalog.py` 自动根据 `presets/` 下的 **{len(active_presets)}** 份结构化规范生成，切勿手动修改。",
        "",
    ]

    covered_ids: set[str] = set()
    section_idx = 0
    for key, title, predicate, omit_if_empty in GROUPS:
        subset = sorted((p for p in active_presets if predicate(p)), key=lambda p: p["id"])
        if key == "general":
            # Also include any uncategorized presets so none are ever silently dropped
            extras = [
                p for p in active_presets
                if p["id"] not in covered_ids and p["id"] not in {s["id"] for s in subset}
            ]
            if extras:
                subset = sorted((*subset, *extras), key=lambda p: p["id"])
        if omit_if_empty and not subset:
            continue
        covered_ids.update(p["id"] for p in subset)
        lines.append(f"## {_section_label(section_idx)}、{title}")
        lines.append("")
        lines.extend(render_table(subset))
        lines.append("")
        section_idx += 1

    lines.append(f"## {_section_label(section_idx)}、各期刊高频格式避坑速查（Pitfalls）")
    lines.append("")
    sorted_pitfalls = sorted(active_presets, key=lambda p: (_primary_group_rank(p), p["id"]))
    for p in sorted_pitfalls:
        lines.append(f"### `{p['id']}` — {p['short_name']} ({p['name']})")
        for pit in p.get("pitfalls", []):
            lines.append(f"- {pit}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    _configure_utf8_stdio()
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    with CATALOG_PATH.open("w", encoding="utf-8", newline="\n") as f:
        f.write(build_catalog())
    print(f"[PASS] Generated {CATALOG_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
