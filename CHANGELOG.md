# Changelog

All notable changes to `journal-presets` are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.1.1] - 2026-12-14

### Improved
- **GPT-6.3 Astra & OpenAI Codex Skill Compatibility (`SKILL.md`, `agents/openai.yaml`, `tests/test_presets.py`)**:
  - Tightened `SKILL.md` frontmatter `description` (423 → 256 chars) with front-loaded triggers to prevent skill-index truncation in Codex;
  - Added official `agents/openai.yaml` metadata (`interface` + `policy.allow_implicit_invocation: true`) and explicit direct-lookup / anti-hallucination execution boundary rules;
  - Added `test_skill_metadata_and_openai_yaml` regression guard in `tests/test_presets.py`.

## [1.1.0] - 2026-12-07

### Added
- Explicit machine-readable `citation.style` enum (`gbt7714`, `ieee`, `aiaa`, `elsevier-num`, `harvard`, `apa`) required by `schema/journal.schema.json` and populated across all 27 presets and 4 base families.
- Optional `citation.bilingual_references` boolean in schema (`true` in `cn-gbt7714` for Chinese EI journals, overridden to `false` in `cn-thesis-default`).
- Support for `--section <name> --format markdown` in `scripts/resolve_preset.py` via `format_section_markdown()`.
- Handling of English `general`-domain presets in `scripts/build_catalog.py` so no presets are silently omitted from generated catalogs.
- Cross-platform GitHub Actions CI matrix covering `ubuntu-24.04` (Python 3.9) and `ubuntu-latest` / `windows-latest` / `macos-latest` (Python 3.12), including CLI smoke tests and `docs/CATALOG.md` freshness verification.
- Documentation for AI Agent Skill installation and `JOURNAL_PRESETS_DIR` environment variable across `SKILL.md`, `README.md`, and `README_EN.md`; added `cite-guard` to the Research Skill Suite table in `README_EN.md`.

### Changed
- Expanded `format_markdown()` in `scripts/resolve_preset.py` to display `meta.issn`, `meta.template_links` (`latex`, `word`, `overleaf`, `author_guide`), `equation.notes`, `table.font_en`/`table.font_zh`/`table.notes`, `figure.caption_position`/`figure.color_policy`/`figure.notes`, and `citation.style`/`citation.bilingual_references` when present.
- Clarified `pubfig` across `SKILL.md`, `README.md`, `README_EN.md`, and `scripts/resolve_preset.py` as `pubfig（规划中）` / `pubfig (planned)`.
- Sorted presets deterministically by `id` within each group table in `scripts/build_catalog.py` and ordered Section 5 pitfalls to match Sections 1–4; regenerated `docs/CATALOG.md` with normalized LF line endings.

### Fixed
- Added UTF-8 stdout/stderr reconfiguration (`reconfigure(encoding="utf-8")`) for Windows console compatibility across CLI scripts.
- Added path-traversal protection in `load_family()` rejecting `/`, `\`, `..`, and any path escaping `presets/_families/`.
- Fixed CJK display-width column alignment in `resolve_preset.py list` using `unicodedata.east_asian_width` and widened the domain column so multi-domain presets such as `cn-thesis-default` do not overflow.
- Removed unused `Path` import in `scripts/build_catalog.py`.

## [1.0.0] - 2026-12-07

### Added
- Initial public release of 27 Control, Robotics, and Aerospace English & Chinese academic venue presets (`presets/`) built on 4 publisher base families (`ieee-tran`, `elsevier-elsarticle`, `aiaa-journal`, `cn-gbt7714`).
- Zero-dependency Python 3 resolver CLI (`scripts/resolve_preset.py`), recursive stdlib JSON Schema & family validator (`scripts/validate_presets.py`), and catalog generator (`scripts/build_catalog.py` → `docs/CATALOG.md`).
- Strict `schema/journal.schema.json` (`additionalProperties: false`, numeric bounds, URI patterns), additive deduplicated `pitfalls` family inheritance, and comprehensive unit test suite (`tests/test_presets.py`).
- Corrected factual submission metadata across 8 venues (`aas-cn`, `cja`, `ieee-taes`, `ieee-tro`, `ieee-tmech`, `automatica`, `cep`, `jfr`) plus `ieee-ral` keyword wording and IEEE conference Word template links.
