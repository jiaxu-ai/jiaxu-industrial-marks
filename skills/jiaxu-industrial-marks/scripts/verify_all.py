#!/usr/bin/env python3
"""Unified S4 Five-Layer Verification Orchestrator (L1 -> L5).

Runs all deterministic checks and emits machine-readable verification-receipt.json
plus the L4 visual inspection sheet (scale-test-sheet.png).

Usage:
  python3 scripts/verify_all.py \
    --brief work/00-brief.yaml \
    --genome work/01-directions.json --direction A \
    --svg work/03-build/master.svg \
    --dxf work/03-build/master-cnc.dxf \
    --palette work/03-build/palette.json \
    --out work/04-verify
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_genome  # noqa: E402
import color_safety_audit  # noqa: E402
import common  # noqa: E402
import geometry_blueprint  # noqa: E402
import industrial_svg_audit  # noqa: E402
import render_review_sheet  # noqa: E402


def run_verification(
    svg_path: str | Path,
    out_dir: str | Path,
    brief_path: str | Path | None = None,
    genome_path: str | Path | None = None,
    direction_id: str | None = None,
    dxf_path: str | Path | None = None,
    palette_path: str | Path | None = None,
    fabrication_floor: str | None = None,
    iteration: int = 1,
    silhouette_tags: list[str] | None = None,
) -> dict[str, Any]:
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    brief = common.load_structured(brief_path) if brief_path else {}
    floor = fabrication_floor or brief.get("fabrication_floor", "laser_etch_12mm")
    slug = brief.get("slug", Path(svg_path).stem)
    track = brief.get("track", "Track_A_Brand_Mark")

    # L1: Genome & Originality
    manifest: dict[str, Any] = {}
    if genome_path:
        gdoc = common.load_structured(genome_path)
        if "directions" in gdoc:
            dirs = gdoc["directions"]
            if direction_id:
                matched = [d for d in dirs if d.get("id") == direction_id]
                entry = matched[0] if matched else dirs[0]
            else:
                entry = dirs[0]
            manifest = entry.get("genome_manifest", entry)
            texts = [entry.get("name", ""), entry.get("rationale", ""), entry.get("prompt", "")]
        else:
            manifest = gdoc.get("genome_manifest", gdoc)
            texts = [gdoc.get("rationale", ""), gdoc.get("prompt", "")]
        l1 = check_genome.validate_manifest(manifest, fabrication_floor=floor, free_text_fields=texts)
    else:
        l1 = {"status": "SKIPPED", "conflicts": 0, "warnings": 0, "external_brand_refs": 0, "slop_hits": [], "findings": []}

    # L2 + L3: Vector Geometry & Fabrication Audit
    svg_rep = industrial_svg_audit.audit_svg(svg_path, fabrication_floor=floor)
    dxf_rep = (
        geometry_blueprint.verify_dxf_roundtrip(dxf_path, svg_path)
        if dxf_path and Path(dxf_path).exists()
        else {"status": "SKIPPED", "dxf_roundtrip_ok": None}
    )

    # L4: Multi-Scale Visual Inspection Sheet
    svg_dir = Path(svg_path).parent
    black_svg = svg_dir / "master-1bit-black.svg"
    white_svg = svg_dir / "master-1bit-white.svg"
    dark_svg = svg_dir / "master-dark.svg"
    sheet_path = out / "scale-test-sheet.png"
    l4_error = None
    try:
        render_review_sheet.render_sheet(
            svg_path,
            sheet_path,
            black_svg if black_svg.exists() else None,
            white_svg if white_svg.exists() else None,
            dark_svg if dark_svg.exists() else None,
            title=f"L4 REVIEW SHEET · {slug.upper()} · FLOOR={floor}",
        )
        l4_rendered = True
    except Exception as exc:
        l4_rendered = False
        l4_error = str(exc)

    # L5: Color, CVD & ISO 3864 Safety
    if palette_path and Path(palette_path).exists():
        pdoc = common.load_structured(palette_path)
        l5 = color_safety_audit.audit_palette(pdoc, silhouette_tags=silhouette_tags)
    else:
        l5 = {
            "status": "SKIPPED",
            "grayscale_delta_L": None,
            "apca_lc": None,
            "cvd_safe": None,
            "iso_3864_collision": False,
            "fabricated_print_codes": 0,
            "findings": [],
        }

    # Evaluate 8 Hard Gates
    hard_gates_failed: list[str] = []
    if svg_rep.get("live_text", 0) or svg_rep.get("rasters", 0) or svg_rep.get("filters", 0) or svg_rep.get("foreign_objects", 0):
        hard_gates_failed.append("no_live_text_raster_filter_foreignobject")
    if svg_rep.get("fake_knockouts", 0):
        hard_gates_failed.append("no_white_fake_knockout")
    if l5.get("status") == "FAIL" and any(f["code"] == "weak-grayscale-separation" for f in l5.get("findings", [])):
        hard_gates_failed.append("survives_1bit_monochrome")
    if any(f["code"] in ("min-feature-violation", "min-gap-violation") for f in svg_rep.get("findings", [])):
        hard_gates_failed.append("meets_fabrication_floor_ratios")
    if any(f["code"] == "unbridged-stencil-island" for f in svg_rep.get("findings", [])):
        hard_gates_failed.append("stencil_zero_unbridged_islands_if_required")
    if l1.get("status") == "FAIL":
        hard_gates_failed.append("passes_anti_slop_and_genome_budget")
    if l5.get("iso_3864_collision"):
        hard_gates_failed.append("no_iso_3864_safety_collision")
    if l5.get("fabricated_print_codes", 0) > 0:
        hard_gates_failed.append("no_fabricated_print_or_coating_codes")
    if dxf_rep.get("status") == "FAIL":
        hard_gates_failed.append("dxf_roundtrip_integrity")

    # Deterministic baseline score (100 max, deductions per measured defect)
    score = 100
    score -= min(20, l1.get("conflicts", 0) * 10 + l1.get("warnings", 0) * 3)
    score -= min(20, svg_rep.get("near_miss_angles", 0) * 4 + svg_rep.get("unexpanded_strokes", 0) * 5)
    score -= min(20, svg_rep.get("fails", 0) * 10)
    if dxf_rep.get("status") == "FAIL":
        score -= 10
    if not l4_rendered:
        score -= 10
    if l5.get("status") == "FAIL":
        score -= 12
    elif l5.get("cvd_safe") is False:
        score -= 5
    score = max(0, score)

    l2_ok = (
        svg_rep.get("viewBox") is not None
        and svg_rep.get("live_text", 0) == 0
        and svg_rep.get("rasters", 0) == 0
        and svg_rep.get("filters", 0) == 0
        and svg_rep.get("foreign_objects", 0) == 0
        and svg_rep.get("fake_knockouts", 0) == 0
    )
    l3_ok = not any(
        f["code"] in ("min-feature-violation", "min-gap-violation", "unbridged-stencil-island")
        for f in svg_rep.get("findings", [])
    ) and dxf_rep.get("status") != "FAIL"

    passed = score >= 85 and len(hard_gates_failed) == 0 and l4_rendered
    receipt = {
        "schema_version": "1.0",
        "project_slug": slug,
        "iteration": iteration,
        "track": track,
        "fabrication_floor": floor,
        "genome_manifest": manifest,
        "layers": {
            "L1_genome_originality": {
                "status": l1["status"],
                "conflicts": l1.get("conflicts", 0),
                "warnings": l1.get("warnings", 0),
                "external_brand_refs": l1.get("external_brand_refs", 0),
                "slop_hits": l1.get("slop_hits", []),
            },
            "L2_vector_geometry": {
                "status": "PASS" if l2_ok else "FAIL",
                "live_text": svg_rep.get("live_text", 0),
                "rasters": svg_rep.get("rasters", 0),
                "filters": svg_rep.get("filters", 0),
                "foreign_objects": svg_rep.get("foreign_objects", 0),
                "fake_knockouts": svg_rep.get("fake_knockouts", 0),
                "near_miss_angles": svg_rep.get("near_miss_angles", 0),
                "unexpanded_strokes": svg_rep.get("unexpanded_strokes", 0),
                "shape_count": svg_rep.get("shape_count", 0),
            },
            "L3_fabrication_cad": {
                "status": "PASS" if l3_ok else "FAIL",
                "min_feature_ratio": svg_rep.get("min_feature_ratio"),
                "required_feature_ratio": svg_rep.get("required_feature_ratio"),
                "min_gap_ratio": svg_rep.get("min_gap_ratio"),
                "required_gap_ratio": svg_rep.get("required_gap_ratio"),
                "unbridged_islands": svg_rep.get("unbridged_islands", 0),
                "dxf_roundtrip_ok": dxf_rep.get("dxf_roundtrip_ok"),
                "dxf_aspect_delta_pct": dxf_rep.get("aspect_delta_pct"),
            },
            "L4_visual_multiscale": {
                "status": "PASS_PENDING_VISUAL_INSPECTION" if l4_rendered else "FAIL",
                "review_sheet_png": str(sheet_path) if l4_rendered else None,
                "error": l4_error,
                "note": "Agent MUST inspect scale-test-sheet.png via read_file before Checkpoint-2 sign-off.",
            },
            "L5_color_cvd_safety": {
                "status": l5["status"],
                "grayscale_delta_L": l5.get("grayscale_delta_L"),
                "apca_lc": l5.get("apca_lc"),
                "wcag_ratio": l5.get("wcag_ratio"),
                "cvd_safe": l5.get("cvd_safe"),
                "iso_3864_collision": l5.get("iso_3864_collision"),
                "fabricated_print_codes": l5.get("fabricated_print_codes", 0),
            },
        },
        "hard_gates_failed": hard_gates_failed,
        "rubric_score": score,
        "verdict": "READY_FOR_CHECKPOINT_2" if passed else "REPAIR_REQUIRED",
        "details": {
            "l1_findings": l1.get("findings", []),
            "l2_l3_findings": svg_rep.get("findings", []),
            "l5_findings": l5.get("findings", []),
        },
        "human_followup_required": [
            "Perform official trademark database & reverse image search before commercial launch.",
            "Approve physical RAL / Pantone / NCS / powder-coat swatches on real substrate under D50/D65 lighting.",
            "Run one physical first-article test (laser etch / CNC / embroidery / print) before mass rollout.",
        ],
    }

    common.dump_json(receipt, out / "verification-receipt.json")
    return receipt


def main() -> int:
    parser = argparse.ArgumentParser(description="Run unified L1-L5 industrial verification suite.")
    parser.add_argument("--brief", help="Path to work/00-brief.yaml.")
    parser.add_argument("--genome", help="Path to work/01-directions.json or manifest JSON.")
    parser.add_argument("--direction", help="Direction ID inside --genome (e.g., A).")
    parser.add_argument("--svg", required=True, help="Path to master.svg.")
    parser.add_argument("--dxf", help="Path to master-cnc.dxf.")
    parser.add_argument("--palette", help="Path to palette.json.")
    parser.add_argument("--floor", help="Optional fabrication_floor override.")
    parser.add_argument("--iteration", type=int, default=1)
    parser.add_argument("--silhouette-tags", nargs="*", default=[])
    parser.add_argument("--out", required=True, help="Output verification directory.")
    args = parser.parse_args()

    receipt = run_verification(
        svg_path=args.svg,
        out_dir=args.out,
        brief_path=args.brief,
        genome_path=args.genome,
        direction_id=args.direction,
        dxf_path=args.dxf,
        palette_path=args.palette,
        fabrication_floor=args.floor,
        iteration=args.iteration,
        silhouette_tags=args.silhouette_tags,
    )
    print(common.dump_json(receipt), end="")
    return 0 if receipt["verdict"] == "READY_FOR_CHECKPOINT_2" else 1


if __name__ == "__main__":
    raise SystemExit(main())
