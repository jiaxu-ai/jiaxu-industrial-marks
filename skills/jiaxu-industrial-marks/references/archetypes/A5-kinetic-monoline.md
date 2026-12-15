# Archetype `A5`: Precision Multi-Track & Path (多轨连续工艺线标)

> **Context-Isolation Rule**: While executing an `A5` concept, ignore all other archetypes (`A1`–`A4`, `A6`). Never combine parallel monoline tracks with heavy solid block faces (`FORM-04`, `FORM-09`), editorial serifs (`TYPE-03`), or rough concrete debossing (`SURF-03`).

## 1. Visual Worldview
**Continuous engineering motion translated into crisp geometric paths.** Evokes CNC toolpaths, 5-axis laser kerfs, rotational surface finishing, fluid dynamics, and automated conveyor trajectories—disciplined, kinetic, and cleanly terminated.

## 2. Whitelisted Atoms (Strict Budget)
- **Native Forms** (pick 1 primary, optional +1): `FORM-03` (2–3 track parallel mitered monoline), `FORM-05` (zero-island laser stencil path), `FORM-07` (30°/60° folded continuous ribbon — ONLY with `GRID-03`), `FORM-01` (180° rotational continuous loop).
- **Native Grids** (pick 1): `GRID-01` (16×16 / 24×24 integer module), `GRID-03` (30°/60° isometric), `GRID-04` (1 px wireframe catalog spec grid).
- **Native Types** (pick 1): `TYPE-02` (constructed grotesk), `TYPE-01` (extended geometric sans + monospace).
- **Native Colors** (pick 1): `COLOR-01` (charcoal + single industrial signal), `COLOR-04` (pure black/white), `COLOR-03` (blueprint navy + copper/cyan).
- **Native Surfaces** (VI/Icon layer only): `SURF-01`, `SURF-04`.
- **Forbidden**: `FORM-04`, `FORM-06`, `FORM-09`, `TYPE-03`, `SURF-03`.

## 3. Geometric & Fabrication Rules
- **Strict track/gap discipline**: Maximum **2–3 parallel tracks** (never 4+, which turn to gray moiré). Every track width `w` and inter-track gap `g` MUST satisfy `w >= 1/22` and `g >= 1/22` of the mark size.
- **Fabrication floor gate**: Automatically **ineligible** when `fabrication_floor` is `casting_embroidery` or `cad_toolbar_16px` unless a dedicated single-track simplified companion icon is paired.
- **Clean terminals**: Cut all track ends at one unified angle (`0°/90°` orthogonal OR `45°/60°` mitered diagonal—never mixed rounded + flat ends).
- **Expand all strokes**: In `master.svg` and `master-cnc.dxf`, convert every `<path stroke="...">` into exact closed filled outline polygons so CNC/laser/cutters read real geometry.

## 4. Exploration / Prompt Recipe (De-Branded)
```text
Clean flat 1-bit black-and-white geometric industrial mark on white square canvas for [laser machining / surface engineering / CAM toolpath / automation essence].
Continuous 2-to-3 parallel equal-weight geometric tracks constructed on clean 45-degree and 90-degree turns with sharp diagonal miter terminals, evoking precision toolpath flow and mechanical continuity.
Generous consistent gaps between tracks (>= 1/20 of mark width), zero gradients, zero glow, zero literal arrows or gears, zero text.
```

## 5. Failure Modes Specific to `A5`
- **Track collapse at 24–32 px**: Too many thin parallel stripes turn into muddy halftone gray. Limit to 2–3 bold tracks and verify explicitly at 32 px on `scale-test-sheet.png`.
- **Unexpanded `<path stroke>` in final SVG**: Fails `L2` SVG audit and breaks DXF outer-contour milling. Always outline strokes before `S4`.
