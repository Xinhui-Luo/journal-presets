---
name: journal-presets
description: >-
  Machine-readable formatting presets and submission pitfalls for 27 Control, Robotics, and
  Aerospace journals/theses (IEEE TAC/T-RO/RA-L/TAES, Automatica, AIAA JGCD, IJRR, 航空学报,
  自动化学报, CN Thesis). Query widths, equation/table/figure/citation specs (期刊排版规范).
---

# journal-presets：控制 · 机器人 · 航空航天 期刊排版规范库

面向**控制（Control）、机器人（Robotics）、航空航天（Aerospace）**三大领域的机器可读期刊排版规范与投稿避坑底座，**零第三方依赖**（纯标准库 Python 3 + JSON），既可直接作为速查 Skill 使用，也供 `eq2word`、`tab2word`、`cite-guard`、`pubfig`（规划中）等科研 Skill 统一读取。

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

# 仅读取某个模块的机器可读参数（支持 json / markdown，供下游工具或人工速查）
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get ieee-tac --section table
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get ieee-tro --section table --format markdown
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get aiaa-jgcd --section figure
python3 "<SKILL_DIR>/scripts/resolve_preset.py" get hkxb-cn --section citation
```

## AI Agent Skill 安装与下游联动（`JOURNAL_PRESETS_DIR`）

- **安装为 AI Agent Skill**：将本仓库克隆或软链接至你的 Agent 技能目录（如 `~/.claude/skills/journal-presets`、`~/.codex/skills/journal-presets` 或 `~/.gemini/config/skills/journal-presets`），Agent 会自动识别 `SKILL.md`。
- **与 `tab2word` / `cite-guard` / `eq2word` 联动**：下游 Skill 默认自动探测同级目录 `../journal-presets`、`./journal-presets` 与 `~/journal-presets`；若本仓库位于自定义路径，可配置环境变量：
  ```bash
  export JOURNAL_PRESETS_DIR="/path/to/journal-presets"
  ```
  Windows PowerShell：
  ```powershell
  $env:JOURNAL_PRESETS_DIR = "C:\path\to\journal-presets"
  ```

## 执行边界（适配 GPT-6.3 / 现代推理模型）

- **直查即答，不编造期刊参数**：用户询问具体期刊/学位论文的版面宽度、图/表/公式/参考文献规范或初审雷区时，直接调用 `resolve_preset.py` 实查 JSON 并作答（单线程轻/中推理深度即可，勿派子智能体、勿停下请示计划）；若期刊未收录于 27 个预设，如实说明并提示可按需扩展 `presets/`，严禁凭记忆编造具体毫米数或字号。

## 规范维护与校验

新增或修改 `presets/` 下的 JSON 后，务必运行：

```bash
python3 "<SKILL_DIR>/scripts/validate_presets.py"
python3 "<SKILL_DIR>/scripts/build_catalog.py"
python3 -m unittest discover -s "<SKILL_DIR>/tests" -v
```
