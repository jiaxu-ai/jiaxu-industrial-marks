# Five-Layer Verification & Repair Protocol (SOP-A · S4 & S5)

Every mark must pass objective verification before `CHECKPOINT-2` sign-off. Scripts measure what is broken; visual inspection verifies real-pixel readability; human sign-off approves strategic direction.

## 1. 100-Point Industrial Evaluation Rubric

**Pass threshold**: Total score **`>= 85 / 100`** AND **`0` hard-gate failures**.

| # | Dimension | Weight | Pass Criteria |
|---|---|:---:|---|
| 1 | **Sector Fit & Anti-Slop** | 20 | Authentic industrial/architectural poise; passes Reflex Test; zero unapproved clichés |
| 2 | **Geometric Craft & Economy** | 20 | Unified grid/radii/chamfer family; zero unexplained 0.3°–3.0° angles; clean arc/line primitives; optical corrections applied |
| 3 | **1-Bit & Multi-Scale Survival** | 20 | 100% clear in 1-bit pure black/white; readable at 16 px CAD toolbar / favicon and unmistakable at 100 m facade |
| 4 | **Physical Fabrication Readiness** | 15 | Meets `fabrication_floor` min wall/gap ratios; zero unbridged islands in `cutout` mode; clean DXF R12 round-trip |
| 5 | **Color, CVD & EHS Safety** | 10 | Strong grayscale `L*` separation; APCA `Lc >= 60`; CVD safe; no ISO 3864 safety-sign collision; zero fabricated print/coating codes |
| 6 | **Distinctiveness & Originality** | 10 | Differs from category peers on `>= 3` originality dimensions; zero external brand/designer imitation |
| 7 | **Production Handoff Hygiene** | 5 | Outlined paths only; zero `<text>`/`<image>`/`<filter>`/fake knockouts; clean desktop `.ico`/`.icns` & mobile specs |

## 2. Eight Hard Rejection Gates (Any FAIL Blocks Delivery)

1. **`no_live_text_raster_filter_foreignobject`**: Master SVG contains `<text>`, `<tspan>`, `<image>`, `<filter>`, or `<foreignObject>`.
2. **`no_white_fake_knockout`**: White shapes painted over dark fills instead of true compound paths / Boolean cutouts.
3. **`survives_1bit_monochrome`**: Stripping color/gradients collapses structure or readability.
4. **`meets_fabrication_floor_ratios`**: Thin strokes or tight gaps violate `style-profile.yaml` thresholds for the locked `fabrication_floor`.
5. **`stencil_zero_unbridged_islands_if_required`**: `fabrication_floor == cutout_stencil` yet closed counters drop out without `>= 1/18` bridges.
6. **`passes_anti_slop_and_genome_budget`**: Exceeds 1 Archetype / 1+1 Form budget, violates `compatibility-matrix.yaml`, or ships an unjustified industry cliché.
7. **`no_iso_3864_safety_collision`**: Factory/site mark mimics ISO 7010 / GB 2894 warning triangle or prohibition red slash.
8. **`no_fabricated_print_or_coating_codes`**: Unverified CMYK (without named ICC profile) or guessed RAL/Pantone/NCS codes included as factual specs.

## 3. Five Verification Layers (`L1 → L5`)

| Layer | Script / Action | Verified Evidence |
|---|---|---|
| **L1 · Genome & Originality** | `scripts/check_genome.py` | 0 matrix collisions, 0 budget overruns, 0 external brand refs |
| **L2 · Vector & Geometry** | `scripts/industrial_svg_audit.py` | Clean viewBox, 0 live text/filter/raster/fake-knockout, 0 near-miss angles |
| **L3 · Fabrication & DXF** | `scripts/industrial_svg_audit.py --floor <F>` + `scripts/geometry_blueprint.py --verify-dxf` | Min feature/gap ratio pass, stencil island check, DXF round-trip contour & bbox match `< 0.1%` |
| **L4 · Multi-Scale Visual Reality** | `scripts/render_review_sheet.py` → **MUST inspect PNG visually** | `16/24/32/64/256px`, light/dark CAD desktop, 1-bit, grayscale, blur, mirror, 90°/180° rotation |
| **L5 · Color, CVD & Safety** | `scripts/color_safety_audit.py` | Grayscale `ΔL*`, APCA `Lc`, Deuteranopia/Protanopia `ΔE2000`, ISO 3864 guard, honest `null` print refs |

## 4. Symptom → Root Cause → Targeted Repair Table (S5)

Fix **only the 1–2 lowest-scoring root causes per round** in upstream source files (`geometry.json`, `master.svg`, `palette.json`). Never fix a semantic flaw with surface polish.

| Symptom | Likely Root Cause | Targeted Upstream Fix |
|---|---|---|
| Mark feels like a style mashup ("缝合怪") | Mixed two archetypes or two corner languages | Re-lock single Archetype in `01-directions.json`; strip non-native atoms |
| 16 px / 24 px toolbar blurs to gray | Gaps `< 1/16` or multi-track hairlines | Merge shapes, widen gaps to `>= 1/16`, or derive dedicated 16 px reduced companion |
| Laser-etched steel / reversed mark looks bloated | Optical irradiation on dark ground | Generate `master-reversed-thinned.svg` inset by 2–4% |
| Sheet-metal cutout drops center island | Closed counter (`O`/`A`/`D`/ring) lacks bridge | Open structural bridge `>= 1/18` aligned to grid axis (`FORM-05`) |
| Near-miss angle warning (`0.3°–3.0°`) | Hand-typed decimals off clean axes | Snap vertices in `geometry.json` to `0/15/30/45/60/90°` |
| White hole disappears on colored background | Fake white knockout overlay | Rebuild as single compound path with `fill-rule="evenodd"` or reverse winding |
| Looks like generic factory/real-estate template | Literal cog, wrench, roof, or cyan circuit | Replace literal noun with structural force/joint/tolerance metaphor |
| Fails CVD or grayscale separation | Adjacent hues have near-equal CIE `L*` | Increase luminance separation (`ΔL* >= 25`) or add explicit structural gap |
| ISO 3864 warning triggered | Yellow/black triangle or red circle-slash | Break triangular warning contour or shift yellow toward warm ochre/amber + dark slate |

## 5. Three-Round Circuit Breaker

- Round 1 → fix worst 1–2 structural/gate issues → re-run `verify_all.py`.
- Round 2 → fix remaining geometry/scale/color issues → re-run `verify_all.py`.
- Round 3 → final targeted pass.
- **If Round 3 still fails a hard gate**: STOP auto-repair immediately. Report the exact physical/visual conflict (e.g., *"Full 6-character Chinese name cannot meet 12 mm laser gap floor"*) and ask the user to approve a structural split (e.g., full horizontal wordmark + standalone 1-character / geometric emblem for micro-stamping and 16 px icon).
