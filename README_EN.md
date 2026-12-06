# journal-presets

**English** | [简体中文](./README.md)

> Machine-readable academic journal formatting presets (JSON Schema + publisher family inheritance + zero-dependency Python CLI + submission pitfall checklists) for **Control, Robotics, and Aerospace** engineering.

`journal-presets` standardizes layout widths (mm), equation/table/figure typography, citation styles, official template links, and desk-reject formatting pitfalls across **27 flagship English & Chinese venues** into clean, zero-dependency JSON files.

- **Human-friendly reference**: Auto-generated [CATALOG.md](./docs/CATALOG.md) comparing column widths, font sizes, citation styles, and submission pitfalls.
- **Agent / Skill-ready backbone**: Powers downstream academic formatting skills (`eq2word`, `tab2word`, `pubfig`, `cite-guard`) with a unified `--journal <id>` lookup.
- **Zero third-party dependencies**: Pure Python 3 standard library + JSON.
- **Publisher family inheritance**: 4 reusable base families (`ieee-tran`, `elsevier-elsarticle`, `aiaa-journal`, `cn-gbt7714`) with deep-merge overrides.

## Quick Start

```bash
git clone https://github.com/Xinhui-Luo/journal-presets.git
cd journal-presets

# List all venues (optionally filter by --domain or --lang)
python3 scripts/resolve_preset.py list
python3 scripts/resolve_preset.py list --domain robotics

# Query by ID, short name, or alias
python3 scripts/resolve_preset.py get ieee-tro --format markdown
python3 scripts/resolve_preset.py get JGCD --section figure
python3 scripts/resolve_preset.py get hkxb-cn --section citation
```

## Coverage (27 Curated Venues)

- **Control**: `ieee-tac`, `automatica`, `ieee-tcst`, `cep`, `scl`, `ieee-tmech`, `ieee-cdc-acc`
- **Robotics**: `ieee-tro`, `ijrr`, `ieee-ral`, `jfr`, `ras`, `ieee-icra-iros`
- **Aerospace**: `aiaa-jgcd`, `aiaa-journal`, `ast`, `acta-astronautica`, `ieee-taes`, `cja`
- **Chinese Authoritative Journals & Thesis**: `aas-cn`, `cd-cn`, `cta-cn`, `robot-cn`, `hkxb-cn`, `yhxb-cn`, `jsee-cn`, `cn-thesis-default`

## Contributing

Add a new `<id>.json` under `presets/<domain>/` (inheriting from `presets/_families/`), then run:

```bash
python3 scripts/validate_presets.py
python3 scripts/build_catalog.py
python3 -m unittest discover -s tests -v
```

## Research Skill Suite

| Repository | Purpose | Status |
| :--- | :--- | :--- |
| [research-lets-go](https://github.com/Xinhui-Luo/research-lets-go) | Literature discovery, attribution-audited deep reading, and Obsidian research vault | ✅ Open Source |
| [eq2word](https://github.com/Xinhui-Luo/eq2word) | Paper equations (screenshots / text / PDF) → native Word OMML | ✅ Open Source |
| **journal-presets** (this repo) | Machine-readable formatting presets for 27 Control/Robotics/Aerospace journals | ✅ Open Source |
| [tab2word](https://github.com/Xinhui-Luo/tab2word) | Zero-dependency academic three-line table converter for Word/WPS (`.docx`) | ✅ Open Source |

## License

[MIT](./LICENSE)
