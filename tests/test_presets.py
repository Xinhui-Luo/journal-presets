#!/usr/bin/env python3
"""Unit tests for journal-presets resolver, validator, and catalog builder."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from build_catalog import build_catalog
from resolve_preset import find_preset, format_markdown, load_all_presets
from validate_presets import validate_all


class TestJournalPresets(unittest.TestCase):
    def test_validate_all_passes(self) -> None:
        count, errors = validate_all()
        self.assertGreaterEqual(count, 25)
        self.assertEqual(errors, [], f"Validation errors: {errors}")

    def test_inheritance_merges_family_fields(self) -> None:
        tro = find_preset("ieee-tro")
        self.assertEqual(tro["publisher"], "IEEE")
        self.assertEqual(tro["layout"]["single_column_width_mm"], 88.9)
        self.assertEqual(tro["table"]["caption_position"], "top")
        self.assertIn("T-RO", tro["short_name"])

        aut = find_preset("automatica")
        self.assertEqual(aut["publisher"], "Elsevier")
        # Overridden citation style vs elsarticle base
        self.assertEqual(aut["citation"]["order"], "alphabetical")
        self.assertEqual(aut["meta"]["latex_class"], "autart")

    def test_alias_and_chinese_lookup(self) -> None:
        self.assertEqual(find_preset("JGCD")["id"], "aiaa-jgcd")
        self.assertEqual(find_preset("航空学报")["id"], "hkxb-cn")
        self.assertEqual(find_preset("硕士论文")["id"], "cn-thesis-default")
        self.assertEqual(find_preset("RA-L")["id"], "ieee-ral")

    def test_markdown_and_catalog_generation(self) -> None:
        md = format_markdown(find_preset("hkxb-cn"))
        self.assertIn("航空学报", md)
        self.assertIn("GB/T 7714-2015", md)

        catalog = build_catalog()
        self.assertIn("ieee-tac", catalog)
        self.assertIn("aiaa-jgcd", catalog)
        self.assertIn("hkxb-cn", catalog)
        self.assertEqual(len(load_all_presets()), 27)


if __name__ == "__main__":
    unittest.main()
