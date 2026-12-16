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

    def test_xml_special_chars_and_rect_chamfer_hole(self) -> None:
        import json

        geo = {
            "metadata": {"name": "CAD & CAM <Mark>", "archetype": "A3_machined_telemetry", "fabrication_floor": "cad_toolbar_16px"},
            "canvas": {"width": 1000, "height": 1000, "grid_unit": 50},
            "palette": {"primary": "#14171B"},
            "elements": [
                {
                    "id": "frame",
                    "type": "rect",
                    "x": 100,
                    "y": 100,
                    "width": 800,
                    "height": 800,
                    "chamfer": 30,
                    "holes": [
                        {
                            "points": [[300, 300], [700, 300], [700, 700], [300, 700]],
                            "chamfer": 40,
                        }
                    ],
                }
            ],
        }
        with tempfile.TemporaryDirectory() as td:
            gp = Path(td) / "geo.json"
            gp.write_text(json.dumps(geo), encoding="utf-8")
            res = geometry_blueprint.build_from_geometry(gp, Path(td) / "out")
            self.assertEqual(res["status"], "PASS")
            resolved = geometry_blueprint.resolve_elements(geo)
            cc_svg = geometry_blueprint.render_master_svg(geo, resolved, mode="current-color")
            self.assertIn('fill="currentColor"', cc_svg)
            self.assertIn("CAD &amp; CAM &lt;Mark&gt;", cc_svg)


if __name__ == "__main__":
    unittest.main()
