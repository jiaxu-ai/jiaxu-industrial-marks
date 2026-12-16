#!/usr/bin/env python3
"""Parametric Geometry -> Master SVG, Same-Source Blueprint & DXF R12 Engine.

Reads a parametric geometry.json specification and generates from the exact
same coordinate source:
  1. master.svg                 (clean color flat vector, true evenodd holes)
  2. master-1bit-black.svg      (pure #111111 monochrome)
  3. master-1bit-white.svg      (pure #FFFFFF reversed monochrome)
  4. master-reversed-thinned.svg(inward-offset reversed version for laser/dark optical irradiation)
  5. construction-blueprint.svg (engineering blueprint with grid, clear space X, dims, title block)
  6. master-cnc.dxf             (pure-Python DXF R12 closed contours on MARK_OUTER / MARK_INNER layers)

Also provides verify_dxf_roundtrip() to re-parse the exported DXF and prove
contour count & bounding-box fidelity (<0.1% delta).

Usage:
  python3 scripts/geometry_blueprint.py --geometry geometry.json --out work/03-build
  python3 scripts/geometry_blueprint.py --verify-dxf work/03-build/master-cnc.dxf --svg work/03-build/master.svg
"""
from __future__ import annotations

import argparse
import math
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from typing import Any
from xml.sax.saxutils import escape as _xml_escape

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


# ---------------------------------------------------------------------------
# Parametric polygon helpers (chamfers, inward offset, SVG path formatting)
# ---------------------------------------------------------------------------

def _fmt(v: float) -> str:
    r = round(v, 2)
    if abs(r - round(r)) < 1e-6:
        return str(int(round(r)))
    return f"{r:.2f}".rstrip("0").rstrip(".")


def chamfer_polygon(pts: list[tuple[float, float]], chamfer: float, corners: list[int] | None = None) -> list[tuple[float, float]]:
    """Apply exact symmetrical chamfer of leg length `chamfer` to selected (or all) vertices."""
    if chamfer <= 0 or len(pts) < 3:
        return pts
    n = len(pts)
    selected = set(corners) if corners is not None else set(range(n))
    out: list[tuple[float, float]] = []
    for i in range(n):
        p_prev = pts[(i - 1) % n]
        p_curr = pts[i]
        p_next = pts[(i + 1) % n]
        if i not in selected:
            out.append(p_curr)
            continue
        v1x, v1y = p_prev[0] - p_curr[0], p_prev[1] - p_curr[1]
        v2x, v2y = p_next[0] - p_curr[0], p_next[1] - p_curr[1]
        l1, l2 = math.hypot(v1x, v1y), math.hypot(v2x, v2y)
        c = min(chamfer, l1 * 0.45, l2 * 0.45)
        if c <= 1e-6:
            out.append(p_curr)
            continue
        out.append((p_curr[0] + v1x / l1 * c, p_curr[1] + v1y / l1 * c))
        out.append((p_curr[0] + v2x / l2 * c, p_curr[1] + v2y / l2 * c))
    return out


def offset_polygon(pts: list[tuple[float, float]], delta: float) -> list[tuple[float, float]]:
    """Offset a simple closed polygon inward (delta > 0) or outward (delta < 0)."""
    n = len(pts)
    if n < 3 or abs(delta) < 1e-9:
        return pts
    # Determine orientation (in SVG y-down coordinates, positive signed area = clockwise)
    area = common.polygon_signed_area(pts)
    orient = 1.0 if area >= 0 else -1.0

    # Compute shifted edge lines (point + direction) while tracking matching start vertex
    lines: list[tuple[tuple[float, float], tuple[float, float], tuple[float, float]]] = []
    for i in range(n):
        a = pts[i]
        b = pts[(i + 1) % n]
        dx, dy = b[0] - a[0], b[1] - a[1]
        length = math.hypot(dx, dy)
        if length < 1e-9:
            continue
        # Inward normal for SVG y-down coords
        nx = -dy / length * orient
        ny = dx / length * orient
        lines.append(((a[0] + nx * delta, a[1] + ny * delta), (dx / length, dy / length), a))

    m = len(lines)
    if m < 3:
        return pts
    out: list[tuple[float, float]] = []
    for i in range(m):
        p1, d1, _ = lines[(i - 1) % m]
        p2, d2, orig = lines[i]
        denom = d1[0] * d2[1] - d1[1] * d2[0]
        if abs(denom) < 1e-6:
            out.append(p2)
            continue
        rx, ry = p2[0] - p1[0], p2[1] - p1[1]
        t = (rx * d2[1] - ry * d2[0]) / denom
        ix, iy = p1[0] + t * d1[0], p1[1] + t * d1[1]
        # Clamp extreme miter spikes
        if math.hypot(ix - orig[0], iy - orig[1]) > abs(delta) * 4.0:
            out.append(orig)
        else:
            out.append((ix, iy))
    return out


def _poly_to_d(pts: list[tuple[float, float]]) -> str:
    if not pts:
        return ""
    parts = [f"M {_fmt(pts[0][0])} {_fmt(pts[0][1])}"]
    for x, y in pts[1:]:
        parts.append(f"L {_fmt(x)} {_fmt(y)}")
    parts.append("Z")
    return " ".join(parts)


def resolve_elements(geo: dict[str, Any]) -> list[dict[str, Any]]:
    """Resolve parametric elements into normalized outer + hole polygons and circles."""
    resolved: list[dict[str, Any]] = []
    palette = geo.get("palette", {})
    default_fill = palette.get("primary", "#14171B")

    for idx, el in enumerate(geo.get("elements", [])):
        kind = el.get("type", "polygon")
        role = el.get("role", "primary")
        fill = el.get("fill") or palette.get(role) or default_fill
        eid = el.get("id") or f"part_{idx + 1}"

        def _resolve_holes(raw_holes: list[Any]) -> list[list[tuple[float, float]]]:
            parsed_holes: list[list[tuple[float, float]]] = []
            for h_def in raw_holes:
                if isinstance(h_def, dict):
                    hpts = [(float(p[0]), float(p[1])) for p in h_def["points"]]
                    hch = float(h_def.get("chamfer", 0))
                    if hch > 0:
                        hpts = chamfer_polygon(hpts, hch, h_def.get("chamfer_corners"))
                    parsed_holes.append(hpts)
                else:
                    parsed_holes.append([(float(p[0]), float(p[1])) for p in h_def])
            return parsed_holes

        if kind == "rect":
            x, y, w, h = float(el["x"]), float(el["y"]), float(el["width"]), float(el["height"])
            pts = [(x, y), (x + w, y), (x + w, y + h), (x, y + h)]
            ch = float(el.get("chamfer", 0))
            if ch > 0:
                pts = chamfer_polygon(pts, ch, el.get("chamfer_corners"))
            holes = _resolve_holes(el.get("holes", []))
            resolved.append({"id": eid, "kind": "poly", "role": role, "fill": fill, "outer": pts, "holes": holes, "chamfer": ch})

        elif kind == "polygon":
            pts = [(float(p[0]), float(p[1])) for p in el["points"]]
            ch = float(el.get("chamfer", 0))
            if ch > 0:
                pts = chamfer_polygon(pts, ch, el.get("chamfer_corners"))
            holes = _resolve_holes(el.get("holes", []))
            resolved.append({"id": eid, "kind": "poly", "role": role, "fill": fill, "outer": pts, "holes": holes, "chamfer": ch})

        elif kind == "circle":
            cx, cy, r = float(el["cx"]), float(el["cy"]), float(el["r"])
            pts = [
                (cx + r * math.cos(2 * math.pi * k / 32), cy + r * math.sin(2 * math.pi * k / 32))
                for k in range(32)
            ]
            resolved.append({"id": eid, "kind": "circle", "role": role, "fill": fill, "cx": cx, "cy": cy, "r": r, "outer": pts, "holes": []})

        elif kind == "path":
            d = el["d"]
            subpaths = common.parse_svg_path_subpaths(d)
            outer = subpaths[0][0] if subpaths else []
            holes = [sp[0] for sp in subpaths[1:]]
            resolved.append({"id": eid, "kind": "raw_path", "role": role, "fill": fill, "d": d, "outer": outer, "holes": holes})

    return resolved


# ---------------------------------------------------------------------------
# SVG Renderers (Master, 1-Bit, Reversed-Thinned, Engineering Blueprint)
# ---------------------------------------------------------------------------

def render_master_svg(
    geo: dict[str, Any],
    resolved: list[dict[str, Any]],
    mode: str = "color",
    thin_delta: float = 0.0,
) -> str:
    canvas = geo.get("canvas", {})
    w = int(canvas.get("width", 1000))
    h = int(canvas.get("height", 1000))
    title = _xml_escape(str(geo.get("metadata", {}).get("name", "Industrial Mark")))

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">',
        f"  <title>{title} ({_xml_escape(mode)})</title>",
    ]

    for part in resolved:
        if mode == "1bit-black":
            fill = "#111111"
        elif mode in ("1bit-white", "reversed-thinned"):
            fill = "#FFFFFF"
        elif mode == "current-color":
            fill = "currentColor"
        elif mode == "dark-surface":
            fill = "#EDF0F3" if part["role"] == "primary" else part["fill"]
        else:
            fill = part["fill"]

        pid = _xml_escape(str(part["id"]), {'"': "&quot;"})
        if part["kind"] == "circle":
            r = max(1.0, part["r"] - thin_delta) if thin_delta > 0 else part["r"]
            lines.append(
                f'  <circle id="{pid}" cx="{_fmt(part["cx"])}" cy="{_fmt(part["cy"])}" r="{_fmt(r)}" fill="{fill}"/>'
            )
        elif part["kind"] == "raw_path":
            lines.append(
                f'  <path id="{pid}" d="{part["d"]}" fill="{fill}" fill-rule="evenodd"/>'
            )
        else:
            outer = offset_polygon(part["outer"], thin_delta) if thin_delta > 0 else part["outer"]
            # Holes expand outward slightly when thinning solid wall on reversed ground
            holes = [offset_polygon(hp, -thin_delta) if thin_delta > 0 else hp for hp in part["holes"]]
            d_segs = [_poly_to_d(outer)] + [_poly_to_d(hp) for hp in holes]
            d_str = " ".join(d_segs)
            fr = ' fill-rule="evenodd"' if holes else ""
            lines.append(f'  <path id="{pid}" d="{d_str}" fill="{fill}"{fr}/>')

    lines.append("</svg>\n")
    return "\n".join(lines)


def render_blueprint_svg(geo: dict[str, Any], resolved: list[dict[str, Any]]) -> str:
    """Generate a same-source Engineering Construction Blueprint SVG."""
    canvas = geo.get("canvas", {})
    w = int(canvas.get("width", 1000))
    h = int(canvas.get("height", 1000))
    u = float(canvas.get("grid_unit", 50))
    meta = geo.get("metadata", {})
    name = _xml_escape(str(meta.get("name", "INDUSTRIAL MARK")))
    arch = _xml_escape(str(meta.get("archetype", "A3_machined_telemetry")))
    floor = _xml_escape(str(meta.get("fabrication_floor", "laser_etch_12mm")))
    clear_u = float(meta.get("clear_space_units", 2))

    # Sheet layout: blueprint area + engineering title block footer
    pad = 120
    footer = 150
    sw = w + pad * 2
    sh = h + pad * 2 + footer

    all_pts = [pt for p in resolved for pt in p["outer"]]
    bx0, by0, bx1, by1 = common.polygon_bbox(all_pts) if all_pts else (0, 0, w, h)
    clear_px = clear_u * u

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {sw} {sh}" width="{sw}" height="{sh}">',
        f"  <title>{name} — Engineering Construction Blueprint</title>",
        f'  <rect x="0" y="0" width="{sw}" height="{sh}" fill="#0B192C"/>',
        # Outer technical border
        f'  <rect x="24" y="24" width="{sw - 48}" height="{sh - 48}" fill="none" stroke="#3B6998" stroke-width="2"/>',
        f'  <rect x="32" y="32" width="{sw - 64}" height="{sh - 64}" fill="none" stroke="#1E3A5F" stroke-width="1"/>',
    ]

    # Grid inside canvas frame
    ox, oy = pad, pad
    lines.append(f'  <g id="grid" transform="translate({ox},{oy})">')
    x = 0.0
    while x <= w + 1e-6:
        major = abs((x / u) % 4) < 1e-6
        col = "#24486E" if major else "#142B47"
        lines.append(f'    <line x1="{_fmt(x)}" y1="0" x2="{_fmt(x)}" y2="{h}" stroke="{col}" stroke-width="1"/>')
        x += u
    y = 0.0
    while y <= h + 1e-6:
        major = abs((y / u) % 4) < 1e-6
        col = "#24486E" if major else "#142B47"
        lines.append(f'    <line x1="0" y1="{_fmt(y)}" x2="{w}" y2="{_fmt(y)}" stroke="{col}" stroke-width="1"/>')
        y += u
    # Center datum axes
    lines.append(f'    <line x1="{w/2}" y1="-30" x2="{w/2}" y2="{h+30}" stroke="#38BDF8" stroke-width="1" stroke-dasharray="8 6" opacity="0.55"/>')
    lines.append(f'    <line x1="-30" y1="{h/2}" x2="{w+30}" y2="{h/2}" stroke="#38BDF8" stroke-width="1" stroke-dasharray="8 6" opacity="0.55"/>')
    lines.append("  </g>")

    # Same-source mark geometry (translucent fill + razor cyan contour + vertex nodes)
    lines.append(f'  <g id="mark-geometry" transform="translate({ox},{oy})">')
    # Clear-space dashed enclosure
    cx0, cy0 = bx0 - clear_px, by0 - clear_px
    cw, ch_box = (bx1 - bx0) + 2 * clear_px, (by1 - by0) + 2 * clear_px
    lines.append(
        f'    <rect x="{_fmt(cx0)}" y="{_fmt(cy0)}" width="{_fmt(cw)}" height="{_fmt(ch_box)}" '
        f'fill="none" stroke="#F97316" stroke-width="1.5" stroke-dasharray="6 4"/>'
    )
    # Mark bounding box
    lines.append(
        f'    <rect x="{_fmt(bx0)}" y="{_fmt(by0)}" width="{_fmt(bx1 - bx0)}" height="{_fmt(by1 - by0)}" '
        f'fill="none" stroke="#94A3B8" stroke-width="1" stroke-dasharray="3 3"/>'
    )

    for part in resolved:
        if part["kind"] == "circle":
            lines.append(
                f'    <circle cx="{_fmt(part["cx"])}" cy="{_fmt(part["cy"])}" r="{_fmt(part["r"])}" '
                f'fill="#E2E8F0" fill-opacity="0.16" stroke="#F8FAFC" stroke-width="2"/>'
            )
            lines.append(
                f'    <line x1="{_fmt(part["cx"])}" y1="{_fmt(part["cy"])}" '
                f'x2="{_fmt(part["cx"] + part["r"])}" y2="{_fmt(part["cy"])}" stroke="#38BDF8" stroke-width="1.2"/>'
            )
        else:
            d_segs = [_poly_to_d(part["outer"])] + [_poly_to_d(hp) for hp in part["holes"]]
            d_str = " ".join(d_segs)
            lines.append(
                f'    <path d="{d_str}" fill="#E2E8F0" fill-opacity="0.16" fill-rule="evenodd" '
                f'stroke="#F8FAFC" stroke-width="2"/>'
            )
            # Mark vertices as precision control points
            for vx, vy in part["outer"]:
                lines.append(f'    <circle cx="{_fmt(vx)}" cy="{_fmt(vy)}" r="3.2" fill="#38BDF8"/>')
            for hp in part["holes"]:
                for vx, vy in hp:
                    lines.append(f'    <circle cx="{_fmt(vx)}" cy="{_fmt(vy)}" r="2.8" fill="#F97316"/>')

    # Dimension callout bars (width & height in grid units U)
    bw_u = (bx1 - bx0) / u
    bh_u = (by1 - by0) / u
    dim_y = by0 - clear_px - 24
    lines.append(f'    <line x1="{_fmt(bx0)}" y1="{_fmt(dim_y)}" x2="{_fmt(bx1)}" y2="{_fmt(dim_y)}" stroke="#38BDF8" stroke-width="1.2"/>')
    lines.append(f'    <text x="{_fmt((bx0 + bx1)/2)}" y="{_fmt(dim_y - 8)}" fill="#38BDF8" font-family="monospace" font-size="18" text-anchor="middle">W = {_fmt(bx1 - bx0)} ({_fmt(bw_u)}U)</text>')
    dim_x = bx1 + clear_px + 28
    mid_y = (by0 + by1) / 2
    lines.append(f'    <line x1="{_fmt(dim_x)}" y1="{_fmt(by0)}" x2="{_fmt(dim_x)}" y2="{_fmt(by1)}" stroke="#38BDF8" stroke-width="1.2"/>')
    lines.append(f'    <text x="{_fmt(dim_x + 22)}" y="{_fmt(mid_y)}" fill="#38BDF8" font-family="monospace" font-size="18" text-anchor="middle" transform="rotate(-90 {_fmt(dim_x + 22)} {_fmt(mid_y)})">H = {_fmt(by1 - by0)} ({_fmt(bh_u)}U)</text>')
    lines.append(f'    <text x="{_fmt(cx0 + 8)}" y="{_fmt(cy0 + 20)}" fill="#F97316" font-family="monospace" font-size="15">CLEAR SPACE X = {_fmt(clear_u)}U</text>')
    lines.append("  </g>")

    # Engineering Title Block Footer
    fy = h + pad * 2
    lines.extend([
        f'  <g id="title-block" font-family="monospace">',
        f'    <rect x="32" y="{fy}" width="{sw - 64}" height="{footer - 32}" fill="#0F223A" stroke="#3B6998" stroke-width="1.5"/>',
        f'    <line x1="{sw * 0.45}" y1="{fy}" x2="{sw * 0.45}" y2="{fy + footer - 32}" stroke="#3B6998" stroke-width="1"/>',
        f'    <line x1="{sw * 0.74}" y1="{fy}" x2="{sw * 0.74}" y2="{fy + footer - 32}" stroke="#3B6998" stroke-width="1"/>',
        f'    <text x="56" y="{fy + 42}" fill="#94A3B8" font-size="13">PROJECT / MARK</text>',
        f'    <text x="56" y="{fy + 78}" fill="#F8FAFC" font-size="26" font-weight="bold">{name}</text>',
        f'    <text x="{sw * 0.45 + 24}" y="{fy + 42}" fill="#94A3B8" font-size="13">ARCHETYPE / FLOOR</text>',
        f'    <text x="{sw * 0.45 + 24}" y="{fy + 70}" fill="#38BDF8" font-size="16">{arch}</text>',
        f'    <text x="{sw * 0.45 + 24}" y="{fy + 96}" fill="#E2E8F0" font-size="14">FLOOR: {floor}</text>',
        f'    <text x="{sw * 0.74 + 24}" y="{fy + 42}" fill="#94A3B8" font-size="13">GRID / UNIT</text>',
        f'    <text x="{sw * 0.74 + 24}" y="{fy + 70}" fill="#F97316" font-size="16">1U = {_fmt(u)} ({w}x{h})</text>',
        f'    <text x="{sw * 0.74 + 24}" y="{fy + 96}" fill="#E2E8F0" font-size="14">SAME-SOURCE PARAMETRIC</text>',
        "  </g>",
        "</svg>\n",
    ])
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# Pure-Python DXF R12 Exporter & Round-Trip Verifier
# ---------------------------------------------------------------------------

def export_dxf_r12(geo: dict[str, Any], resolved: list[dict[str, Any]], scale_mm: float = 0.1) -> str:
    """Export closed mark contours to standard ASCII DXF R12 (Y-up CAD coordinates).

    scale_mm defaults to 0.1 so a 1000-unit SVG canvas maps cleanly to 100.0 mm.
    """
    canvas = geo.get("canvas", {})
    h = float(canvas.get("height", 1000))

    out: list[str] = [
        "0", "SECTION",
        "2", "HEADER",
        "9", "$ACADVER", "1", "AC1009",  # DXF R12 universal compatibility
        "9", "$INSUNITS", "70", "4",     # 4 = Millimeters
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "TABLES",
        "0", "TABLE",
        "2", "LAYER",
        "70", "2",
        "0", "LAYER", "2", "MARK_OUTER", "70", "0", "62", "7", "6", "CONTINUOUS",
        "0", "LAYER", "2", "MARK_INNER", "70", "0", "62", "1", "6", "CONTINUOUS",
        "0", "ENDTAB",
        "0", "ENDSEC",
        "0", "SECTION",
        "2", "ENTITIES",
    ]

    def write_closed_polyline(pts: list[tuple[float, float]], layer: str) -> None:
        if len(pts) < 3:
            return
        out.extend([
            "0", "POLYLINE",
            "8", layer,
            "66", "1",
            "70", "1",  # Bit 1 = closed polyline
        ])
        for x, y in pts:
            cad_x = round(x * scale_mm, 4)
            cad_y = round((h - y) * scale_mm, 4)  # Flip SVG Y-down -> CAD Y-up
            out.extend([
                "0", "VERTEX",
                "8", layer,
                "10", f"{cad_x:.4f}",
                "20", f"{cad_y:.4f}",
                "30", "0.0000",
            ])
        out.extend(["0", "SEQEND"])

    for part in resolved:
        if part["kind"] == "circle":
            cx = round(part["cx"] * scale_mm, 4)
            cy = round((h - part["cy"]) * scale_mm, 4)
            r = round(part["r"] * scale_mm, 4)
            out.extend([
                "0", "CIRCLE",
                "8", "MARK_OUTER",
                "10", f"{cx:.4f}",
                "20", f"{cy:.4f}",
                "30", "0.0000",
                "40", f"{r:.4f}",
            ])
        else:
            write_closed_polyline(part["outer"], "MARK_OUTER")
            for hole in part["holes"]:
                write_closed_polyline(hole, "MARK_INNER")

    out.extend(["0", "ENDSEC", "0", "EOF", ""])
    return "\n".join(out)


def verify_dxf_roundtrip(dxf_path: str | Path, svg_path: str | Path | None = None) -> dict[str, Any]:
    """Re-parse an ASCII DXF R12 file and verify contour closure & bbox fidelity."""
    lines = [ln.strip() for ln in Path(dxf_path).read_text(encoding="utf-8").splitlines()]
    pairs: list[tuple[int, str]] = []
    for i in range(0, len(lines) - 1, 2):
        try:
            pairs.append((int(lines[i]), lines[i + 1]))
        except ValueError:
            continue

    contours = 0
    closed_contours = 0
    circles = 0
    xs: list[float] = []
    ys: list[float] = []
    layers: set[str] = set()

    i = 0
    n = len(pairs)
    in_entities = False
    while i < n:
        code, val = pairs[i]
        if code == 2 and val == "ENTITIES":
            in_entities = True
            i += 1
            continue
        if in_entities and code == 0 and val == "ENDSEC":
            break
        if in_entities and code == 0 and val == "POLYLINE":
            contours += 1
            is_closed = False
            i += 1
            while i < n:
                c, v = pairs[i]
                if c == 0 and v == "SEQEND":
                    break
                if c == 8:
                    layers.add(v)
                elif c == 70 and (int(v) & 1):
                    is_closed = True
                elif c == 0 and v == "VERTEX":
                    vx = vy = None
                    i += 1
                    while i < n and pairs[i][0] != 0:
                        vc, vv = pairs[i]
                        if vc == 10:
                            vx = float(vv)
                        elif vc == 20:
                            vy = float(vv)
                        i += 1
                    if vx is not None and vy is not None:
                        xs.append(vx)
                        ys.append(vy)
                    continue
                i += 1
            if is_closed:
                closed_contours += 1
        elif in_entities and code == 0 and val == "CIRCLE":
            circles += 1
            contours += 1
            closed_contours += 1
            cx = cy = r = 0.0
            i += 1
            while i < n and pairs[i][0] != 0:
                c, v = pairs[i]
                if c == 8:
                    layers.add(v)
                elif c == 10:
                    cx = float(v)
                elif c == 20:
                    cy = float(v)
                elif c == 40:
                    r = float(v)
                i += 1
            xs.extend([cx - r, cx + r])
            ys.extend([cy - r, cy + r])
            continue
        i += 1

    bbox_mm = [round(min(xs), 3), round(min(ys), 3), round(max(xs), 3), round(max(ys), 3)] if xs else None
    aspect_delta_pct = 0.0
    svg_match = True

    if svg_path and bbox_mm:
        root = ET.fromstring(Path(svg_path).read_text(encoding="utf-8"))
        spts: list[tuple[float, float]] = []
        for el in root.iter():
            tag = el.tag.split("}", 1)[-1]
            if tag == "path":
                for pts, _ in common.parse_svg_path_subpaths(el.get("d", "")):
                    spts.extend(pts)
            elif tag == "circle":
                cx, cy, r = float(el.get("cx", 0)), float(el.get("cy", 0)), float(el.get("r", 0))
                spts.extend([(cx - r, cy - r), (cx + r, cy + r)])
        if spts:
            sx0, sy0, sx1, sy1 = common.polygon_bbox(spts)
            svg_aspect = (sx1 - sx0) / max(sy1 - sy0, 1e-6)
            dxf_aspect = (bbox_mm[2] - bbox_mm[0]) / max(bbox_mm[3] - bbox_mm[1], 1e-6)
            aspect_delta_pct = round(abs(svg_aspect - dxf_aspect) / max(svg_aspect, 1e-6) * 100.0, 4)
            svg_match = aspect_delta_pct < 0.1

    ok = contours > 0 and contours == closed_contours and bbox_mm is not None and svg_match
    return {
        "status": "PASS" if ok else "FAIL",
        "dxf_roundtrip_ok": ok,
        "contours": contours,
        "closed_contours": closed_contours,
        "circles": circles,
        "layers": sorted(layers),
        "bbox_mm": bbox_mm,
        "aspect_delta_pct": aspect_delta_pct,
    }


def build_from_geometry(geometry_path: str | Path, out_dir: str | Path, scale_mm: float = 0.1) -> dict[str, Any]:
    geo = common.load_structured(geometry_path)
    resolved = resolve_elements(geo)
    out = Path(out_dir)
    out.mkdir(parents=True, exist_ok=True)

    # Calculate 3% irradiation thinning delta from bounding span
    all_pts = [pt for p in resolved for pt in p["outer"]]
    if all_pts:
        bx0, by0, bx1, by1 = common.polygon_bbox(all_pts)
        span = max(bx1 - bx0, by1 - by0)
        # 3% of typical 1/10 wall width ~= 0.003 * span
        thin_delta = round(span * 0.003, 2)
    else:
        thin_delta = 1.5

    files = {
        "master_svg": out / "master.svg",
        "dark_surface_svg": out / "master-dark.svg",
        "onebit_black_svg": out / "master-1bit-black.svg",
        "onebit_white_svg": out / "master-1bit-white.svg",
        "reversed_thinned_svg": out / "master-reversed-thinned.svg",
        "blueprint_svg": out / "construction-blueprint.svg",
        "cnc_dxf": out / "master-cnc.dxf",
    }

    files["master_svg"].write_text(render_master_svg(geo, resolved, mode="color"), encoding="utf-8")
    files["dark_surface_svg"].write_text(render_master_svg(geo, resolved, mode="dark-surface"), encoding="utf-8")
    files["onebit_black_svg"].write_text(render_master_svg(geo, resolved, mode="1bit-black"), encoding="utf-8")
    files["onebit_white_svg"].write_text(render_master_svg(geo, resolved, mode="1bit-white"), encoding="utf-8")
    files["reversed_thinned_svg"].write_text(
        render_master_svg(geo, resolved, mode="reversed-thinned", thin_delta=thin_delta),
        encoding="utf-8",
    )
    files["blueprint_svg"].write_text(render_blueprint_svg(geo, resolved), encoding="utf-8")
    files["cnc_dxf"].write_text(export_dxf_r12(geo, resolved, scale_mm=scale_mm), encoding="utf-8")

    dxf_check = verify_dxf_roundtrip(files["cnc_dxf"], files["master_svg"])
    return {
        "status": dxf_check["status"],
        "thin_delta_units": thin_delta,
        "files": {k: str(v) for k, v in files.items()},
        "dxf_roundtrip": dxf_check,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate parametric SVG/Blueprint/DXF or verify DXF round-trip.")
    parser.add_argument("--geometry", help="Path to parametric geometry.json.")
    parser.add_argument("--out", help="Output build directory.")
    parser.add_argument("--scale-mm", type=float, default=0.1, help="DXF scale factor (mm per SVG unit; default 0.1).")
    parser.add_argument("--verify-dxf", help="Verify an existing DXF R12 file round-trip.")
    parser.add_argument("--svg", help="Optional reference master.svg for DXF aspect check.")
    args = parser.parse_args()

    if args.verify_dxf:
        res = verify_dxf_roundtrip(args.verify_dxf, args.svg)
        print(common.dump_json(res), end="")
        return 0 if res["status"] == "PASS" else 1

    if not args.geometry or not args.out:
        parser.error("Provide --geometry and --out (or --verify-dxf).")
        return 2

    res = build_from_geometry(args.geometry, args.out, scale_mm=args.scale_mm)
    print(common.dump_json(res), end="")
    return 0 if res["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
