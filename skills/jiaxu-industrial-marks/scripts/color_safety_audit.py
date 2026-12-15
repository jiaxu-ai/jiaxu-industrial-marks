#!/usr/bin/env python3
"""L5 Color Science, CVD (Colorblindness), ISO 3864 Safety & Print Honesty Auditor.

Computes exact sRGB -> OKLCH, CIELAB D50 (Bradford-adapted), grayscale CIE L*,
APCA W3 Lc contrast, WCAG 2.1 contrast, Viénot 1999 Deuteranopia & Protanopia
simulations with CIEDE2000 ΔE, ISO 3864 industrial safety-sign collision guard,
and rejects fabricated CMYK/RAL/Pantone codes lacking ICC or physical swatch proof.

Usage:
  python3 scripts/color_safety_audit.py work/03-build/palette.json [--silhouette-tags triangle] [--out report.json]
"""
from __future__ import annotations

import argparse
import math
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402


# ---------------------------------------------------------------------------
# Exact color-space conversions (pure Python stdlib)
# ---------------------------------------------------------------------------

def hex_to_srgb(h: str) -> tuple[float, float, float]:
    s = h.strip().lstrip("#")
    if len(s) == 3:
        s = "".join(c * 2 for c in s)
    if not re.match(r"^[0-9a-fA-F]{6}$", s):
        raise ValueError(f"Invalid HEX color: '{h}'")
    return (int(s[0:2], 16) / 255.0, int(s[2:4], 16) / 255.0, int(s[4:6], 16) / 255.0)


def srgb_to_hex(rgb: tuple[float, float, float]) -> str:
    r, g, b = (max(0, min(255, round(c * 255))) for c in rgb)
    return f"#{r:02X}{g:02X}{b:02X}"


def _srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def _linear_to_srgb(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def srgb_to_xyz_d65(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    x = 0.4124564 * r + 0.3575761 * g + 0.1804375 * b
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    z = 0.0193339 * r + 0.1191920 * g + 0.9503041 * b
    return (x, y, z)


def xyz_d65_to_d50(xyz: tuple[float, float, float]) -> tuple[float, float, float]:
    """Bradford chromatic adaptation matrix D65 -> D50."""
    x, y, z = xyz
    x50 = 1.0478112 * x + 0.0228866 * y - 0.0501270 * z
    y50 = 0.0295424 * x + 0.9904844 * y - 0.0170491 * z
    z50 = -0.0092345 * x + 0.0150436 * y + 0.7521316 * z
    return (x50, y50, z50)


def srgb_to_lab_d50(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    x, y, z = xyz_d65_to_d50(srgb_to_xyz_d65(rgb))
    # D50 2-deg reference white
    xr, yr, zr = x / 0.96422, y / 1.00000, z / 0.82521

    def f(t: float) -> float:
        return t ** (1.0 / 3.0) if t > 0.008856 else 7.787 * t + 16.0 / 116.0

    fx, fy, fz = f(xr), f(yr), f(zr)
    L = 116.0 * fy - 16.0
    a = 500.0 * (fx - fy)
    b = 200.0 * (fy - fz)
    return (round(L, 2), round(a, 2), round(b, 2))


def srgb_to_oklch(rgb: tuple[float, float, float]) -> tuple[float, float, float]:
    """Björn Ottosson exact sRGB -> OKLab -> OKLCH."""
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    l = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_ = math.copysign(abs(l) ** (1.0 / 3.0), l)
    m_ = math.copysign(abs(m) ** (1.0 / 3.0), m)
    s_ = math.copysign(abs(s) ** (1.0 / 3.0), s)

    L = 0.2104542553 * l_ + 0.7936177850 * m_ - 0.0040720468 * s_
    a = 1.9779984951 * l_ - 2.4285922050 * m_ + 0.4505937099 * s_
    b_ = 0.0259040371 * l_ + 0.7827717662 * m_ - 0.8086757660 * s_

    C = math.hypot(a, b_)
    H = (math.degrees(math.atan2(b_, a)) + 360.0) % 360.0
    return (round(L, 4), round(C, 4), round(H, 1))


def delta_e2000(lab1: tuple[float, float, float], lab2: tuple[float, float, float]) -> float:
    """Exact CIEDE2000 color difference between two Lab tuples."""
    L1, a1, b1 = lab1
    L2, a2, b2 = lab2
    avg_Lp = (L1 + L2) / 2.0
    C1 = math.hypot(a1, b1)
    C2 = math.hypot(a2, b2)
    avg_C = (C1 + C2) / 2.0
    G = 0.5 * (1.0 - math.sqrt((avg_C**7) / (avg_C**7 + 25.0**7))) if avg_C > 0 else 0.0
    a1p = (1.0 + G) * a1
    a2p = (1.0 + G) * a2
    C1p = math.hypot(a1p, b1)
    C2p = math.hypot(a2p, b2)
    avg_Cp = (C1p + C2p) / 2.0

    def hp(ap: float, bp: float) -> float:
        if abs(ap) < 1e-12 and abs(bp) < 1e-12:
            return 0.0
        return (math.degrees(math.atan2(bp, ap)) + 360.0) % 360.0

    h1p = hp(a1p, b1)
    h2p = hp(a2p, b2)

    dLp = L2 - L1
    dCp = C2p - C1p
    if C1p * C2p == 0:
        dhp = 0.0
    elif abs(h2p - h1p) <= 180.0:
        dhp = h2p - h1p
    elif h2p - h1p > 180.0:
        dhp = h2p - h1p - 360.0
    else:
        dhp = h2p - h1p + 360.0
    dHp = 2.0 * math.sqrt(C1p * C2p) * math.sin(math.radians(dhp / 2.0))

    if C1p * C2p == 0:
        avg_hp = h1p + h2p
    elif abs(h1p - h2p) <= 180.0:
        avg_hp = (h1p + h2p) / 2.0
    elif (h1p + h2p) < 360.0:
        avg_hp = (h1p + h2p + 360.0) / 2.0
    else:
        avg_hp = (h1p + h2p - 360.0) / 2.0

    T = (
        1.0
        - 0.17 * math.cos(math.radians(avg_hp - 30.0))
        + 0.24 * math.cos(math.radians(2.0 * avg_hp))
        + 0.32 * math.cos(math.radians(3.0 * avg_hp + 6.0))
        - 0.20 * math.cos(math.radians(4.0 * avg_hp - 63.0))
    )
    dtheta = 30.0 * math.exp(-(((avg_hp - 275.0) / 25.0) ** 2))
    RC = 2.0 * math.sqrt((avg_Cp**7) / (avg_Cp**7 + 25.0**7)) if avg_Cp > 0 else 0.0
    SL = 1.0 + (0.015 * ((avg_Lp - 50.0) ** 2)) / math.sqrt(20.0 + ((avg_Lp - 50.0) ** 2))
    SC = 1.0 + 0.045 * avg_Cp
    SH = 1.0 + 0.015 * avg_Cp * T
    RT = -math.sin(math.radians(2.0 * dtheta)) * RC

    return round(
        math.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH)),
        2,
    )


def apca_lc(fg_rgb: tuple[float, float, float], bg_rgb: tuple[float, float, float]) -> float:
    """Compute APCA W3 0.0.98G-4g perceptual contrast Lc (magnitude)."""

    def y_apca(rgb: tuple[float, float, float]) -> float:
        r, g, b = (c**2.4 for c in rgb)
        y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
        return y if y >= 0.022 else y + (0.022 - y) ** 1.414

    y_txt = y_apca(fg_rgb)
    y_bg = y_apca(bg_rgb)
    if abs(y_bg - y_txt) < 0.0005:
        return 0.0
    if y_bg > y_txt:
        sapc = (y_bg**0.56 - y_txt**0.57) * 1.14
        out = 0.0 if sapc < 0.1 else (sapc - 0.027) * 100.0
    else:
        sapc = (y_bg**0.65 - y_txt**0.62) * 1.14
        out = 0.0 if sapc > -0.1 else (sapc + 0.027) * 100.0
    return round(abs(out), 1)


def wcag_contrast(rgb1: tuple[float, float, float], rgb2: tuple[float, float, float]) -> float:
    def lum(rgb: tuple[float, float, float]) -> float:
        r, g, b = (_srgb_to_linear(c) for c in rgb)
        return 0.2126 * r + 0.7152 * g + 0.0722 * b

    l1, l2 = lum(rgb1), lum(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return round((hi + 0.05) / (lo + 0.05), 2)


def simulate_cvd(rgb: tuple[float, float, float], mode: str) -> tuple[float, float, float]:
    """Viénot 1999 linear-RGB dichromacy simulation for deuteranopia & protanopia."""
    r, g, b = (_srgb_to_linear(c) for c in rgb)
    if mode == "protanopia":
        sr = 0.152286 * r + 1.052583 * g - 0.204868 * b
        sg = 0.114503 * r + 0.786281 * g + 0.099216 * b
        sb = -0.003882 * r - 0.048116 * g + 1.051998 * b
    elif mode == "deuteranopia":
        sr = 0.367322 * r + 0.860646 * g - 0.227968 * b
        sg = 0.280085 * r + 0.672501 * g + 0.047413 * b
        sb = -0.011820 * r + 0.042940 * g + 0.968881 * b
    else:
        return rgb
    return (_linear_to_srgb(sr), _linear_to_srgb(sg), _linear_to_srgb(sb))


# ---------------------------------------------------------------------------
# Audit runner
# ---------------------------------------------------------------------------

def audit_palette(
    palette_doc: dict[str, Any],
    silhouette_tags: list[str] | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, Any]:
    prof = profile or common.load_structured(common.REFS_DIR / "style-profile.yaml")
    acc = prof["color"]["accessibility"]
    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    swatches = palette_doc.get("swatches", [])
    if not swatches:
        # Support compact dict format {"ground": "#...", "primary": "#...", "accent": "#..."}
        for role in ("ground", "primary", "accent", "secondary"):
            if role in palette_doc and isinstance(palette_doc[role], str):
                swatches.append({"role": role, "hex": palette_doc[role]})

    if len(swatches) < 2:
        add("FAIL", "insufficient-swatches", "Palette must define at least ground and primary swatches.")
        return {"status": "FAIL", "findings": findings}

    if len(swatches) > prof["color"]["max_total_swatches"]:
        add(
            "WARN",
            "too-many-swatches",
            f"Defined {len(swatches)} swatches (> {prof['color']['max_total_swatches']}); industrial systems favor <=3-4 roles.",
        )

    computed: list[dict[str, Any]] = []
    fabricated_print_codes = 0

    for sw in swatches:
        role = sw.get("role", "unnamed")
        hx = sw["hex"]
        rgb = hex_to_srgb(hx)
        lab_d50 = srgb_to_lab_d50(rgb)
        oklch = srgb_to_oklch(rgb)

        # Print/coating honesty check
        print_spec = sw.get("print", {}) or {}
        if print_spec.get("cmyk") is not None and not print_spec.get("icc_profile"):
            fabricated_print_codes += 1
            add(
                "FAIL",
                "fabricated-cmyk",
                f"Swatch '{role}' sets CMYK without a named ICC profile; formula CMYK is forbidden.",
            )
        for ref_key in ("ral_ref", "pantone_ref", "ncs_ref"):
            if print_spec.get(ref_key) is not None and print_spec.get("source") != "physical_swatch_approved":
                fabricated_print_codes += 1
                add(
                    "FAIL",
                    f"fabricated-{ref_key}",
                    f"Swatch '{role}' supplies '{ref_key}' without 'source: physical_swatch_approved'. Leave null until proofed on physical fan-deck.",
                )

        computed.append(
            {
                "role": role,
                "hex": hx.upper(),
                "oklch": {"L": oklch[0], "C": oklch[1], "H": oklch[2]},
                "lab_d50": {"L": lab_d50[0], "a": lab_d50[1], "b": lab_d50[2], "source": "derived_from_sRGB"},
                "print": {
                    "cmyk": print_spec.get("cmyk"),
                    "icc_profile": print_spec.get("icc_profile"),
                    "ral_ref": print_spec.get("ral_ref"),
                    "pantone_ref": print_spec.get("pantone_ref"),
                    "ncs_ref": print_spec.get("ncs_ref"),
                },
                "_rgb": rgb,
                "_lab": lab_d50,
            }
        )

    # Identify ground & primary for key contrast checks
    by_role = {c["role"]: c for c in computed}
    ground = by_role.get("ground") or computed[0]
    primary = by_role.get("primary") or computed[1]
    accent = by_role.get("accent")

    grayscale_delta_L = round(abs(primary["_lab"][0] - ground["_lab"][0]), 2)
    lc = apca_lc(primary["_rgb"], ground["_rgb"])
    wcag = wcag_contrast(primary["_rgb"], ground["_rgb"])

    if grayscale_delta_L < acc["grayscale_min_delta_L"]:
        add(
            "FAIL",
            "weak-grayscale-separation",
            f"Primary vs ground CIE ΔL* = {grayscale_delta_L} (< {acc['grayscale_min_delta_L']}); mark collapses in grayscale.",
        )
    if lc < acc["apca_min_lc_large"]:
        add(
            "FAIL",
            "low-apca-contrast",
            f"Primary vs ground APCA Lc = {lc} (< {acc['apca_min_lc_large']}).",
        )

    # CVD check for primary vs ground AND accent vs primary/ground
    cvd_report: dict[str, Any] = {}
    cvd_safe = True
    pairs_to_test = [("primary_vs_ground", primary, ground)]
    if accent:
        pairs_to_test.append(("accent_vs_ground", accent, ground))
        pairs_to_test.append(("accent_vs_primary", accent, primary))

    for mode in acc["cvd_modes"]:
        mode_res = {}
        for pname, c1, c2 in pairs_to_test:
            s1 = simulate_cvd(c1["_rgb"], mode)
            s2 = simulate_cvd(c2["_rgb"], mode)
            de = delta_e2000(srgb_to_lab_d50(s1), srgb_to_lab_d50(s2))
            mode_res[pname] = {"delta_e2000": de, "sim_hex": [srgb_to_hex(s1), srgb_to_hex(s2)]}
            if de < acc["cvd_min_delta_e2000"]:
                cvd_safe = False
                lvl = "FAIL" if pname == "primary_vs_ground" else "WARN"
                add(
                    lvl,
                    f"cvd-{mode}-{pname}",
                    f"Under {mode}, {pname} ΔE2000 = {de} (< {acc['cvd_min_delta_e2000']}); increase luminance separation.",
                )
        cvd_report[mode] = mode_res

    # ISO 3864 / GB 2893 safety collision guard
    tags = {t.lower() for t in (silhouette_tags or palette_doc.get("silhouette_tags", []))}
    has_dark = any(c["oklch"]["L"] < 0.30 for c in computed)
    has_warning_yellow = any(
        (75.0 <= c["oklch"]["H"] <= 105.0 and c["oklch"]["C"] >= 0.13 and c["oklch"]["L"] >= 0.72)
        for c in computed
    )
    has_prohibition_red = any(
        ((c["oklch"]["H"] <= 35.0 or c["oklch"]["H"] >= 350.0) and c["oklch"]["C"] >= 0.17)
        for c in computed
    )

    iso_collision = False
    if has_warning_yellow and has_dark and (tags & {"triangle", "warning_triangle", "hazard_stripe", "chevron_warning"}):
        iso_collision = True
        add(
            "FAIL",
            "iso-3864-warning-collision",
            "High-chroma warning yellow + black combined with triangular/hazard silhouette risks ISO 7010 / GB 2894 warning-sign confusion.",
        )
    elif has_warning_yellow and has_dark:
        add(
            "INFO",
            "iso-3864-yellow-black-advisory",
            "Palette uses yellow/amber + dark charcoal; verify final silhouette avoids triangles and diagonal hazard stripes.",
        )

    if has_prohibition_red and (tags & {"circle_slash", "prohibition_ring"}):
        iso_collision = True
        add(
            "FAIL",
            "iso-3864-prohibition-collision",
            "High-chroma red + circle-slash geometry collides with ISO 7010 prohibition signage.",
        )

    # Strip private fields before serializing
    clean_swatches = [{k: v for k, v in c.items() if not k.startswith("_")} for c in computed]
    fails = sum(1 for f in findings if f["level"] == "FAIL")

    return {
        "status": "PASS" if fails == 0 else "FAIL",
        "grayscale_delta_L": grayscale_delta_L,
        "apca_lc": lc,
        "wcag_ratio": wcag,
        "cvd_safe": cvd_safe,
        "cvd": cvd_report,
        "iso_3864_collision": iso_collision,
        "fabricated_print_codes": fabricated_print_codes,
        "swatches": clean_swatches,
        "findings": findings,
        "handoff_notice": "Lab D50 values are derived from sRGB. Obtain CMYK via named printer ICC profile and approve RAL/Pantone/NCS codes physically on target substrate.",
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit industrial palette for contrast, CVD, ISO 3864, and print honesty.")
    parser.add_argument("palette", help="Path to palette.json or YAML.")
    parser.add_argument("--silhouette-tags", nargs="*", default=[], help="Optional silhouette descriptors (e.g., triangle, circle_slash).")
    parser.add_argument("--out", help="Optional path to save JSON report.")
    args = parser.parse_args()

    doc = common.load_structured(args.palette)
    report = audit_palette(doc, silhouette_tags=args.silhouette_tags)
    out = common.dump_json(report, args.out)
    print(out, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
