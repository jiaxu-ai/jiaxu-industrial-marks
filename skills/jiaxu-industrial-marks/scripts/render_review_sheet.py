#!/usr/bin/env python3
"""L4 Multi-Scale & Industrial-Context Visual Inspection Sheet Renderer.

Renders a single high-signal PNG review sheet (scale-test-sheet.png) so both
the agent and the human lead can inspect real pixels across:
  - Row 1: Light CAD ribbon (#F3F3F3) at 16, 24, 32, 64, 128, 256 px
  - Row 2: Dark industrial workstation (#181A1F) at 16, 24, 32, 64, 128, 256 px
  - Row 3: 1-bit black, 1-bit reversed white, grayscale luminance, blur squint,
           horizontal mirror, 90-deg & 180-deg rotation checks
  - Row 4: Deuteranopia & Protanopia CVD simulations

Usage:
  python3 scripts/render_review_sheet.py --svg master.svg --out work/04-verify/scale-test-sheet.png
"""
from __future__ import annotations

import argparse
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import color_safety_audit  # noqa: E402
import common  # noqa: E402


def _apply_cvd_to_image(img, mode: str):
    """Apply Viénot 1999 CVD simulation to a Pillow RGBA image."""
    from PIL import Image  # type: ignore

    rgba = img.convert("RGBA")
    px = rgba.load()
    w, h = rgba.size
    out = Image.new("RGBA", (w, h))
    opx = out.load()
    cache: dict[tuple[int, int, int], tuple[int, int, int]] = {}
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a == 0:
                opx[x, y] = (0, 0, 0, 0)
                continue
            key = (r, g, b)
            mapped = cache.get(key)
            if mapped is None:
                sr, sg, sb = color_safety_audit.simulate_cvd((r / 255.0, g / 255.0, b / 255.0), mode)
                mapped = (round(sr * 255), round(sg * 255), round(sb * 255))
                cache[key] = mapped
            opx[x, y] = (*mapped, a)
    return out


def render_sheet(
    svg_path: str | Path,
    out_png: str | Path,
    onebit_black_svg: str | Path | None = None,
    onebit_white_svg: str | Path | None = None,
    dark_svg: str | Path | None = None,
    title: str = "L4 INDUSTRIAL SCALE & REALITY REVIEW SHEET",
) -> Path:
    from PIL import Image, ImageDraw, ImageFilter, ImageOps  # type: ignore

    out_p = Path(out_png)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory() as tmp:
        tmp_p = Path(tmp)
        base_png = common.rasterize_svg(svg_path, tmp_p / "base_512.png", 512, 512)
        base_img = Image.open(base_png).convert("RGBA")

        if onebit_black_svg and Path(onebit_black_svg).exists():
            black_img = Image.open(common.rasterize_svg(onebit_black_svg, tmp_p / "b.png", 256, 256)).convert("RGBA")
        else:
            # Derive pure black silhouette from alpha channel
            alpha = base_img.resize((256, 256), Image.Resampling.LANCZOS).split()[3]
            black_img = Image.new("RGBA", (256, 256), (17, 17, 17, 255))
            black_img.putalpha(alpha)

        if onebit_white_svg and Path(onebit_white_svg).exists():
            white_img = Image.open(common.rasterize_svg(onebit_white_svg, tmp_p / "w.png", 256, 256)).convert("RGBA")
        else:
            alpha = base_img.resize((256, 256), Image.Resampling.LANCZOS).split()[3]
            white_img = Image.new("RGBA", (256, 256), (255, 255, 255, 255))
            white_img.putalpha(alpha)

        W, H = 1440, 1280
        sheet = Image.new("RGB", (W, H), (246, 247, 249))
        draw = ImageDraw.Draw(sheet)

        # Header
        draw.rectangle([0, 0, W, 64], fill=(17, 22, 29))
        draw.text((28, 22), title, fill=(240, 244, 248))
        draw.text((W - 360, 22), "SIZES: 16 / 24 / 32 / 64 / 128 / 256 PX", fill=(148, 163, 184))

        scales = [16, 24, 32, 64, 128, 256]

        dark_src = dark_svg if (dark_svg and Path(dark_svg).exists()) else svg_path
        dark_base_img = Image.open(common.rasterize_svg(dark_src, tmp_p / "dark_512.png", 512, 512)).convert("RGBA")

        def draw_scale_band(y_top: int, bg_rgb: tuple[int, int, int], txt_rgb: tuple[int, int, int], label: str, src_svg: str | Path) -> None:
            band_h = 310
            draw.rectangle([24, y_top, W - 24, y_top + band_h], fill=bg_rgb, outline=(203, 213, 225))
            draw.text((44, y_top + 14), label, fill=txt_rgb)
            x_cursor = 64
            baseline_y = y_top + band_h - 36
            for sz in scales:
                sz_png = common.rasterize_svg(src_svg, tmp_p / f"s_{y_top}_{sz}.png", sz, sz)
                im = Image.open(sz_png).convert("RGBA")
                py = baseline_y - sz - 12
                sheet.paste(im, (x_cursor, py), im)
                draw.text((x_cursor, baseline_y), f"{sz}px", fill=txt_rgb)
                x_cursor += max(sz + 76, 136)

        draw_scale_band(84, (243, 244, 246), (30, 41, 59), "ROW 1 · LIGHT CAD RIBBON / PRINT SURFACE (#F3F4F6)", svg_path)
        draw_scale_band(414, (24, 26, 31), (226, 232, 240), "ROW 2 · DARK WORKSTATION / HMI / WINDOWS TASKBAR (#181A1F)", dark_src)

        # Row 3: Form & Orientation stress tiles (6 tiles)
        row3_y = 750
        tile_w, tile_h = 216, 230
        gap = 18
        gray_img = ImageOps.grayscale(base_img.resize((160, 160), Image.Resampling.LANCZOS)).convert("RGBA")
        gray_img.putalpha(base_img.resize((160, 160), Image.Resampling.LANCZOS).split()[3])
        blur_img = black_img.resize((160, 160), Image.Resampling.LANCZOS).filter(ImageFilter.GaussianBlur(radius=4.5))
        mirror_img = ImageOps.mirror(base_img.resize((160, 160), Image.Resampling.LANCZOS))
        rot90_img = base_img.resize((160, 160), Image.Resampling.LANCZOS).rotate(-90)
        rot180_img = base_img.resize((160, 160), Image.Resampling.LANCZOS).rotate(180)

        tiles = [
            ("1-BIT BLACK", (255, 255, 255), (30, 41, 59), black_img.resize((160, 160), Image.Resampling.LANCZOS)),
            ("1-BIT REVERSED", (17, 17, 17), (241, 245, 249), white_img.resize((160, 160), Image.Resampling.LANCZOS)),
            ("GRAYSCALE L*", (245, 245, 245), (30, 41, 59), gray_img),
            ("SQUINT / BLUR", (255, 255, 255), (30, 41, 59), blur_img),
            ("MIRROR FLIP", (255, 255, 255), (30, 41, 59), mirror_img),
            ("ROTATE 90 / 180", (255, 255, 255), (30, 41, 59), rot180_img),
        ]

        for i, (tlabel, tbg, ttxt, tim) in enumerate(tiles):
            tx = 24 + i * (tile_w + gap)
            draw.rectangle([tx, row3_y, tx + tile_w, row3_y + tile_h], fill=tbg, outline=(203, 213, 225))
            draw.text((tx + 12, row3_y + 10), tlabel, fill=ttxt)
            if tlabel == "ROTATE 90 / 180":
                r90 = rot90_img.resize((84, 84), Image.Resampling.LANCZOS)
                r180 = rot180_img.resize((84, 84), Image.Resampling.LANCZOS)
                sheet.paste(r90, (tx + 16, row3_y + 72), r90)
                sheet.paste(r180, (tx + 114, row3_y + 72), r180)
                draw.text((tx + 36, row3_y + 170), "90°", fill=ttxt)
                draw.text((tx + 132, row3_y + 170), "180°", fill=ttxt)
            else:
                sheet.paste(tim, (tx + (tile_w - 160) // 2, row3_y + 44), tim)

        # Row 4: CVD simulations (Deuteranopia + Protanopia on light & dark)
        row4_y = 1004
        row4_h = 250
        small_src = base_img.resize((150, 150), Image.Resampling.LANCZOS)
        small_dark = dark_base_img.resize((150, 150), Image.Resampling.LANCZOS)
        deut = _apply_cvd_to_image(small_src, "deuteranopia")
        deut_dark = _apply_cvd_to_image(small_dark, "deuteranopia")
        prot = _apply_cvd_to_image(small_src, "protanopia")
        prot_dark = _apply_cvd_to_image(small_dark, "protanopia")

        cvd_panels = [
            ("CVD · DEUTERANOPIA (LIGHT)", (245, 247, 249), (30, 41, 59), deut),
            ("CVD · DEUTERANOPIA (DARK)", (24, 26, 31), (226, 232, 240), deut_dark),
            ("CVD · PROTANOPIA (LIGHT)", (245, 247, 249), (30, 41, 59), prot),
            ("CVD · PROTANOPIA (DARK)", (24, 26, 31), (226, 232, 240), prot_dark),
        ]
        pw = (W - 48 - 3 * gap) // 4
        for i, (clabel, cbg, ctxt, cim) in enumerate(cvd_panels):
            cx = 24 + i * (pw + gap)
            draw.rectangle([cx, row4_y, cx + pw, row4_y + row4_h], fill=cbg, outline=(203, 213, 225))
            draw.text((cx + 14, row4_y + 12), clabel, fill=ctxt)
            sheet.paste(cim, (cx + (pw - 150) // 2, row4_y + 58), cim)

        sheet.save(out_p, format="PNG")
    return out_p


def main() -> int:
    parser = argparse.ArgumentParser(description="Render L4 multi-scale & CVD visual inspection sheet.")
    parser.add_argument("--svg", required=True, help="Path to master.svg.")
    parser.add_argument("--out", required=True, help="Output PNG path.")
    parser.add_argument("--black-svg", help="Optional 1-bit black SVG.")
    parser.add_argument("--white-svg", help="Optional 1-bit white SVG.")
    parser.add_argument("--dark-svg", help="Optional dark-surface color SVG.")
    parser.add_argument("--title", default="L4 INDUSTRIAL SCALE & REALITY REVIEW SHEET")
    args = parser.parse_args()

    out = render_sheet(args.svg, args.out, args.black_svg, args.white_svg, args.dark_svg, args.title)
    print(common.dump_json({"status": "PASS", "review_sheet_png": str(out)}), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
