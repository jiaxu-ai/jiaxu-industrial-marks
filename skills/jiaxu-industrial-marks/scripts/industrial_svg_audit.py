#!/usr/bin/env python3
"""L2 Vector Geometry + L3 Physical Fabrication SVG Auditor.

Audits master SVG files against industrial logo craft and physical fabrication
rules from references/style-profile.yaml:
  - Hard FAIL: <text>/<tspan>, <image>, <filter>, <foreignObject>, missing viewBox,
    white fake knockouts, fabrication floor wall/gap violations, unbridged stencil
    islands in cutout_stencil mode.
  - Warnings: near-miss angles (0.3-3.0 deg off clean 15-deg increments), unexpanded
    strokes, gradients, opacity, excessive coordinate precision, editor metadata.

Usage:
  python3 scripts/industrial_svg_audit.py master.svg [--floor laser_etch_12mm] [--out report.json]
"""
from __future__ import annotations

import argparse
import math
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

CLEAN_ANGLES = [0, 15, 30, 45, 60, 75, 90, 105, 120, 135, 150, 165, 180]
WHITE_TOKENS = {"#fff", "#ffffff", "white", "rgb(255,255,255)", "rgb(255, 255, 255)"}


def _local_tag(tag: str) -> str:
    return tag.split("}", 1)[-1] if "}" in tag else tag


def _parse_style_attr(elem: ET.Element) -> dict[str, str]:
    style = elem.get("style", "")
    props: dict[str, str] = {}
    for chunk in style.split(";"):
        if ":" in chunk:
            k, v = chunk.split(":", 1)
            props[k.strip().lower()] = v.strip()
    for attr in ("fill", "stroke", "stroke-width", "opacity", "fill-opacity", "fill-rule"):
        val = elem.get(attr)
        if val is not None:
            props[attr] = val.strip()
    return props


def _is_white_paint(val: str | None) -> bool:
    if not val:
        return False
    norm = val.strip().lower()
    if norm in WHITE_TOKENS:
        return True
    m = re.match(r"^#([0-9a-f]{6})$", norm)
    if m:
        r = int(m.group(1)[0:2], 16)
        g = int(m.group(1)[2:4], 16)
        b = int(m.group(1)[4:6], 16)
        return r >= 248 and g >= 248 and b >= 248
    return False


def _extract_shape_subpaths(elem: ET.Element) -> list[tuple[list[tuple[float, float]], bool, bool]]:
    """Extract subpaths as (points, is_closed, has_curves) from SVG shape primitives."""
    tag = _local_tag(elem.tag)
    if tag == "path":
        d = elem.get("d", "")
        has_curves = bool(re.search(r"[CcSsQqTtAa]", d))
        return [(pts, closed, has_curves) for pts, closed in common.parse_svg_path_subpaths(d)]
    if tag == "rect":
        x = float(elem.get("x", 0))
        y = float(elem.get("y", 0))
        w = float(elem.get("width", 0))
        h = float(elem.get("height", 0))
        if w <= 0 or h <= 0:
            return []
        pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
        return [(pts, True, False)]
    if tag in ("polygon", "polyline"):
        raw = elem.get("points", "")
        nums = [float(v) for v in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?", raw)]
        pts = [(nums[i], nums[i + 1]) for i in range(0, len(nums) - 1, 2)]
        return [(pts, tag == "polygon", False)] if len(pts) >= 2 else []
    if tag == "line":
        pts = [
            (float(elem.get("x1", 0)), float(elem.get("y1", 0))),
            (float(elem.get("x2", 0)), float(elem.get("y2", 0))),
        ]
        return [(pts, False, False)]
    if tag == "circle":
        cx = float(elem.get("cx", 0))
        cy = float(elem.get("cy", 0))
        r = float(elem.get("r", 0))
        if r <= 0:
            return []
        pts = [
            (cx + r * math.cos(2 * math.pi * k / 24), cy + r * math.sin(2 * math.pi * k / 24))
            for k in range(24)
        ]
        return [(pts, True, True)]
    if tag == "ellipse":
        cx = float(elem.get("cx", 0))
        cy = float(elem.get("cy", 0))
        rx = float(elem.get("rx", 0))
        ry = float(elem.get("ry", 0))
        if rx <= 0 or ry <= 0:
            return []
        pts = [
            (cx + rx * math.cos(2 * math.pi * k / 24), cy + ry * math.sin(2 * math.pi * k / 24))
            for k in range(24)
        ]
        return [(pts, True, True)]
    return []


def _bbox_contains(outer: tuple[float, float, float, float], inner: tuple[float, float, float, float], tol: float = 0.5) -> bool:
    return (
        inner[0] >= outer[0] - tol
        and inner[1] >= outer[1] - tol
        and inner[2] <= outer[2] + tol
        and inner[3] <= outer[3] + tol
    )


def _unit_vec(a: tuple[float, float], b: tuple[float, float]) -> tuple[float, float] | None:
    dx, dy = b[0] - a[0], b[1] - a[1]
    l = math.hypot(dx, dy)
    if l < 1e-9:
        return None
    return (dx / l, dy / l)


def _estimate_polygon_thickness(pts: list[tuple[float, float]]) -> float:
    """Estimate narrowest local wall thickness of a simple closed polygon.

    Uses both bounding-box short edge and minimum non-adjacent vertex-to-edge
    distance to catch thin bars, slits, and bridges while ignoring outer convex
    chamfer bevels whose two flanking edges are not anti-parallel.
    """
    n = len(pts)
    if n < 3:
        return 0.0
    x0, y0, x1, y1 = common.polygon_bbox(pts)
    best = min(x1 - x0, y1 - y0)

    for i in range(n):
        p = pts[i]
        for j in range(n):
            a = pts[j]
            b = pts[(j + 1) % n]
            if j == i or (j + 1) % n == i:
                continue

            dx, dy = b[0] - a[0], b[1] - a[1]
            l2 = dx * dx + dy * dy
            if l2 < 1e-12:
                continue
            t = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / l2))
            qx, qy = a[0] + t * dx, a[1] + t * dy
            d = math.hypot(p[0] - qx, p[1] - qy)
            if d <= 1e-4 or d >= best:
                continue

            # If the closest point on edge j collapses onto an adjacent vertex of i,
            # p->q is simply a polygon edge (e.g. a 45-deg outer corner chamfer).
            # Only treat it as a thin bar end-cap when the two edges flanking that
            # bridge edge run roughly anti-parallel (dot < -0.5).
            if t <= 1e-4 and j == (i + 1) % n:
                u_before = _unit_vec(pts[(i - 1) % n], pts[i])
                u_after = _unit_vec(a, b)
                if u_before and u_after and (u_before[0] * u_after[0] + u_before[1] * u_after[1]) > -0.5:
                    continue
            elif t >= 1.0 - 1e-4 and (j + 1) % n == (i - 1) % n:
                u_before = _unit_vec(a, b)
                u_after = _unit_vec(pts[i], pts[(i + 1) % n])
                if u_before and u_after and (u_before[0] * u_after[0] + u_before[1] * u_after[1]) > -0.5:
                    continue

            best = d
    return best


def audit_svg(
    svg_path: str | Path,
    fabrication_floor: str = "laser_etch_12mm",
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Run full L2 + L3 audit on a master SVG file."""
    prof = profile or common.load_structured(common.REFS_DIR / "style-profile.yaml")
    floors = prof["fabrication_tolerances"]["floors"]
    floor_spec = floors.get(fabrication_floor, floors["laser_etch_12mm"])

    p = Path(svg_path)
    raw = p.read_text(encoding="utf-8")
    root = ET.fromstring(raw)

    findings: list[dict[str, Any]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    # --- 1. Structure & forbidden tags ---------------------------------------
    counts: dict[str, int] = {}
    for el in root.iter():
        t = _local_tag(el.tag)
        counts[t] = counts.get(t, 0) + 1

    vb_raw = root.get("viewBox")
    vb: list[float] | None = None
    if not vb_raw:
        add("FAIL", "no-viewbox", "Missing viewBox attribute; industrial masters require explicit integer viewBox.")
    else:
        vb_nums = [float(x) for x in re.findall(r"[-+]?(?:\d*\.\d+|\d+\.?)", vb_raw)]
        if len(vb_nums) != 4 or vb_nums[2] <= 0 or vb_nums[3] <= 0:
            add("FAIL", "invalid-viewbox", f"Invalid viewBox '{vb_raw}'.")
        else:
            vb = vb_nums
            if any(abs(v - round(v)) > 1e-6 for v in vb):
                add("INFO", "fractional-viewbox", f"viewBox {vb} has fractional values; prefer integer canvas.")

    live_text = counts.get("text", 0) + counts.get("tspan", 0)
    rasters = counts.get("image", 0)
    filters = counts.get("filter", 0)
    foreign_obj = counts.get("foreignObject", 0)
    gradients = counts.get("linearGradient", 0) + counts.get("radialGradient", 0)

    if live_text:
        add("FAIL", "live-text", f"Contains {live_text} live <text>/<tspan> node(s); outline all glyphs into paths.")
    if rasters:
        add("FAIL", "raster-image", f"Contains {rasters} embedded <image> node(s); master must be pure vector.")
    if filters:
        add("FAIL", "filter", f"Contains {filters} <filter> node(s); filters fail in CAD/CNC/laser/print.")
    if foreign_obj:
        add("FAIL", "foreign-object", f"Contains {foreign_obj} <foreignObject> node(s); not portable.")
    if counts.get("mask", 0):
        add("WARN", "mask", "Uses <mask>; bake into true Boolean paths for CNC/cutters/DXF.")
    if gradients:
        add("WARN", "gradient", f"Contains {gradients} gradient(s); ensure a pure flat 1-bit master also exists.")
    if not counts.get("title", 0):
        add("INFO", "no-title", "Missing <title> metadata element.")
    if re.search(r"\d+\.\d{4,}", raw):
        add("INFO", "excess-precision", "Coordinates with 4+ decimals found; round to <=2 decimals.")
    for meta in ("sodipodi", "inkscape:", "sketch:", "illustrator"):
        if meta in raw.lower():
            add("INFO", "editor-metadata", f"Editor metadata ('{meta}') detected; strip before delivery.")
            break

    # --- 2. Extract shapes, paints, strokes, angles, fake knockouts ----------
    shape_tags = {"path", "rect", "polygon", "polyline", "line", "circle", "ellipse"}
    shapes_meta: list[dict[str, Any]] = []
    near_miss_angles: list[dict[str, Any]] = []
    unexpanded_strokes = 0
    colors_seen: set[str] = set()

    # Ignore elements inside <defs>
    defs_nodes: set[ET.Element] = set()
    for dnode in root.iter():
        if _local_tag(dnode.tag) in ("defs", "clipPath", "mask"):
            for child in dnode.iter():
                defs_nodes.add(child)

    for el in root.iter():
        if el in defs_nodes:
            continue
        tag = _local_tag(el.tag)
        if tag not in shape_tags:
            continue
        props = _parse_style_attr(el)
        fill = props.get("fill", "#000000")
        stroke = props.get("stroke", "none")
        if fill.lower() not in ("none", "transparent") and not fill.startswith("url("):
            colors_seen.add(fill.lower())
        if stroke.lower() not in ("none", "transparent"):
            unexpanded_strokes += 1
            if not stroke.startswith("url("):
                colors_seen.add(stroke.lower())

        subpaths = _extract_shape_subpaths(el)
        if not subpaths:
            continue

        # Check near-miss straight line angles (only on straight segments of non-curved parts)
        if tag in ("rect", "polygon", "polyline", "line") or (
            tag == "path" and not re.search(r"[CcSsQqTtAa]", el.get("d", ""))
        ):
            for pts, closed, _ in subpaths:
                seg_count = len(pts) if closed else len(pts) - 1
                for i in range(seg_count):
                    p1 = pts[i]
                    p2 = pts[(i + 1) % len(pts)]
                    seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
                    if seg_len < 1.0:
                        continue
                    ang = math.degrees(math.atan2(p2[1] - p1[1], p2[0] - p1[0])) % 180.0
                    min_diff = min(abs(ang - ca) for ca in CLEAN_ANGLES)
                    if 0.3 <= min_diff <= 3.0:
                        near_miss_angles.append({"angle_deg": round(ang, 2), "off_by_deg": round(min_diff, 2)})

        all_pts = [pt for pts, _, _ in subpaths for pt in pts]
        if not all_pts:
            continue
        bbox = common.polygon_bbox(all_pts)
        # Skip full-canvas background rectangles when computing mark metrics
        is_bg_rect = False
        if tag == "rect" and vb:
            bw, bh = bbox[2] - bbox[0], bbox[3] - bbox[1]
            if bw >= 0.96 * vb[2] and bh >= 0.96 * vb[3]:
                is_bg_rect = True

        shapes_meta.append(
            {
                "tag": tag,
                "fill": fill,
                "stroke": stroke,
                "is_white": _is_white_paint(fill),
                "is_bg_rect": is_bg_rect,
                "bbox": bbox,
                "subpaths": subpaths,
            }
        )

    if unexpanded_strokes:
        add(
            "WARN",
            "unexpanded-strokes",
            f"{unexpanded_strokes} element(s) use live strokes; convert strokes to closed outlines for CAD/CNC/cutters.",
        )

    if near_miss_angles:
        sample = near_miss_angles[:3]
        add(
            "WARN",
            "near-miss-angles",
            f"{len(near_miss_angles)} segment(s) are 0.3°-3.0° off clean 15° increments (e.g. {sample}); snap vertices to grid.",
        )

    mark_shapes = [s for s in shapes_meta if not s["is_bg_rect"]]

    # --- 3. Fake white knockout detection ------------------------------------
    fake_knockouts = 0
    dark_shapes = [s for s in mark_shapes if not s["is_white"] and s["fill"].lower() != "none"]
    white_shapes = [s for s in mark_shapes if s["is_white"]]
    for ws in white_shapes:
        for ds in dark_shapes:
            if _bbox_contains(ds["bbox"], ws["bbox"]):
                # Confirm at least one vertex of white shape lies strictly inside dark contour
                wpts = ws["subpaths"][0][0]
                cx = sum(p[0] for p in wpts) / len(wpts)
                cy = sum(p[1] for p in wpts) / len(wpts)
                if any(common.point_in_polygon((cx, cy), dp) for dp, closed, _ in ds["subpaths"] if closed):
                    fake_knockouts += 1
                    break

    if fake_knockouts:
        add(
            "FAIL",
            "white-fake-knockout",
            f"Detected {fake_knockouts} white shape(s) painted atop darker fills; use true compound paths / Boolean cutouts.",
        )

    # --- 4. L3 Physical fabrication tolerances & stencil topology ------------
    all_mark_pts = [pt for s in mark_shapes for pts, _, _ in s["subpaths"] for pt in pts]
    if not all_mark_pts:
        add("FAIL", "empty-mark", "No visible mark geometry found.")
        return {
            "status": "FAIL",
            "file": p.name,
            "fabrication_floor": fabrication_floor,
            "findings": findings,
        }

    mx0, my0, mx1, my1 = common.polygon_bbox(all_mark_pts)
    mark_span = max(mx1 - mx0, my1 - my0, 1e-6)

    # Collect all closed loops across mark shapes
    closed_loops: list[tuple[list[tuple[float, float]], int]] = []  # (pts, shape_idx)
    for si, s in enumerate(mark_shapes):
        for pts, closed, _ in s["subpaths"]:
            if closed and len(pts) >= 3:
                closed_loops.append((pts, si))

    # Containment depth for every closed loop
    depths: list[int] = []
    for idx_a, (poly_a, _) in enumerate(closed_loops):
        test_pt = poly_a[0]
        depth = 0
        for idx_b, (poly_b, _) in enumerate(closed_loops):
            if idx_a == idx_b:
                continue
            if common.point_in_polygon(test_pt, poly_b):
                depth += 1
        depths.append(depth)

    # In cutout_stencil mode, any closed loop at depth >= 1 is a detached interior island
    unbridged_islands = sum(1 for d in depths if d >= 1)
    if floor_spec.get("stencil_required") and unbridged_islands > 0:
        add(
            "FAIL",
            "unbridged-stencil-island",
            f"Found {unbridged_islands} enclosed interior void(s)/island(s) without structural stencil bridge (>= 1/18).",
        )

    # Estimate min feature thickness ratio and min inter-shape/hole gap ratio
    min_feature_px = mark_span
    for poly, _ in closed_loops:
        t = _estimate_polygon_thickness(poly)
        if 1e-3 < t < min_feature_px:
            min_feature_px = t

    min_gap_px = mark_span
    for i in range(len(closed_loops)):
        for j in range(i + 1, len(closed_loops)):
            d = common.polygon_min_distance(closed_loops[i][0], closed_loops[j][0])
            if 1e-3 < d < min_gap_px:
                min_gap_px = d

    min_feature_ratio = round(min_feature_px / mark_span, 4)
    min_gap_ratio = round(min_gap_px / mark_span, 4) if len(closed_loops) > 1 else 1.0

    req_feat = floor_spec["min_feature_ratio"]
    req_gap = floor_spec["min_gap_ratio"]

    if min_feature_ratio < req_feat:
        add(
            "FAIL",
            "min-feature-violation",
            f"Minimum feature ratio {min_feature_ratio:.4f} < required {req_feat:.4f} for '{fabrication_floor}'.",
        )
    if len(closed_loops) > 1 and min_gap_ratio < req_gap:
        add(
            "FAIL",
            "min-gap-violation",
            f"Minimum gap ratio {min_gap_ratio:.4f} < required {req_gap:.4f} for '{fabrication_floor}'.",
        )

    fail_count = sum(1 for f in findings if f["level"] == "FAIL")
    warn_count = sum(1 for f in findings if f["level"] == "WARN")

    return {
        "status": "PASS" if fail_count == 0 else "FAIL",
        "file": p.name,
        "fabrication_floor": fabrication_floor,
        "viewBox": vb,
        "mark_bbox": [round(mx0, 2), round(my0, 2), round(mx1, 2), round(my1, 2)],
        "mark_span": round(mark_span, 2),
        "shape_count": len(mark_shapes),
        "closed_loop_count": len(closed_loops),
        "distinct_colors": sorted(colors_seen),
        "live_text": live_text,
        "rasters": rasters,
        "filters": filters,
        "foreign_objects": foreign_obj,
        "fake_knockouts": fake_knockouts,
        "near_miss_angles": len(near_miss_angles),
        "unexpanded_strokes": unexpanded_strokes,
        "unbridged_islands": unbridged_islands,
        "min_feature_ratio": min_feature_ratio,
        "required_feature_ratio": req_feat,
        "min_gap_ratio": min_gap_ratio,
        "required_gap_ratio": req_gap,
        "fails": fail_count,
        "warnings": warn_count,
        "findings": findings,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit SVG against L2 geometry & L3 fabrication rules.")
    parser.add_argument("svg", help="Path to master SVG file.")
    parser.add_argument(
        "--floor",
        default="laser_etch_12mm",
        help="Fabrication floor from style-profile.yaml (default: laser_etch_12mm).",
    )
    parser.add_argument("--out", help="Optional output JSON report path.")
    args = parser.parse_args()

    report = audit_svg(args.svg, fabrication_floor=args.floor)
    out = common.dump_json(report, args.out)
    print(out, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
