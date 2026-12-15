#!/usr/bin/env python3
"""Tests for L5 Color Science, CVD, ISO 3864 Safety & Print Honesty Auditor."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "jiaxu-industrial-marks" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import color_safety_audit  # noqa: E402


class TestColorSafetyAudit(unittest.TestCase):
    def test_honest_industrial_palette_passes(self) -> None:
        pal = {
            "swatches": [
                {"role": "ground", "hex": "#16191D", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
                {"role": "primary", "hex": "#EDF0F3", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
                {"role": "accent", "hex": "#E85D04", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
            ]
        }
        rep = color_safety_audit.audit_palette(pal)
        self.assertEqual(rep["status"], "PASS")
        self.assertGreaterEqual(rep["apca_lc"], 60.0)
        self.assertTrue(rep["cvd_safe"])
        self.assertFalse(rep["iso_3864_collision"])
        self.assertEqual(rep["fabricated_print_codes"], 0)

    def test_fabricated_ral_and_cmyk_rejected(self) -> None:
        pal = {
            "swatches": [
                {"role": "ground", "hex": "#16191D"},
                {
                    "role": "primary",
                    "hex": "#EDF0F3",
                    "print": {"cmyk": "0/0/0/10", "ral_ref": "RAL 9003"},  # No ICC / no physical approval!
                },
            ]
        }
        rep = color_safety_audit.audit_palette(pal)
        self.assertEqual(rep["status"], "FAIL")
        self.assertEqual(rep["fabricated_print_codes"], 2)

    def test_iso_3864_warning_triangle_collision_caught(self) -> None:
        pal = {
            "swatches": [
                {"role": "ground", "hex": "#111111"},
                {"role": "primary", "hex": "#F7D117"},  # High-chroma warning yellow
            ]
        }
        rep = color_safety_audit.audit_palette(pal, silhouette_tags=["warning_triangle"])
        self.assertEqual(rep["status"], "FAIL")
        self.assertTrue(rep["iso_3864_collision"])

    def test_low_contrast_fails_apca_and_grayscale(self) -> None:
        pal = {
            "swatches": [
                {"role": "ground", "hex": "#7A7A7A"},
                {"role": "primary", "hex": "#8B8B8B"},
            ]
        }
        rep = color_safety_audit.audit_palette(pal)
        self.assertEqual(rep["status"], "FAIL")
        codes = {f["code"] for f in rep["findings"]}
        self.assertIn("weak-grayscale-separation", codes)
        self.assertIn("low-apca-contrast", codes)


if __name__ == "__main__":
    unittest.main()
