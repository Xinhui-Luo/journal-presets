---
name: journal-presets
description: >-
  Machine-readable academic journal formatting presets and submission pitfall
  knowledge base for Control, Robotics, and Aerospace engineering (27 English &
  Chinese venues including IEEE TAC/T-RO/RA-L/TCST/TAES/TMECH, Automatica,
  AIAA JGCD, IJRR, AST, CJA, 自动化学报, 航空学报, 宇航学报, 机器人, and CN Thesis).
  Use when checking target journal layout widths, equation/table/figure specs,
  citation styles, or desk-reject formatting pitfalls.
---

# journal-presets：控制 · 机器人 · 航空航天 期刊排版规范库

面向**控制（Control）、机器人（Robotics）、航空航天（Aerospace）**三大领域的机器可读期刊排版规范与投稿避坑底座，**零第三方依赖**（纯标准库 Python 3 + JSON），既可直接作为速查 Skill 使用，也供 `eq2word`、`tab2word`、`cite-guard`、`pubfig` 等科研 Skill 统一读取。

## 快速查询指令

```bash
# 列出全部或按领域筛选期刊
python3 "<SKILL_DIR>/scripts/resolve_preset.py" list
python3 "<SKILL_DIR>/scripts/resolve_preset.py" list --domain aerospace
python3 "<SKILL_DIR>/scripts/resolve_preset.py" list --lang zh-en

# 按 ID、简称或中文别名查询完整规范（支持 json / markdown）
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get ieee-tro --format markdown
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get JGCD --format markdown
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get 航空学报 --format markdown

# 仅读取某个模块的机器可读参数（供下游工具调用）
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get ieee-tac --section table
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get aiaa-jgcd --section figure
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get hkxb-cn --section citation
```

## 规范维护与校验

新增或修改 `presets/` 下的 JSON 后，务必运行：

```bash
python3 "<SKILL_DIR>/scripts/validate_presets.py"
python3 "<SKILL_DIR>/scripts/build_catalog.py"
python3 -m unittest discover -s "<SKILL_DIR>/tests" -v
```
