#!/usr/bin/env python3
"""End-to-End Integration Test (S3 -> S4 L1..L5 -> S6 Industrial Kit Export)."""
from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = ROOT / "skills" / "jiaxu-industrial-marks" / "scripts"
EXAMPLE_GEO = ROOT / "skills" / "jiaxu-industrial-marks" / "assets" / "templates" / "geometry.example.json"
sys.path.insert(0, str(SCRIPTS_DIR))
import export_industrial_kit  # noqa: E402
import geometry_blueprint  # noqa: E402
import verify_all  # noqa: E402


class TestEndToEndPipeline(unittest.TestCase):
    def test_full_s3_s4_s6_kestrel_cnc_pipeline(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            work = Path(td) / "work"
            work.mkdir()

            brief_p = work / "00-brief.yaml"
            brief_p.write_text(
                "slug: kestrel-cnc\ntrack: Track_A_And_Track_B\nfabrication_floor: laser_etch_12mm\n",
                encoding="utf-8",
            )

            dirs_p = work / "01-directions.json"
            dirs_p.write_text(
                json.dumps(
                    {
                        "fabrication_floor": "laser_etch_12mm",
                        "directions": [
                            {
                                "id": "A",
                                "name": "Precision Caliper Jaw",
                                "rationale": "Opposing chamfered jaws clamping a single datum core.",
                                "genome_manifest": {
                                    "archetype": "A3_machined_telemetry",
                                    "primary_form": "FORM-02",
                                    "secondary_form": "FORM-01",
                                    "grid": "GRID-01",
                                    "type_pair": "TYPE-02",
                                    "color_system": "COLOR-01",
                                    "surface": "SURF-01",
                                },
                            }
                        ],
                    }
                ),
                encoding="utf-8",
            )

            palette_p = work / "palette.json"
            palette_p.write_text(
                json.dumps(
                    {
                        "swatches": [
                            {"role": "ground", "hex": "#16191D", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
                            {"role": "primary", "hex": "#EDF0F3", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
                            {"role": "accent", "hex": "#E85D04", "print": {"cmyk": None, "ral_ref": None, "pantone_ref": None}},
                        ]
                    }
                ),
                encoding="utf-8",
            )

            # S3: Build parametric SVGs, Blueprint & DXF
            build_dir = work / "03-build"
            build_res = geometry_blueprint.build_from_geometry(EXAMPLE_GEO, build_dir)
            self.assertEqual(build_res["status"], "PASS")

            # S4: Run L1-L5 Verification
            ver_dir = work / "04-verify"
            receipt = verify_all.run_verification(
                svg_path=build_dir / "master.svg",
                out_dir=ver_dir,
                brief_path=brief_p,
                genome_path=dirs_p,
                direction_id="A",
                dxf_path=build_dir / "master-cnc.dxf",
                palette_path=palette_p,
            )
            self.assertEqual(receipt["verdict"], "READY_FOR_CHECKPOINT_2")
            self.assertEqual(receipt["hard_gates_failed"], [])
            self.assertGreaterEqual(receipt["rubric_score"], 90)
            self.assertTrue((ver_dir / "scale-test-sheet.png").exists())

            # S6: Export Full Industrial Delivery Kit
            delivery = Path(td) / "delivery" / "kestrel-cnc"
            kit = export_industrial_kit.export_kit(
                name="Kestrel CNC",
                slug="kestrel-cnc",
                out_dir=delivery,
                svg_path=build_dir / "master.svg",
                geometry_path=EXAMPLE_GEO,
                palette_path=palette_p,
                receipt_path=ver_dir / "verification-receipt.json",
            )
            self.assertEqual(kit["status"], "PASS")
            self.assertTrue((delivery / "01-vectors" / "logo-cnc.dxf").exists())
            self.assertTrue((delivery / "02-blueprint" / "construction-blueprint.svg").exists())
            self.assertTrue((delivery / "03-app-icons" / "app.ico").exists())
            self.assertTrue((delivery / "03-app-icons" / "toolbar-16.png").exists())
            self.assertTrue((delivery / "03-app-icons" / "ios-1024.png").exists())
            self.assertTrue((delivery / "05-spec-book" / "brand-engineering-spec.html").exists())
            self.assertTrue((delivery / "05-spec-book" / "HANDOFF.md").exists())

            # Verify iOS 1024 PNG is strictly opaque RGB (no alpha transparency)
            from PIL import Image  # type: ignore

            with Image.open(delivery / "03-app-icons" / "ios-1024.png") as ios_img:
                self.assertEqual(ios_img.size, (1024, 1024))
                self.assertEqual(ios_img.mode, "RGB")


if __name__ == "__main__":
    unittest.main()
