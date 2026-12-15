#!/usr/bin/env python3
"""Tests for L1 Anti-Frankenstein Genome & Originality validator."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "skills" / "jiaxu-industrial-marks" / "scripts"
sys.path.insert(0, str(SCRIPTS_DIR))
import check_genome  # noqa: E402


class TestCheckGenome(unittest.TestCase):
    def test_valid_a3_manifest_passes(self) -> None:
        manifest = {
            "archetype": "A3_machined_telemetry",
            "primary_form": "FORM-02",
            "secondary_form": None,
            "grid": "GRID-01",
            "type_pair": "TYPE-02",
            "color_system": "COLOR-01",
            "surface": "SURF-01",
        }
        res = check_genome.validate_manifest(manifest, fabrication_floor="laser_etch_12mm")
        self.assertEqual(res["status"], "PASS")
        self.assertEqual(res["conflicts"], 0)

    def test_frankenstein_a6_with_stencil_fails(self) -> None:
        manifest = {
            "archetype": "A6_editorial_architectural",
            "primary_form": "FORM-05",  # Stencil forbidden in A6
            "grid": "GRID-02",
            "type_pair": "TYPE-03",
            "color_system": "COLOR-02",
        }
        res = check_genome.validate_manifest(manifest)
        self.assertEqual(res["status"], "FAIL")
        codes = {f["code"] for f in res["findings"]}
        self.assertIn("forbidden-form-for-archetype", codes)
        self.assertIn("hard-pair-collision", codes)

    def test_isometric_vs_orthogonal_din_collision(self) -> None:
        manifest = {
            "archetype": "A1_swiss_blueprint",
            "primary_form": "FORM-10",
            "grid": "GRID-02",  # Collides with isometric FORM-10
            "type_pair": "TYPE-02",
            "color_system": "COLOR-04",
        }
        res = check_genome.validate_manifest(manifest)
        self.assertEqual(res["status"], "FAIL")
        codes = {f["code"] for f in res["findings"]}
        self.assertIn("hard-pair-collision", codes)

    def test_fabrication_floor_blocks_multitrack_in_cutout(self) -> None:
        manifest = {
            "archetype": "A5_kinetic_monoline",
            "primary_form": "FORM-03",
            "grid": "GRID-01",
            "type_pair": "TYPE-02",
            "color_system": "COLOR-04",
        }
        res = check_genome.validate_manifest(manifest, fabrication_floor="cutout_stencil")
        self.assertEqual(res["status"], "FAIL")
        codes = {f["code"] for f in res["findings"]}
        self.assertIn("fabrication-floor-incompatible", codes)

    def test_duplicate_archetypes_across_directions_fail(self) -> None:
        directions = {
            "fabrication_floor": "laser_etch_12mm",
            "directions": [
                {
                    "id": "A",
                    "genome_manifest": {
                        "archetype": "A2_chamfered_monolith",
                        "primary_form": "FORM-02",
                        "grid": "GRID-01",
                        "type_pair": "TYPE-04",
                        "color_system": "COLOR-01",
                    },
                },
                {
                    "id": "B",
                    "genome_manifest": {
                        "archetype": "A2_chamfered_monolith",
                        "primary_form": "FORM-04",
                        "grid": "GRID-01",
                        "type_pair": "TYPE-02",
                        "color_system": "COLOR-04",
                    },
                },
            ],
        }
        res = check_genome.validate_directions(directions)
        self.assertEqual(res["status"], "FAIL")
        bundle_codes = {f["code"] for f in res["bundle_findings"]}
        self.assertIn("duplicate-direction-archetypes", bundle_codes)

    def test_imitation_phrase_leak_caught(self) -> None:
        manifest = {
            "archetype": "A3_machined_telemetry",
            "primary_form": "FORM-02",
            "grid": "GRID-01",
            "type_pair": "TYPE-02",
            "color_system": "COLOR-01",
        }
        res = check_genome.validate_manifest(
            manifest, free_text_fields=["Design an icon in the style of Siemens and Apple"]
        )
        self.assertEqual(res["status"], "FAIL")
        self.assertGreater(res["external_brand_refs"], 0)


if __name__ == "__main__":
    unittest.main()
