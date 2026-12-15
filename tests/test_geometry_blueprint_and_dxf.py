#!/usr/bin/env python3
"""Tests for parametric geometry -> SVG/Blueprint/DXF R12 round-trip engine."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "skills" / "jiaxu-industrial-marks" / "scripts"
EXAMPLE_GEO = ROOT / "skills" / "jiaxu-industrial-marks" / "assets" / "templates" / "geometry.example.json"
sys.path.insert(0, str(SCRIPTS_DIR))
import geometry_blueprint  # noqa: E402
import industrial_svg_audit  # noqa: E402


class TestGeometryBlueprintAndDxf(unittest.TestCase):
    def test_build_and_dxf_roundtrip(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            res = geometry_blueprint.build_from_geometry(EXAMPLE_GEO, td)
            self.assertEqual(res["status"], "PASS")
            self.assertTrue(res["dxf_roundtrip"]["dxf_roundtrip_ok"])
            self.assertEqual(res["dxf_roundtrip"]["contours"], 3)
            self.assertEqual(res["dxf_roundtrip"]["closed_contours"], 3)
            self.assertLess(res["dxf_roundtrip"]["aspect_delta_pct"], 0.1)

            for key, fpath in res["files"].items():
                self.assertTrue(Path(fpath).exists(), f"Missing output: {key}")

            # Master SVG itself must pass L2/L3 audit cleanly
            audit = industrial_svg_audit.audit_svg(res["files"]["master_svg"], fabrication_floor="laser_etch_12mm")
            self.assertEqual(audit["status"], "PASS")
            self.assertEqual(audit["near_miss_angles"], 0)


if __name__ == "__main__":
    unittest.main()
