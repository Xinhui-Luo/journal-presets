# journal-presets

[English](./README_EN.md) | **简体中文**

> **控制 · 机器人 · 航空航天**领域期刊/会议**机器可读排版规范库**（JSON Schema + 出版商母版继承 + 零依赖 Python CLI + 投稿避坑速查）。

写论文、做三线表、画顶刊矢量图、调参考文献时，每次换一个期刊都要重新翻 Author Guidelines 查单双栏图宽、表题大小写、公式引用格式和初审雷区。`journal-presets` 把**控制（Control）、机器人（Robotics）、航空航天（Aerospace）**三大领域 **27 个核心中英文期刊/顶会/学位论文**的排版参数沉淀为统一的结构化 JSON，做到：

- **人可直接查**：自动生成 [完整期刊参数对照表与避坑指南（docs/CATALOG.md）](./docs/CATALOG.md)；
- **AI / Skill 可直接读**：作为科研 Skill 矩阵的统一底座，为公式排版（`eq2word`）、三线表（`tab2word`）、引用验真（`cite-guard`）与科研绘图 `pubfig`（规划中）提供 `--journal <id>` 参数支持；
- **零第三方依赖**：纯 Python 3 标准库 + JSON，Windows / macOS / Linux 开箱即用；
- **母版继承机制**：抽离 4 大出版家族母版（`ieee-tran` / `elsevier-elsarticle` / `aiaa-journal` / `cn-gbt7714`），子刊仅覆写差异项，极易扩展和维护。

---

## 覆盖范围（首批 27 个预设）

| 领域 | 已收录期刊 / 会议 / 规范 |
| :--- | :--- |
| **控制（Control）** | `ieee-tac` (IEEE TAC)、`automatica` (Automatica)、`ieee-tcst` (IEEE TCST)、`cep` (Control Engineering Practice)、`scl` (Systems & Control Letters)、`ieee-tmech` (IEEE/ASME TMECH)、`ieee-cdc-acc` (CDC / ACC) |
| **机器人（Robotics）** | `ieee-tro` (IEEE T-RO)、`ijrr` (IJRR)、`ieee-ral` (IEEE RA-L)、`jfr` (JFR)、`ras` (Robotics and Autonomous Systems)、`ieee-icra-iros` (ICRA / IROS) |
| **航空航天（Aerospace）** | `aiaa-jgcd` (AIAA JGCD)、`aiaa-journal` (AIAA Journal)、`ast` (Aerospace Science and Technology)、`acta-astronautica` (Acta Astronautica)、`ieee-taes` (IEEE TAES)、`cja` (Chinese Journal of Aeronautics) |
| **国内权威中文刊 & 学位论文** | `aas-cn` (自动化学报)、`cd-cn` (控制与决策)、`cta-cn` (控制理论与应用)、`robot-cn` (机器人)、`hkxb-cn` (航空学报)、`yhxb-cn` (宇航学报)、`jsee-cn` (系统工程与电子技术)、`cn-thesis-default` (中国高校硕博学位论文通用) |

👉 查看完整物理图宽、字号、引用标准与退修避坑清单：[docs/CATALOG.md](./docs/CATALOG.md)

---

## 快速使用

```bash
git clone https://github.com/Xinhui-Luo/journal-presets.git
cd journal-presets

# 1. 列出全部期刊（支持按领域 --domain 或语言 --lang 筛选）
python3 scripts/resolve_preset.py list
python3 scripts/resolve_preset.py list --domain aerospace

# 2. 按 ID、英文简称或中文别名查询完整规范（输出 Markdown 或 JSON）
python3 scripts/resolve_preset.py get ieee-tro --format markdown
python3 scripts/resolve_preset.py get JGCD --format markdown
python3 scripts/resolve_preset.py get 航空学报 --format markdown

# 3. 仅提取单个模块参数（默认 JSON，也支持 --format markdown 速查）
python3 scripts/resolve_preset.py get ieee-tac --section figure
python3 scripts/resolve_preset.py get ieee-tro --section table --format markdown
python3 scripts/resolve_preset.py get cn-thesis-default --section table
```

---

## 作为 AI Agent Skill 安装与环境变量联动

本仓库内置标准 `SKILL.md`，可直接安装到 Claude Code、Codex、Cursor、Antigravity 等支持 Skill 的 AI Agent：

```bash
# 示例：安装到 Claude Code / Codex / 通用 Agent 技能目录（任选其一）
git clone https://github.com/Xinhui-Luo/journal-presets.git ~/.claude/skills/journal-presets
# 或
git clone https://github.com/Xinhui-Luo/journal-presets.git ~/.codex/skills/journal-presets
```

若与 `tab2word`、`cite-guard`、`eq2word` 等下游 Skill 搭配使用，下游脚本会自动按顺序查找 `JOURNAL_PRESETS_DIR` 环境变量、同级目录（`../journal-presets`）与 `~/journal-presets`。如需显式指定自定义路径：

```bash
# macOS / Linux (bash / zsh)
export JOURNAL_PRESETS_DIR="/path/to/journal-presets"
```

```powershell
# Windows (PowerShell)
$env:JOURNAL_PRESETS_DIR = "C:\path\to\journal-presets"
```

---

## 目录结构

```text
journal-presets/
├── schema/journal.schema.json       # JSON Schema 规范定义
├── presets/
│   ├── _families/                   # 4 大出版商/国标母版（被子刊 extends 继承）
│   ├── control/                     # 控制领域英文顶刊/顶会
│   ├── robotics/                    # 机器人领域英文顶刊/顶会
│   ├── aerospace/                   # 航空航天领域英文顶刊
│   └── cn-journals/                 # 国内权威中文 EI 刊 + 硕博学位论文通用
├── scripts/
│   ├── resolve_preset.py            # 继承合并 & 模糊查询 CLI
│   ├── validate_presets.py          # 零依赖 Schema 校验门禁
│   └── build_catalog.py             # 自动生成 docs/CATALOG.md
├── docs/CATALOG.md                  # 自动生成的全量期刊速查手册
├── tests/test_presets.py            # 单元测试
└── SKILL.md                         # 可直接作为 AI Agent 查询 Skill 安装
```

---

## 贡献新期刊（PR 欢迎）

只需在对应领域目录下新建 `<id>.json`（继承 `presets/_families/` 母版，只需填 20–30 行差异字段），然后跑三行命令自检即可提交 PR：

```bash
python3 scripts/validate_presets.py
python3 scripts/build_catalog.py
python3 -m unittest discover -s tests -v
```

---

## 科研 Skill 矩阵（Research Skill Suite）

| 项目 | 定位 | 状态 |
| :--- | :--- | :--- |
| [research-lets-go](https://github.com/Xinhui-Luo/research-lets-go) | 科研前半程：文献检索验真、归因精读、逆向降维开题、Obsidian 知识库 | ✅ 已开源 |
| [eq2word](https://github.com/Xinhui-Luo/eq2word) | 论文公式截图/文本/整篇 PDF → Word 原生可编辑 OMML 公式 | ✅ 已开源 |
| **journal-presets**（本仓库） | 控制·机器人·航空航天 机器可读期刊排版规范与避坑底座 | ✅ 已开源 |
| [tab2word](https://github.com/Xinhui-Luo/tab2word) | 论文表格截图/LaTeX/CSV → Word 原生标准学术三线表（零依赖，原生联动本库） | ✅ 已开源 |
| [cite-guard](https://github.com/Xinhui-Luo/cite-guard) | 参考文献防幻觉验真 + 元数据补全 + GB/T 7714 / 期刊格式与 Word `.docx` 导出 | ✅ 已开源 |

## License

[MIT](./LICENSE)
