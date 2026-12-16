#!/usr/bin/env python3
"""Tests for L2 Vector Geometry + L3 Fabrication SVG Auditor."""
from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "jiaxu-industrial-marks" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import industrial_svg_audit  # noqa: E402


class TestIndustrialSvgAudit(unittest.TestCase):
    def _write_svg(self, content: str) -> Path:
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        p = Path(td.name) / "test.svg"
        p.write_text(content, encoding="utf-8")
        return p

    def test_clean_industrial_svg_passes(self) -> None:
        svg = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Clean Mark</title>
            <path d="M 150 150 L 450 150 L 450 850 L 150 850 Z" fill="#14171B"/>
            <path d="M 550 150 L 850 150 L 850 850 L 550 850 Z" fill="#E85D04"/>
            </svg>"""
        )
        rep = industrial_svg_audit.audit_svg(svg, fabrication_floor="casting_embroidery")
        self.assertEqual(rep["status"], "PASS")
        self.assertEqual(rep["near_miss_angles"], 0)
        self.assertEqual(rep["fake_knockouts"], 0)

    def test_live_text_and_filter_fail(self) -> None:
        svg = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <defs><filter id="blur"><feGaussianBlur stdDeviation="5"/></filter></defs>
            <rect x="100" y="100" width="800" height="800" fill="#111" filter="url(#blur)"/>
            <text x="200" y="500" font-size="120" fill="#FFF">CNC</text>
            </svg>"""
        )
        rep = industrial_svg_audit.audit_svg(svg)
        self.assertEqual(rep["status"], "FAIL")
        codes = {f["code"] for f in rep["findings"]}
        self.assertIn("live-text", codes)
        self.assertIn("filter", codes)

    def test_white_fake_knockout_fails(self) -> None:
        svg = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Fake Knockout</title>
            <rect x="100" y="100" width="800" height="800" fill="#111111"/>
            <rect x="300" y="300" width="400" height="400" fill="#FFFFFF"/>
            </svg>"""
        )
        rep = industrial_svg_audit.audit_svg(svg)
        self.assertEqual(rep["status"], "FAIL")
        self.assertEqual(rep["fake_knockouts"], 1)

    def test_near_miss_angle_detected(self) -> None:
        # Line shifted ~1.15 deg off horizontal (dy=14 over dx=700)
        svg = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Slanted</title>
            <path d="M 150 200 L 850 214 L 850 700 L 150 700 Z" fill="#111111"/>
            </svg>"""
        )
        rep = industrial_svg_audit.audit_svg(svg)
        self.assertGreater(rep["near_miss_angles"], 0)

    def test_stencil_unbridged_island_fails_while_bridged_passes(self) -> None:
        # Unbridged O (outer square + inner closed hole)
        unbridged = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Unbridged O</title>
            <path d="M 100 100 L 900 100 L 900 900 L 100 900 Z M 300 300 L 700 300 L 700 700 L 300 700 Z" fill="#111" fill-rule="evenodd"/>
            </svg>"""
        )
        rep_fail = industrial_svg_audit.audit_svg(unbridged, fabrication_floor="cutout_stencil")
        self.assertEqual(rep_fail["status"], "FAIL")
        self.assertEqual(rep_fail["unbridged_islands"], 1)

        # Bridged stencil O (two separated C-halves with generous 100-unit bridge gap)
        bridged = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Bridged Stencil O</title>
            <path d="M 100 100 L 450 100 L 450 300 L 300 300 L 300 700 L 450 700 L 450 900 L 100 900 Z" fill="#111"/>
            <path d="M 550 100 L 900 100 L 900 900 L 550 900 L 550 700 L 700 700 L 700 300 L 550 300 Z" fill="#111"/>
            </svg>"""
        )
        rep_pass = industrial_svg_audit.audit_svg(bridged, fabrication_floor="cutout_stencil")
        self.assertEqual(rep_pass["status"], "PASS")
        self.assertEqual(rep_pass["unbridged_islands"], 0)

    def test_outer_chamfer_not_misflagged_as_thin_wall_while_real_thin_arm_caught(self) -> None:
        # Solid 800x800 block with crisp 30px (3.75%) 45-deg outer corner chamfers: wall is 800px, NOT 30px
        chamfered_block = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Chamfered Solid</title>
            <path d="M 130 100 L 870 100 L 900 130 L 900 870 L 870 900 L 130 900 L 100 870 L 100 130 Z" fill="#14171B"/>
            </svg>"""
        )
        rep_block = industrial_svg_audit.audit_svg(chamfered_block, fabrication_floor="cad_toolbar_16px")
        self.assertEqual(rep_block["status"], "PASS")
        self.assertGreaterEqual(rep_block["min_feature_ratio"], 0.9)

        # Real U-shaped bracket with genuinely thin 30px arms (0.0375 < 0.0625) must still FAIL
        thin_u = self._write_svg(
            """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 1000">
            <title>Thin U Arm</title>
            <path d="M 100 100 L 130 100 L 130 800 L 870 800 L 870 100 L 900 100 L 900 900 L 100 900 Z" fill="#14171B"/>
            </svg>"""
        )
        rep_thin = industrial_svg_audit.audit_svg(thin_u, fabrication_floor="cad_toolbar_16px")
        self.assertEqual(rep_thin["status"], "FAIL")
        codes = {f["code"] for f in rep_thin["findings"]}
        self.assertIn("min-feature-violation", codes)


if __name__ == "__main__":
    unittest.main()
