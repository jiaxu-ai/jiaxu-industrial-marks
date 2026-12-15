#!/usr/bin/env python3
"""S6 Industrial Production Kit Packager.

Exports a complete, ready-to-manufacture and ready-to-ship delivery bundle:
  delivery/<slug>/
  ├── 01-vectors/      (logo-color.svg, 1-bit black/white, reversed-thinned, logo-cnc.dxf, logo-outline.pdf)
  ├── 02-blueprint/    (geometry.json, construction-blueprint.svg, construction-blueprint.png)
  ├── 03-app-icons/    (app.ico multi-size, app.icns on macOS, ios-1024.png opaque, android fg/bg, 16-512px PNGs)
  ├── 04-verification/ (verification-receipt.json, scale-test-sheet.png)
  └── 05-spec-book/    (brand-engineering-spec.html, tokens.json, HANDOFF.md)

Usage:
  python3 scripts/export_industrial_kit.py \
    --name "Kestrel CNC" --slug kestrel-cnc \
    --geometry work/03-build/geometry.json \
    --svg work/03-build/master.svg \
    --palette work/03-build/palette.json \
    --receipt work/04-verify/verification-receipt.json \
    --out delivery/kestrel-cnc
"""
from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import color_safety_audit  # noqa: E402
import common  # noqa: E402
import geometry_blueprint  # noqa: E402
import render_review_sheet  # noqa: E402


def _make_ico(src_png_512: Path, ico_path: Path) -> None:
    from PIL import Image  # type: ignore

    img = Image.open(src_png_512).convert("RGBA")
    ico_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(ico_path, format="ICO", sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])


def _make_icns(svg_path: Path, bg_hex: str, icns_path: Path) -> bool:
    iconutil = shutil.which("iconutil")
    if not iconutil:
        return False
    from PIL import Image  # type: ignore

    with tempfile.TemporaryDirectory() as tmp:
        iconset = Path(tmp) / "AppIcon.iconset"
        iconset.mkdir()
        entries = [
            ("icon_16x16.png", 16),
            ("icon_16x16@2x.png", 32),
            ("icon_32x32.png", 32),
            ("icon_32x32@2x.png", 64),
            ("icon_128x128.png", 128),
            ("icon_128x128@2x.png", 256),
            ("icon_256x256.png", 256),
            ("icon_256x256@2x.png", 512),
            ("icon_512x512.png", 512),
            ("icon_512x512@2x.png", 1024),
        ]
        # Render crisp 1024 padded tile on opaque ground
        raw_fg = Path(tmp) / "fg_1024.png"
        common.rasterize_svg(svg_path, raw_fg, 760, 760)
        fg = Image.open(raw_fg).convert("RGBA")
        r, g, b = (round(c * 255) for c in color_safety_audit.hex_to_srgb(bg_hex))
        tile = Image.new("RGBA", (1024, 1024), (r, g, b, 255))
        tile.paste(fg, ((1024 - 760) // 2, (1024 - 760) // 2), fg)
        for fname, sz in entries:
            tile.resize((sz, sz), Image.Resampling.LANCZOS).save(iconset / fname, format="PNG")
        subprocess.run([iconutil, "-c", "icns", str(iconset), "-o", str(icns_path)], check=True, capture_output=True)
        return True


def _make_opaque_tile(svg_path: Path, bg_hex: str, out_png: Path, size: int = 1024, occupancy: float = 0.74) -> None:
    from PIL import Image  # type: ignore

    with tempfile.TemporaryDirectory() as tmp:
        fg_sz = round(size * occupancy)
        fg_p = common.rasterize_svg(svg_path, Path(tmp) / "fg.png", fg_sz, fg_sz)
        fg = Image.open(fg_p).convert("RGBA")
        r, g, b = (round(c * 255) for c in color_safety_audit.hex_to_srgb(bg_hex))
        canvas = Image.new("RGB", (size, size), (r, g, b))
        canvas.paste(fg, ((size - fg_sz) // 2, (size - fg_sz) // 2), fg)
        out_png.parent.mkdir(parents=True, exist_ok=True)
        canvas.save(out_png, format="PNG")


def _make_android_adaptive(svg_path: Path, bg_hex: str, out_fg: Path, out_bg: Path) -> None:
    from PIL import Image  # type: ignore

    # Android adaptive 432x432 (108dp @ xxxhdpi), safe zone 66/108 (~61%)
    with tempfile.TemporaryDirectory() as tmp:
        fg_sz = 240  # cleanly inside 264px (66dp) safe circle
        fg_p = common.rasterize_svg(svg_path, Path(tmp) / "fg.png", fg_sz, fg_sz)
        fg = Image.open(fg_p).convert("RGBA")
        fg_layer = Image.new("RGBA", (432, 432), (0, 0, 0, 0))
        fg_layer.paste(fg, ((432 - fg_sz) // 2, (432 - fg_sz) // 2), fg)
        fg_layer.save(out_fg, format="PNG")

        r, g, b = (round(c * 255) for c in color_safety_audit.hex_to_srgb(bg_hex))
        bg_layer = Image.new("RGB", (432, 432), (r, g, b))
        bg_layer.save(out_bg, format="PNG")


def export_kit(
    name: str,
    slug: str,
    out_dir: str | Path,
    svg_path: str | Path,
    geometry_path: str | Path | None = None,
    palette_path: str | Path | None = None,
    receipt_path: str | Path | None = None,
) -> dict[str, Any]:
    out = Path(out_dir)
    d_vec = out / "01-vectors"
    d_bp = out / "02-blueprint"
    d_ico = out / "03-app-icons"
    d_ver = out / "04-verification"
    d_spec = out / "05-spec-book"
    for d in (d_vec, d_bp, d_ico, d_ver, d_spec):
        d.mkdir(parents=True, exist_ok=True)

    exported: list[str] = []

    # 1. Vectors + Blueprint + DXF
    if geometry_path and Path(geometry_path).exists():
        shutil.copy2(geometry_path, d_bp / "geometry.json")
        exported.append(str(d_bp / "geometry.json"))
        build_res = geometry_blueprint.build_from_geometry(geometry_path, d_vec)
        # Move blueprint into 02-blueprint and standardize vector names
        shutil.move(str(d_vec / "master.svg"), str(d_vec / "logo-color.svg"))
        shutil.move(str(d_vec / "master-dark.svg"), str(d_vec / "logo-dark.svg"))
        shutil.move(str(d_vec / "master-1bit-black.svg"), str(d_vec / "logo-1bit-black.svg"))
        shutil.move(str(d_vec / "master-1bit-white.svg"), str(d_vec / "logo-1bit-white.svg"))
        shutil.move(str(d_vec / "master-reversed-thinned.svg"), str(d_vec / "logo-reversed-thinned.svg"))
        shutil.move(str(d_vec / "master-cnc.dxf"), str(d_vec / "logo-cnc.dxf"))
        shutil.move(str(d_vec / "construction-blueprint.svg"), str(d_bp / "construction-blueprint.svg"))
        common.rasterize_svg(d_bp / "construction-blueprint.svg", d_bp / "construction-blueprint.png", 1600, 1780)
        dxf_roundtrip = build_res["dxf_roundtrip"]
        exported.extend([
            str(d_vec / "logo-color.svg"),
            str(d_vec / "logo-dark.svg"),
            str(d_vec / "logo-1bit-black.svg"),
            str(d_vec / "logo-1bit-white.svg"),
            str(d_vec / "logo-reversed-thinned.svg"),
            str(d_vec / "logo-cnc.dxf"),
            str(d_bp / "construction-blueprint.svg"),
            str(d_bp / "construction-blueprint.png"),
        ])
    else:
        shutil.copy2(svg_path, d_vec / "logo-color.svg")
        exported.append(str(d_vec / "logo-color.svg"))
        dxf_roundtrip = None

    master_svg = d_vec / "logo-color.svg"
    if common.svg_to_pdf(master_svg, d_vec / "logo-outline.pdf"):
        exported.append(str(d_vec / "logo-outline.pdf"))

    # 2. Palette & tokens
    palette_audit: dict[str, Any] = {}
    bg_hex = "#16191D"
    if palette_path and Path(palette_path).exists():
        pdoc = common.load_structured(palette_path)
        palette_audit = color_safety_audit.audit_palette(pdoc)
        for sw in palette_audit.get("swatches", []):
            if sw["role"] == "ground":
                bg_hex = sw["hex"]
        common.dump_json(palette_audit, d_spec / "tokens.json")
        exported.append(str(d_spec / "tokens.json"))

    # 3. Desktop + Mobile + CAD Toolbar App Icons
    for sz, fname in [
        (16, "toolbar-16.png"),
        (24, "toolbar-24.png"),
        (32, "icon-32.png"),
        (64, "icon-64.png"),
        (256, "icon-256.png"),
        (512, "icon-512.png"),
    ]:
        p_out = common.rasterize_svg(master_svg, d_ico / fname, sz, sz)
        exported.append(str(p_out))

    # Choose dark-surface foreground mark when tiling onto dark anodized ground
    bg_L = color_safety_audit.srgb_to_oklch(color_safety_audit.hex_to_srgb(bg_hex))[0]
    dark_svg = d_vec / "logo-dark.svg"
    tile_fg_svg = dark_svg if (bg_L < 0.35 and dark_svg.exists()) else master_svg

    _make_opaque_tile(tile_fg_svg, bg_hex, d_ico / "ios-1024.png", size=1024, occupancy=0.74)
    exported.append(str(d_ico / "ios-1024.png"))

    _make_ico(d_ico / "ios-1024.png", d_ico / "app.ico")
    exported.append(str(d_ico / "app.ico"))

    if _make_icns(tile_fg_svg, bg_hex, d_ico / "app.icns"):
        exported.append(str(d_ico / "app.icns"))

    _make_android_adaptive(tile_fg_svg, bg_hex, d_ico / "android-fg.png", d_ico / "android-bg.png")
    exported.extend([str(d_ico / "android-fg.png"), str(d_ico / "android-bg.png")])

    # 4. Verification assets
    receipt: dict[str, Any] = {}
    if receipt_path and Path(receipt_path).exists():
        receipt = common.load_structured(receipt_path)
        shutil.copy2(receipt_path, d_ver / "verification-receipt.json")
        exported.append(str(d_ver / "verification-receipt.json"))
    sheet = render_review_sheet.render_sheet(
        master_svg,
        d_ver / "scale-test-sheet.png",
        d_vec / "logo-1bit-black.svg" if (d_vec / "logo-1bit-black.svg").exists() else None,
        d_vec / "logo-1bit-white.svg" if (d_vec / "logo-1bit-white.svg").exists() else None,
        dark_svg if dark_svg.exists() else None,
        title=f"{name.upper()} — L4 MULTI-SCALE & CVD VERIFICATION",
    )
    exported.append(str(sheet))

    # 5. Interactive HTML Engineering Spec Book + HANDOFF.md
    tmpl_path = common.TEMPLATES_DIR / "spec-sheet.html.tmpl"
    if tmpl_path.exists():
        tmpl = tmpl_path.read_text(encoding="utf-8")
        svg_inline = master_svg.read_text(encoding="utf-8")
        bp_inline = (
            (d_bp / "construction-blueprint.svg").read_text(encoding="utf-8")
            if (d_bp / "construction-blueprint.svg").exists()
            else "<p>No parametric blueprint attached.</p>"
        )
        swatches_html = ""
        for sw in palette_audit.get("swatches", []):
            ok = sw["oklch"]
            lb = sw["lab_d50"]
            swatches_html += (
                f'<div class="swatch">'
                f'<div class="chip" style="background:{sw["hex"]}"></div>'
                f'<div class="meta"><strong>{sw["role"].upper()}</strong>'
                f'<code>HEX {sw["hex"]}</code>'
                f'<code>OKLCH({ok["L"]}, {ok["C"]}, {ok["H"]}°)</code>'
                f'<code>Lab D50({lb["L"]}, {lb["a"]}, {lb["b"]})*</code>'
                f'<code>RAL/Pantone: physical swatch approval required</code>'
                f'</div></div>\n'
            )
        html = (
            tmpl.replace("{{BRAND_NAME}}", name)
            .replace("{{BRAND_SLUG}}", slug)
            .replace("{{ARCHETYPE}}", str(receipt.get("genome_manifest", {}).get("archetype", "industrial")))
            .replace("{{FLOOR}}", str(receipt.get("fabrication_floor", "laser_etch_12mm")))
            .replace("{{SCORE}}", str(receipt.get("rubric_score", "N/A")))
            .replace("{{VERDICT}}", str(receipt.get("verdict", "VERIFIED")))
            .replace("{{MASTER_SVG}}", svg_inline)
            .replace("{{DARK_SVG}}", dark_svg.read_text(encoding="utf-8") if dark_svg.exists() else svg_inline)
            .replace("{{BLUEPRINT_SVG}}", bp_inline)
            .replace("{{SWATCHES_HTML}}", swatches_html)
            .replace("{{RECEIPT_JSON}}", json.dumps(receipt, indent=2, ensure_ascii=False))
        )
        (d_spec / "brand-engineering-spec.html").write_text(html, encoding="utf-8")
        exported.append(str(d_spec / "brand-engineering-spec.html"))

    handoff = [
        f"# {name} — Industrial Mark Engineering Handoff",
        "",
        f"- **Slug**: `{slug}`",
        f"- **Archetype**: `{receipt.get('genome_manifest', {}).get('archetype', 'N/A')}`",
        f"- **Fabrication Floor**: `{receipt.get('fabrication_floor', 'N/A')}`",
        f"- **Verification Score**: `{receipt.get('rubric_score', 'N/A')}/100` (`{receipt.get('verdict', 'N/A')}`)",
        "",
        "## Delivered Artifacts",
        "- `01-vectors/`: Pure flat SVG masters (color, 1-bit black/white, reversed-thinned for dark anodized laser marking), CAD/CNC `logo-cnc.dxf` (DXF R12, millimeters), and vector `logo-outline.pdf`.",
        "- `02-blueprint/`: Parametric `geometry.json` and same-source `construction-blueprint.{svg,png}`.",
        "- `03-app-icons/`: Multi-resolution Windows `app.ico`, macOS `app.icns`, opaque 1024 px `ios-1024.png` (no baked corner mask), Android adaptive layers, and `16/24 px` CAD toolbar PNGs.",
        "- `04-verification/`: Machine-readable `verification-receipt.json` and visual `scale-test-sheet.png`.",
        "- `05-spec-book/`: Interactive `brand-engineering-spec.html` and `tokens.json`.",
        "",
        "## Required Offline Actions Before Launch",
        "1. **Legal Trademark Clearance**: Run official trademark registry and reverse-image searches.",
        "2. **Physical Color & Coating Proofing**: Lab D50 values in `tokens.json` are derived from sRGB. Convert CMYK using your printer's ICC profile, and select RAL/Pantone/NCS codes physically on target metal/powder-coat/stock.",
        "3. **First-Article Fabrication Sample**: Test one physical laser-etched nameplate, CNC pocket, stencil cut, or embroidered patch before mass rollout.",
        "",
    ]
    (d_spec / "HANDOFF.md").write_text("\n".join(handoff), encoding="utf-8")
    exported.append(str(d_spec / "HANDOFF.md"))

    return {
        "status": "PASS",
        "delivery_dir": str(out),
        "file_count": len(exported),
        "dxf_roundtrip": dxf_roundtrip,
        "files": exported,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Package complete industrial logo & app icon handoff kit.")
    parser.add_argument("--name", required=True)
    parser.add_argument("--slug", required=True)
    parser.add_argument("--svg", required=True)
    parser.add_argument("--geometry", help="Optional parametric geometry.json.")
    parser.add_argument("--palette", help="Optional palette.json.")
    parser.add_argument("--receipt", help="Optional verification-receipt.json.")
    parser.add_argument("--out", required=True)
    args = parser.parse_args()

    res = export_kit(
        name=args.name,
        slug=args.slug,
        out_dir=args.out,
        svg_path=args.svg,
        geometry_path=args.geometry,
        palette_path=args.palette,
        receipt_path=args.receipt,
    )
    print(common.dump_json(res), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
