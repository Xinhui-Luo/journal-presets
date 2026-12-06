#!/usr/bin/env python3
"""Generate human-readable docs/CATALOG.md from presets/*.json."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from resolve_preset import REPO_ROOT, load_all_presets

CATALOG_PATH = REPO_ROOT / "docs" / "CATALOG.md"

GROUPS = [
    ("control", "一、控制领域（Control）", lambda p: "control" in p["domain"] and p["language"] == "en"),
    ("robotics", "二、机器人领域（Robotics）", lambda p: "robotics" in p["domain"] and p["language"] == "en"),
    ("aerospace", "三、航空航天领域（Aerospace）", lambda p: "aerospace" in p["domain"] and p["language"] == "en"),
    ("cn", "四、国内权威中文期刊与学位论文（Chinese Journals & Thesis）", lambda p: p["language"] in ("zh", "zh-en")),
]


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


def build_catalog() -> str:
    presets = load_all_presets()
    lines = [
        "# 控制 · 机器人 · 航空航天 期刊排版规范总览（Auto-Generated）",
        "",
        f"> 本文档由 `scripts/build_catalog.py` 自动根据 `presets/` 下的 **{len(presets)}** 份结构化规范生成，切勿手动修改。",
        "",
    ]

    for _, title, predicate in GROUPS:
        subset = [p for p in presets if predicate(p)]
        lines.append(f"## {title}")
        lines.append("")
        lines.extend(render_table(subset))
        lines.append("")

    lines.append("## 五、各期刊高频格式避坑速查（Pitfalls）")
    lines.append("")
    for p in presets:
        lines.append(f"### `{p['id']}` — {p['short_name']} ({p['name']})")
        for pit in p.get("pitfalls", []):
            lines.append(f"- {pit}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    CATALOG_PATH.parent.mkdir(parents=True, exist_ok=True)
    CATALOG_PATH.write_text(build_catalog(), encoding="utf-8")
    print(f"[PASS] Generated {CATALOG_PATH.relative_to(REPO_ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
