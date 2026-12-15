# jiaxu-industrial-marks

[中文说明](./README.zh-CN.md)

An open-source **Agent Skill** for designing, reconstructing, auditing, and packaging production-ready **logos, brand marks, and industrial app icons** for **manufacturing, CNC machining, robotics, heavy industry, architecture, civil engineering, and industrial software (CAD / CAM / BIM / MES / ERP / HMI)**.

Generic consumer/SaaS logo skills optimize for cute rounded mascots, gradients, and phone screens—and systematically fail real-world factories and construction sites (producing clip-art gears, 3-triangle roofs, fake white knockouts, unmilled hairlines, or accidental ISO safety-sign collisions). `jiaxu-industrial-marks` solves this with an **Anti-Frankenstein Design Genome**, **parametric SVG + DXF R12 blueprint engineering**, and a **5-layer verification SOP**.

---

## Key Capabilities

1. **Anti-Frankenstein Design Genome (Zero Style Mashups)**
   - **6 mutually exclusive Macro-Archetypes (`A1`–`A6`)**:
     - `A1` Swiss Blueprint & Spec System
     - `A2` Chamfered Monolith & Bracket
     - `A3` Anodized Hardware & Telemetry *(primary lane for CAD/CAM/robotics app icons)*
     - `A4` Tactile Materiality & Restraint
     - `A5` Precision Multi-Track & Path
     - `A6` Architectural Editorial Contrast
   - **10 orthogonal Form Atoms (`FORM-01`–`FORM-10`)** + Grids (`GRID-01`–`05`) + Typography (`TYPE-01`–`04`) + Color/Surface layers (`COLOR-01`–`04`, `SURF-01`–`05`) + **Industrial Single-Letter Monogram 8-Pattern Matrix**.
   - **Context-Isolated Progressive Loading** + machine-checked **`compatibility-matrix.yaml`** (`scripts/check_genome.py`) enforcing strict budgets and pair exclusions.

2. **SOP-A: End-to-End Execution & 5-Layer Verification (`S0 → S6`)**
   - **L1 · Genome & Originality**: Anti-Frankenstein collision check, Reflex Test, zero external brand/artist references.
   - **L2 · Vector & Geometry**: Hard fail on live `<text>`, `<image>`, `<filter>`, `<foreignObject>`, and white fake knockouts; flags `0.3°–3.0°` near-miss angles.
   - **L3 · Fabrication & CAD Round-Trip**: Checks minimum wall/gap ratios per `fabrication_floor` (`cad_toolbar_16px`, `laser_etch_12mm`, `cnc_machining`, `casting_embroidery`, `cutout_stencil`), detects unbridged stencil islands, exports **pure-Python DXF R12**, and round-trip parses DXF contours (`< 0.1%` aspect delta).
   - **L4 · Multi-Scale Visual Reality**: Renders `scale-test-sheet.png` (`16/24/32/64/128/256 px` on light CAD & dark workstation desktops, 1-bit black/white, grayscale, blur, mirror, `90°/180°` rotation, and CVD previews).
   - **L5 · Color Science, CVD & EHS Safety**: Exact OKLCH, Bradford **CIELAB D50**, APCA `Lc`, Viénot Deuteranopia/Protanopia `ΔE2000`, **ISO 3864 / GB 2893 safety-sign collision guard**, and hard rejection of fabricated CMYK/RAL/Pantone codes.
   - Emits machine-readable **`verification-receipt.json`** (pass threshold `>= 85/100` with `0` hard-gate failures).

3. **SOP-B: Curate Mode (`C0 → C4`)**
   - Safely distills Pinterest boards, Behance case studies, or local moodboard screenshots into copyright-clean structural rules with mandatory exclusion boundaries and anti-contamination regression checks.

4. **Industrial Production Handoff (`export_industrial_kit.py`)**
   - Pure vector masters (`logo-color.svg`, `logo-1bit-black.svg`, `logo-1bit-white.svg`, `logo-reversed-thinned.svg`, `logo-cnc.dxf`, `logo-outline.pdf`)
   - Same-source parametric `geometry.json` + `construction-blueprint.{svg,png}`
   - Cross-platform software icons (`app.ico` multi-size, `app.icns`, opaque `ios-1024.png`, Android adaptive layers, `16/24 px` CAD toolbar PNGs)
   - Interactive HTML Engineering Brand Spec Book (`brand-engineering-spec.html`) + `tokens.json` + `HANDOFF.md`

---

## Installation

### Using `skills` CLI (Claude Code / Codex / Cursor / Antigravity)
```bash
npx skills add https://github.com/jiaxu-ai/jiaxu-industrial-marks --skill jiaxu-industrial-marks
```

### Manual Clone & Symlink
```bash
git clone https://github.com/jiaxu-ai/jiaxu-industrial-marks.git
ln -s "$(pwd)/jiaxu-industrial-marks/skills/jiaxu-industrial-marks" ~/.agents/skills/jiaxu-industrial-marks
```

### Requirements (for verification & export scripts)
- Python 3.10+ (`pyyaml`, `pillow`)
- SVG rasterizer: `rsvg-convert` (`brew install librsvg` on macOS / `apt install librsvg2-bin` on Linux) or `resvg`
- Optional: macOS `iconutil` (built-in) for `.icns` export

---

## Verify Locally

```bash
python3 -m unittest discover -s tests -v
```

## License

MIT © Jiaxu AI
