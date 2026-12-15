#!/usr/bin/env python3
"""Shared utilities for jiaxu-industrial-marks scripts.

Keeps dependencies minimal (Python stdlib + PyYAML if installed) and avoids
writing __pycache__ clutter inside the skill directory.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True

SCRIPTS_DIR = Path(__file__).resolve().parent
SKILL_ROOT = SCRIPTS_DIR.parent
REFS_DIR = SKILL_ROOT / "references"
TEMPLATES_DIR = SKILL_ROOT / "assets" / "templates"


def load_structured(path: str | Path) -> Any:
    """Load JSON or YAML file into Python objects."""
    p = Path(path)
    text = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json":
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError as exc:
        raise RuntimeError(
            f"PyYAML is required to load {p.name}. Install with: pip install pyyaml"
        ) from exc
    return yaml.safe_load(text)


def dump_json(data: Any, path: str | Path | None = None) -> str:
    """Serialize data as stable, readable JSON and optionally write to disk."""
    out = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if path is not None:
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")
    return out


# ---------------------------------------------------------------------------
# SVG path & polygon geometry helpers
# ---------------------------------------------------------------------------

_PATH_TOKEN_RE = re.compile(
    r"[MmLlHhVvCcSsQqTtAaZz]|[-+]?(?:\d*\.\d+|\d+\.?)(?:[eE][-+]?\d+)?"
)


def parse_svg_path_subpaths(d: str) -> list[tuple[list[tuple[float, float]], bool]]:
    """Parse an SVG path 'd' attribute into sampled polygonal subpaths.

    Returns a list of (points, is_closed) tuples. Straight segments preserve
    exact vertices; curves/arcs are sampled densely enough for accurate bbox,
    containment, and gap checks.
    """
    tokens = _PATH_TOKEN_RE.findall(d or "")
    idx = 0
    n = len(tokens)
    subpaths: list[tuple[list[tuple[float, float]], bool]] = []
    cur_pts: list[tuple[float, float]] = []
    cx, cy = 0.0, 0.0
    sx, sy = 0.0, 0.0
    cmd = ""
    last_ctrl: tuple[float, float] | None = None

    def is_cmd(tok: str) -> bool:
        return len(tok) == 1 and tok.isalpha()

    def next_float() -> float:
        nonlocal idx
        val = float(tokens[idx])
        idx += 1
        return val

    def finish_subpath(closed: bool) -> None:
        nonlocal cur_pts
        if cur_pts:
            # Remove consecutive duplicate points
            dedup = [cur_pts[0]]
            for pt in cur_pts[1:]:
                if math.hypot(pt[0] - dedup[-1][0], pt[1] - dedup[-1][1]) > 1e-6:
                    dedup.append(pt)
            if closed and len(dedup) > 1 and math.hypot(dedup[0][0] - dedup[-1][0], dedup[0][1] - dedup[-1][1]) < 1e-6:
                dedup.pop()
            if dedup:
                subpaths.append((dedup, closed))
            cur_pts = []

    while idx < n:
        if is_cmd(tokens[idx]):
            cmd = tokens[idx]
            idx += 1
        elif not cmd:
            break

        if cmd in ("M", "m"):
            finish_subpath(False)
            x, y = next_float(), next_float()
            if cmd == "m":
                cx += x
                cy += y
            else:
                cx, cy = x, y
            sx, sy = cx, cy
            cur_pts = [(cx, cy)]
            last_ctrl = None
            cmd = "L" if cmd == "M" else "l"
        elif cmd in ("L", "l"):
            x, y = next_float(), next_float()
            if cmd == "l":
                cx += x
                cy += y
            else:
                cx, cy = x, y
            cur_pts.append((cx, cy))
            last_ctrl = None
        elif cmd in ("H", "h"):
            x = next_float()
            cx = cx + x if cmd == "h" else x
            cur_pts.append((cx, cy))
            last_ctrl = None
        elif cmd in ("V", "v"):
            y = next_float()
            cy = cy + y if cmd == "v" else y
            cur_pts.append((cx, cy))
            last_ctrl = None
        elif cmd in ("C", "c"):
            x1, y1 = next_float(), next_float()
            x2, y2 = next_float(), next_float()
            x3, y3 = next_float(), next_float()
            if cmd == "c":
                x1, y1 = cx + x1, cy + y1
                x2, y2 = cx + x2, cy + y2
                x3, y3 = cx + x3, cy + y3
            p0 = (cx, cy)
            for k in range(1, 13):
                t = k / 12.0
                mt = 1.0 - t
                px = mt**3 * p0[0] + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                py = mt**3 * p0[1] + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                cur_pts.append((px, py))
            cx, cy = x3, y3
            last_ctrl = (x2, y2)
        elif cmd in ("S", "s"):
            x2, y2 = next_float(), next_float()
            x3, y3 = next_float(), next_float()
            if cmd == "s":
                x2, y2 = cx + x2, cy + y2
                x3, y3 = cx + x3, cy + y3
            if last_ctrl is not None:
                x1, y1 = 2 * cx - last_ctrl[0], 2 * cy - last_ctrl[1]
            else:
                x1, y1 = cx, cy
            p0 = (cx, cy)
            for k in range(1, 13):
                t = k / 12.0
                mt = 1.0 - t
                px = mt**3 * p0[0] + 3 * mt**2 * t * x1 + 3 * mt * t**2 * x2 + t**3 * x3
                py = mt**3 * p0[1] + 3 * mt**2 * t * y1 + 3 * mt * t**2 * y2 + t**3 * y3
                cur_pts.append((px, py))
            cx, cy = x3, y3
            last_ctrl = (x2, y2)
        elif cmd in ("Q", "q"):
            x1, y1 = next_float(), next_float()
            x2, y2 = next_float(), next_float()
            if cmd == "q":
                x1, y1 = cx + x1, cy + y1
                x2, y2 = cx + x2, cy + y2
            p0 = (cx, cy)
            for k in range(1, 11):
                t = k / 10.0
                mt = 1.0 - t
                px = mt**2 * p0[0] + 2 * mt * t * x1 + t**2 * x2
                py = mt**2 * p0[1] + 2 * mt * t * y1 + t**2 * y2
                cur_pts.append((px, py))
            cx, cy = x2, y2
            last_ctrl = (x1, y1)
        elif cmd in ("T", "t"):
            x2, y2 = next_float(), next_float()
            if cmd == "t":
                x2, y2 = cx + x2, cy + y2
            if last_ctrl is not None:
                x1, y1 = 2 * cx - last_ctrl[0], 2 * cy - last_ctrl[1]
            else:
                x1, y1 = cx, cy
            p0 = (cx, cy)
            for k in range(1, 11):
                t = k / 10.0
                mt = 1.0 - t
                px = mt**2 * p0[0] + 2 * mt * t * x1 + t**2 * x2
                py = mt**2 * p0[1] + 2 * mt * t * y1 + t**2 * y2
                cur_pts.append((px, py))
            cx, cy = x2, y2
            last_ctrl = (x1, y1)
        elif cmd in ("A", "a"):
            rx = abs(next_float())
            ry = abs(next_float())
            rot = math.radians(next_float())
            large_arc = int(next_float())
            sweep = int(next_float())
            x2, y2 = next_float(), next_float()
            if cmd == "a":
                x2, y2 = cx + x2, cy + y2
            arc_pts = _sample_svg_arc(cx, cy, rx, ry, rot, large_arc, sweep, x2, y2, steps=16)
            cur_pts.extend(arc_pts)
            cx, cy = x2, y2
            last_ctrl = None
        elif cmd in ("Z", "z"):
            cx, cy = sx, sy
            finish_subpath(True)
            last_ctrl = None
            cmd = ""
        else:
            break

    finish_subpath(False)
    return subpaths


def _sample_svg_arc(
    x1: float,
    y1: float,
    rx: float,
    ry: float,
    phi: float,
    large_arc: int,
    sweep: int,
    x2: float,
    y2: float,
    steps: int = 16,
) -> list[tuple[float, float]]:
    """Sample an SVG elliptical arc from (x1, y1) to (x2, y2)."""
    if rx < 1e-9 or ry < 1e-9 or math.hypot(x2 - x1, y2 - y1) < 1e-9:
        return [(x2, y2)]
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx2 = (x1 - x2) / 2.0
    dy2 = (y1 - y2) / 2.0
    x1p = cos_p * dx2 + sin_p * dy2
    y1p = -sin_p * dx2 + cos_p * dy2

    lam = (x1p**2) / (rx**2) + (y1p**2) / (ry**2)
    if lam > 1.0:
        s = math.sqrt(lam)
        rx *= s
        ry *= s

    num = max(0.0, rx**2 * ry**2 - rx**2 * y1p**2 - ry**2 * x1p**2)
    den = rx**2 * y1p**2 + ry**2 * x1p**2
    coef = math.sqrt(num / den) if den > 1e-12 else 0.0
    if large_arc == sweep:
        coef = -coef
    cxp = coef * (rx * y1p / ry)
    cyp = coef * (-ry * x1p / rx)

    cx = cos_p * cxp - sin_p * cyp + (x1 + x2) / 2.0
    cy = sin_p * cxp + cos_p * cyp + (y1 + y2) / 2.0

    def angle(ux: float, uy: float, vx: float, vy: float) -> float:
        dot = ux * vx + uy * vy
        mag = math.hypot(ux, uy) * math.hypot(vx, vy)
        c = max(-1.0, min(1.0, dot / mag)) if mag > 1e-12 else 1.0
        a = math.acos(c)
        return -a if (ux * vy - uy * vx) < 0 else a

    ux, uy = (x1p - cxp) / rx, (y1p - cyp) / ry
    vx, vy = (-x1p - cxp) / rx, (-y1p - cyp) / ry
    theta1 = angle(1.0, 0.0, ux, uy)
    dtheta = angle(ux, uy, vx, vy)
    if not sweep and dtheta > 0:
        dtheta -= 2.0 * math.pi
    elif sweep and dtheta < 0:
        dtheta += 2.0 * math.pi

    pts: list[tuple[float, float]] = []
    for k in range(1, steps + 1):
        t = theta1 + dtheta * (k / steps)
        xt = rx * math.cos(t)
        yt = ry * math.sin(t)
        px = cos_p * xt - sin_p * yt + cx
        py = sin_p * xt + cos_p * yt + cy
        pts.append((px, py))
    return pts


def polygon_signed_area(pts: list[tuple[float, float]]) -> float:
    """Compute signed area of a closed polygon via shoelace formula."""
    if len(pts) < 3:
        return 0.0
    area = 0.0
    n = len(pts)
    for i in range(n):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % n]
        area += x1 * y2 - x2 * y1
    return 0.5 * area


def point_in_polygon(pt: tuple[float, float], poly: list[tuple[float, float]]) -> bool:
    """Ray-casting point-in-polygon test."""
    if len(poly) < 3:
        return False
    x, y = pt
    inside = False
    n = len(poly)
    j = n - 1
    for i in range(n):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi):
            inside = not inside
        j = i
    return inside


def polygon_bbox(pts: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    xs = [p[0] for p in pts]
    ys = [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def point_to_segment_dist(
    p: tuple[float, float], a: tuple[float, float], b: tuple[float, float]
) -> float:
    px, py = p
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    l2 = dx * dx + dy * dy
    if l2 < 1e-12:
        return math.hypot(px - ax, py - ay)
    t = max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / l2))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def polygon_min_distance(
    poly_a: list[tuple[float, float]], poly_b: list[tuple[float, float]]
) -> float:
    """Minimum Euclidean boundary distance between two closed polygons."""
    if not poly_a or not poly_b:
        return float("inf")
    best = float("inf")
    na, nb = len(poly_a), len(poly_b)
    for p in poly_a:
        for j in range(nb):
            d = point_to_segment_dist(p, poly_b[j], poly_b[(j + 1) % nb])
            if d < best:
                best = d
    for p in poly_b:
        for i in range(na):
            d = point_to_segment_dist(p, poly_a[i], poly_a[(i + 1) % na])
            if d < best:
                best = d
    return best


def rasterize_svg(
    svg_path: str | Path,
    png_path: str | Path,
    width: int,
    height: int | None = None,
    background: str | None = None,
) -> Path:
    """Render an SVG to PNG using rsvg-convert, resvg, or inkscape."""
    svg_p = Path(svg_path)
    png_p = Path(png_path)
    png_p.parent.mkdir(parents=True, exist_ok=True)
    h = height or width

    rsvg = shutil.which("rsvg-convert")
    if rsvg:
        cmd = [rsvg, "-w", str(width), "-h", str(h)]
        if background:
            cmd.extend(["-b", background])
        cmd.extend(["-o", str(png_p), str(svg_p)])
        subprocess.run(cmd, check=True, capture_output=True)
        return png_p

    resvg = shutil.which("resvg")
    if resvg:
        cmd = [resvg, "-w", str(width), "-h", str(h)]
        if background:
            cmd.extend(["--background", background])
        cmd.extend([str(svg_p), str(png_p)])
        subprocess.run(cmd, check=True, capture_output=True)
        return png_p

    inkscape = shutil.which("inkscape")
    if inkscape:
        cmd = [
            inkscape,
            str(svg_p),
            f"--export-width={width}",
            f"--export-height={h}",
            f"--export-filename={png_p}",
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        return png_p

    raise RuntimeError(
        "No SVG rasterizer found. Install rsvg-convert (brew install librsvg) or resvg."
    )


def svg_to_pdf(svg_path: str | Path, pdf_path: str | Path) -> bool:
    """Convert SVG to vector PDF if rsvg-convert or inkscape is available."""
    rsvg = shutil.which("rsvg-convert")
    pdf_p = Path(pdf_path)
    pdf_p.parent.mkdir(parents=True, exist_ok=True)
    if rsvg:
        subprocess.run(
            [rsvg, "-f", "pdf", "-o", str(pdf_p), str(svg_path)],
            check=True,
            capture_output=True,
        )
        return True
    inkscape = shutil.which("inkscape")
    if inkscape:
        subprocess.run(
            [inkscape, str(svg_path), f"--export-filename={pdf_p}"],
            check=True,
            capture_output=True,
        )
        return True
    return False
