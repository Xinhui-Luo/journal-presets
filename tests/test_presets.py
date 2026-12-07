#!/usr/bin/env python3
"""Unit tests for journal-presets resolver, schema validator, catalog builder, and domain regressions."""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))

from build_catalog import CATALOG_PATH, build_catalog
from resolve_preset import (
    _strip_internal,
    deep_merge,
    find_preset,
    format_markdown,
    load_all_presets,
    load_family,
)
from validate_presets import validate_all, validate_family, validate_preset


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

    def test_pitfalls_inheritance_and_deduplication(self) -> None:
        base = {
            "_family_id": "demo",
            "pitfalls": ["Base rule A", "Shared rule", "Base rule B"],
            "figure": {"vector_formats": ["EPS", "PDF"]},
        }
        override = {
            "_note": "internal",
            "pitfalls": ["Child rule 1", "Shared rule", "Child rule 2"],
            "figure": {"vector_formats": ["PDF"]},
        }
        merged = deep_merge(base, override)
        self.assertNotIn("_family_id", merged)
        self.assertNotIn("_note", merged)
        self.assertEqual(
            merged["pitfalls"],
            ["Child rule 1", "Shared rule", "Child rule 2", "Base rule A", "Base rule B"],
        )
        # Non-additive lists still replace
        self.assertEqual(merged["figure"]["vector_formats"], ["PDF"])

        # Non-extends internal stripping helper removes nested underscore keys consistently
        stripped = _strip_internal({"id": "x", "_internal": 1, "meta": {"_tmp": 2, "issn": "1234"}})
        self.assertEqual(stripped, {"id": "x", "meta": {"issn": "1234"}})

        # Verify real presets inherit their family pitfalls without exact duplicates
        for preset_id, family_id in (
            ("ieee-tro", "ieee-tran"),
            ("aiaa-jgcd", "aiaa-journal"),
            ("hkxb-cn", "cn-gbt7714"),
            ("aas-cn", "cn-gbt7714"),
            ("cn-thesis-default", "cn-gbt7714"),
        ):
            preset = find_preset(preset_id)
            family = load_family(family_id)
            for family_pitfall in family["pitfalls"]:
                self.assertIn(
                    family_pitfall,
                    preset["pitfalls"],
                    f"{preset_id} did not inherit family pitfall: {family_pitfall}",
                )
            self.assertEqual(
                len(preset["pitfalls"]),
                len(set(preset["pitfalls"])),
                f"{preset_id} contains duplicate pitfalls",
            )

    def test_alias_name_and_chinese_lookup(self) -> None:
        self.assertEqual(find_preset("JGCD")["id"], "aiaa-jgcd")
        self.assertEqual(find_preset("航空学报")["id"], "hkxb-cn")
        self.assertEqual(find_preset("硕士论文")["id"], "cn-thesis-default")
        self.assertEqual(find_preset("RA-L")["id"], "ieee-ral")
        # Step 2 exact full-name matching
        self.assertEqual(find_preset("Journal of Field Robotics")["id"], "jfr")
        self.assertEqual(find_preset("IEEE Transactions on Robotics")["id"], "ieee-tro")

    def test_find_preset_rejects_empty_and_delimiter_queries(self) -> None:
        for bad_query in ("", "   ", "|", " | "):
            with self.subTest(query=bad_query):
                with self.assertRaises(KeyError):
                    find_preset(bad_query)

    def test_negative_schema_validation(self) -> None:
        valid_base = copy.deepcopy(find_preset("ieee-tro"))
        self.assertEqual(validate_preset(valid_base, "valid.json"), [])

        # 1. Missing required nested field
        missing_font = copy.deepcopy(valid_base)
        del missing_font["layout"]["body_font_en"]
        errs = validate_preset(missing_font, "missing_font.json")
        self.assertTrue(any("layout.body_font_en" in e for e in errs), errs)

        # 2. Out-of-range DPI and column widths
        bad_dpi = copy.deepcopy(valid_base)
        bad_dpi["figure"]["min_dpi_raster"] = 72
        errs = validate_preset(bad_dpi, "bad_dpi.json")
        self.assertTrue(any("figure.min_dpi_raster" in e for e in errs), errs)

        bad_width = copy.deepcopy(valid_base)
        bad_width["layout"]["single_column_width_mm"] = 10
        errs = validate_preset(bad_width, "bad_width.json")
        self.assertTrue(any("layout.single_column_width_mm" in e for e in errs), errs)

        inverted_width = copy.deepcopy(valid_base)
        inverted_width["layout"]["single_column_width_mm"] = 120
        inverted_width["layout"]["double_column_width_mm"] = 100
        errs = validate_preset(inverted_width, "inverted_width.json")
        self.assertTrue(any("double_column_width_mm" in e for e in errs), errs)

        # 3. bool rejected for integer and number fields
        bool_int = copy.deepcopy(valid_base)
        bool_int["layout"]["columns"] = True
        errs = validate_preset(bool_int, "bool_int.json")
        self.assertTrue(any("layout.columns" in e for e in errs), errs)

        bool_num = copy.deepcopy(valid_base)
        bool_num["layout"]["body_font_size_pt"] = False
        errs = validate_preset(bool_num, "bool_num.json")
        self.assertTrue(any("layout.body_font_size_pt" in e for e in errs), errs)

        # 4. Unknown extra fields rejected by additionalProperties: false
        extra_root = copy.deepcopy(valid_base)
        extra_root["unexpected_field"] = "nope"
        errs = validate_preset(extra_root, "extra_root.json")
        self.assertTrue(any("unexpected_field" in e for e in errs), errs)

        extra_nested = copy.deepcopy(valid_base)
        extra_nested["meta"]["template_links"]["github"] = "https://github.com/example"
        errs = validate_preset(extra_nested, "extra_nested.json")
        self.assertTrue(any("meta.template_links.github" in e for e in errs), errs)

        # 5. Tightened constraints: minItems, rule minimum, URL pattern
        empty_vec = copy.deepcopy(valid_base)
        empty_vec["figure"]["vector_formats"] = []
        errs = validate_preset(empty_vec, "empty_vec.json")
        self.assertTrue(any("figure.vector_formats" in e for e in errs), errs)

        zero_rule = copy.deepcopy(valid_base)
        zero_rule["table"]["top_bottom_rule_pt"] = 0
        errs = validate_preset(zero_rule, "zero_rule.json")
        self.assertTrue(any("table.top_bottom_rule_pt" in e for e in errs), errs)

        bad_url = copy.deepcopy(valid_base)
        bad_url["meta"]["template_links"]["author_guide"] = "ftp://example.com/guide"
        errs = validate_preset(bad_url, "bad_url.json")
        self.assertTrue(any("meta.template_links.author_guide" in e for e in errs), errs)

        # 6. Family partial schema validation rejects bad types & unknown keys
        bad_family = {
            "_family_id": "bad-fam",
            "layout": {"columns": "two"},
            "extra_key": 123,
        }
        fam_errs = validate_family(bad_family, "bad-fam", "presets/_families/bad-fam.json")
        self.assertTrue(any("layout.columns" in e for e in fam_errs), fam_errs)
        self.assertTrue(any("extra_key" in e for e in fam_errs), fam_errs)

    def test_domain_fact_regressions(self) -> None:
        # 1. aas-cn: double-blind + explicit double-blind pitfall
        aas = find_preset("aas-cn")
        self.assertEqual(aas["meta"]["review_model"], "double-blind")
        self.assertTrue(any("双盲" in p and "承诺书" in p for p in aas["pitfalls"]))

        # 2. cja: double-blind + CSAA & Beihang co-sponsorship
        cja = find_preset("cja")
        self.assertEqual(cja["meta"]["review_model"], "double-blind")
        self.assertTrue(any("中国航空学会" in p and "北京航空航天大学" in p for p in cja["pitfalls"]))

        # 3. ieee-taes: IEEEtaes class/bst + 10 pages included ($200/page)
        taes = find_preset("ieee-taes")
        self.assertEqual(taes["meta"]["latex_class"], "IEEEtaes (journal / twocolumn)")
        self.assertEqual(taes["citation"]["bst"], "IEEEtaes")
        self.assertIn("10 pages included", taes["meta"]["page_limit"])
        self.assertIn("$200/page", taes["meta"]["page_limit"])
        self.assertTrue(any("IEEEtaes.cls" in p and "10 页" in p for p in taes["pitfalls"]))

        # 4. ieee-tro: 18 initial / 20 final, fee above 12, Short Paper discontinued
        tro = find_preset("ieee-tro")
        self.assertIn("18 pages", tro["meta"]["page_limit"])
        self.assertIn("20 pages", tro["meta"]["page_limit"])
        self.assertIn("above 12 pages", tro["meta"]["page_limit"])
        self.assertIn("Short Paper discontinued May 2020", tro["meta"]["page_limit"])
        self.assertTrue(any("12 页" in p and "Short Paper" in p for p in tro["pitfalls"]))

        # 5. ieee-tmech: 8 pages included (max 12), Short paper 4 pages (max 6)
        tmech = find_preset("ieee-tmech")
        self.assertIn("8 pages included", tmech["meta"]["page_limit"])
        self.assertIn("4 pages included", tmech["meta"]["page_limit"])
        self.assertTrue(any("8 页" in p and "11 页" in p for p in tmech["pitfalls"]))

        # 6. automatica: agsm only + Editorial Manager / autsubmit.com (not PaperPlaza)
        aut = find_preset("automatica")
        self.assertEqual(aut["citation"]["bst"], "agsm")
        self.assertTrue(
            any("Editorial Manager" in p and "autsubmit.com" in p for p in aut["pitfalls"]),
            aut["pitfalls"],
        )
        self.assertFalse(any("投稿系统为 PaperPlaza" in p for p in aut["pitfalls"]))

        # 7. cep: Elsevier Harvard (Author-Date) + elsevier-harvard matching elsarticle-harv
        cep = find_preset("cep")
        self.assertEqual(cep["citation"]["style_name"], "Elsevier Harvard (Author-Date)")
        self.assertEqual(cep["citation"]["csl"], "elsevier-harvard")
        self.assertEqual(cep["citation"]["bst"], "elsarticle-harv")

        # 8. jfr: TIFF removed from vector_formats, noted for raster in figure.notes
        jfr = find_preset("jfr")
        self.assertEqual(jfr["figure"]["vector_formats"], ["EPS", "PDF"])
        self.assertNotIn("TIFF", jfr["figure"]["vector_formats"])
        self.assertIn("TIFF", jfr["figure"].get("notes", ""))

        # Adjacent fixes: ieee-ral keyword wording & conference Word template links
        ral = find_preset("ieee-ral")
        self.assertTrue(any("关键词（至少前 2 个）" in p for p in ral["pitfalls"]))
        self.assertFalse(any("摘要与关键词必须从 IEEE RAS" in p for p in ral["pitfalls"]))

        cdc = find_preset("ieee-cdc-acc")
        self.assertEqual(
            cdc["meta"]["template_links"]["word"],
            "https://css.paperplaza.net/conferences/support/word.php",
        )
        icra = find_preset("ieee-icra-iros")
        self.assertEqual(
            icra["meta"]["template_links"]["word"],
            "https://ras.papercept.net/conferences/support/word.php",
        )

    def test_markdown_and_catalog_generation_and_freshness(self) -> None:
        md = format_markdown(find_preset("hkxb-cn"))
        self.assertIn("航空学报", md)
        self.assertIn("GB/T 7714-2015", md)

        catalog = build_catalog()
        self.assertIn("ieee-tac", catalog)
        self.assertIn("aiaa-jgcd", catalog)
        self.assertIn("hkxb-cn", catalog)
        self.assertEqual(len(load_all_presets()), 27)
        self.assertEqual(
            CATALOG_PATH.read_text(encoding="utf-8"),
            catalog,
            "docs/CATALOG.md is out of date; run scripts/build_catalog.py",
        )


if __name__ == "__main__":
    unittest.main()
