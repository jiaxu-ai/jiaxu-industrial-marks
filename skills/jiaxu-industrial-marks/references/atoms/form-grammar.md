# Form Grammar Atoms (`FORM-01` – `FORM-10`) & Monogram 8-Matrix

Load **ONLY** the atoms whitelisted for your chosen Archetype in `references/compatibility-matrix.yaml`. Every concept locks **1 primary Form atom** (plus at most **1 compatible secondary atom**).

---

## Atomic Form Cards

### `FORM-01` · 180° Rotational Dual-Half Interlock
- **Mechanism**: Build one asymmetric geometric half-module and duplicate it rotated `180°` around the center so the separation channel forms a purposeful negative-space counterform (letter, joint, blade, or leaf/flow gap).
- **Best for**: Precision parts, mating tolerances, dual-process workflows, logistics, robotics joints (`A1`, `A3`, `A4`, `A5`).
- **Tolerances**: Keep central gap `>= 1/20` of mark size so 16 px & laser etching stay open.

### `FORM-02` · Wordmark-Derived 45° Chamfer Bracket
- **Mechanism**: Apply consistent `45°` (or `30°`) mechanical chamfers to outer corners of a heavy geometric mark, then extract those exact corner angles as reusable framing brackets, image masks, and layout dividers across the entire VI.
- **Best for**: Construction engineering, heavy machinery, CNC tooling, CAD software (`A2`, `A3`).
- **Tolerances**: Chamfer leg `>= 1/12` of mark side so the cut reads cleanly at 24–32 px rather than looking like accidental pixel blur.

### `FORM-03` · Multi-Track Parallel Mitered Monoline
- **Mechanism**: 2–3 strictly parallel equal-weight strokes turning on clean angles (`30°/45°/90°`) with sharp mitered or diagonal terminal cuts—conveying CNC toolpaths, laser beams, surface finishing, or continuous industrial flow.
- **Best for**: Laser/machining, surface processing, CAM software, fluid/process industry (`A5`).
- **Tolerances**: Track width `>= 1/22` and inter-track gap `>= 1/22`. **Forbidden** for `cutout_stencil`, `casting_embroidery`, and `cad_toolbar_16px`. Always expand strokes to closed fills in `master.svg`.

### `FORM-04` · Monolithic Mass with Negative-Space Carve
- **Mechanism**: Start from a heavy, stable outer geometric mass (square, chamfered slab, or bold block) and subtract 1–2 razor-clean geometric channels to reveal initials or structural forces—like milled steel or cast concrete voids.
- **Best for**: Heavy industry, carbon/metals, robotics startups, dark hardware app icons (`A2`, `A3`, `A4`).
- **Tolerances**: Excels across all fabrication floors (16 px, 100 m facade, CNC, casting, embossing).

### `FORM-05` · Zero-Island Stencil Fabrication Bridge
- **Mechanism**: Construct every enclosed counter (`O`, `A`, `D`, `P`, hollow polygons) with deliberate structural bridges (`width >= 1/18`) aligned along the primary grid axis so the mark can be plasma/laser-cut out of single-sheet steel or spray-stenciled onto crates without any interior piece falling out.
- **Best for**: Sheet-metal fabrication, equipment manufacturing, industrial logistics, packaging (`A2`, `A5`).
- **Tolerances**: Mandatory topological audit (`unbridged_islands == 0`).

### `FORM-06` · Horizontal Datum Bar & Micro-Anchor
- **Mechanism**: Pair a disciplined wordmark or clean geometric symbol with a calibrated horizontal measuring/datum bar (macron above lead glyph or extended ground baseline) and optional corner alignment crosshairs—evoking architectural elevation benchmarks.
- **Best for**: Architecture studios, bespoke construction, metrology, engineering consultancies (`A1`, `A6`).
- **Tolerances**: In micro-sizes (`<= 24 px`) or `laser_etch_12mm`, ensure bar thickness `>= 1/24` or omit micro-crosshairs in the reduced companion mark.

### `FORM-07` · 30°/60° Isometric Folded Ribbon / Plane
- **Mechanism**: Construct a single manufacturable geometric ribbon or folded planar structure on a strict `30°/60°` isometric grid, separating faces via 2–3 disciplined value steps (flat solid fills, never muddy blurs) while keeping a strong 1-bit silhouette via negative seams.
- **Best for**: CAD/CAM/3D software, additive manufacturing, robotics, modular architecture (`A3`, `A5`).
- **Tolerances**: Mandatory binding with `GRID-03`; forbidden with orthogonal `GRID-02` and `cutout_stencil`.

### `FORM-08` · Architectural Plan / Section Wall Cut
- **Mechanism**: Treat letterforms or abstract marks as architectural floor-plan walls, door openings, load-bearing columns, or cantilevered section cuts—uniform wall thickness `w` with deliberate spatial voids and structural overhang tension.
- **Best for**: Architecture practices, structural engineering, BIM, precast/facade materials (`A1`, `A4`, `A6`).
- **Tolerances**: Wall thickness `>= 1/18` for logos; avoid ultra-thin wireframe hairlines in primary marks.

### `FORM-09` · Negative-Space Industrial Pun in Heavy Letterform
- **Mechanism**: Never draw literal tool clip-art. Instead, construct an ultra-solid heavy geometric/slab letterform (`H`, `M`, `T`, `K`, etc.) and carve **one** ultra-simplified industrial part/tool silhouette cleanly out of its internal negative space—so the letter remains 100% legible at 16 px even before the viewer notices the hidden pun.
- **Best for**: Tooling, hardware manufacturing, construction contracting, maintenance equipment (`A2`).
- **Tolerances**: Strictly 1-bit solid construction, minimum wall `>= 1/16`; incompatible with `FORM-03` thin tracks and `A6` editorial serifs.

### `FORM-10` · Isometric Corner Fold & 30° Perspective Lockup
- **Mechanism**: Two intersecting isometric planes (`120°` corner junction)—one solid architectural mass or shadowed triangle floor, one structured closed frame—optionally locking crisp typography onto the `30°` isometric face.
- **Best for**: Spatial/architectural brands, modular construction, structural systems (`A1`, `A4`).
- **Tolerances**: Frame stroke `>= 1/22` (never hairline!); forbidden for `cad_toolbar_16px`, `casting_embroidery`, `cutout_stencil`, and `GRID-02`.

---

## Industrial Single-Letter Monogram 8-Pattern Matrix
*(Distilled from modernist geometric monogram archives—ideal when manufacturing/construction company names are long and require an authoritative single- or two-letter emblem.)*

| # | Pattern | Construction Logic | Best Archetype |
|---|---|---|---|
| 1 | **Diamond Split** | Letter carved inside a `45°` rotated square by sharp negative wedges | `A1`, `A2` |
| 2 | **Structural Column Rhythm** | Vertical load-bearing bars of equal pitch with cut-out bays forming the letter | `A1`, `A4` |
| 3 | **180° Interlocking Halves** | Two identical L/U/Z primitives rotated `180°` with calibrated tolerance seam | `A1`, `A3`, `A5` |
| 4 | **Chamfered Heavy Block** | Monolithic square letter with `45°` milled exterior/interior bevels | `A2`, `A3` |
| 5 | **Multi-Track Continuous Fold** | Parallel equal-weight ribbon folding continuously around sharp miters | `A5` |
| 6 | **Negative-Space Component Pun** | Thick slab letter whose counter carves a precision joint, beam, or tool profile | `A2` (`FORM-09`) |
| 7 | **Stencil Bridge Cut** | Modular glyph segmented by aligned laser-cut bridges (`>= 1/18`) | `A2`, `A5` (`FORM-05`) |
| 8 | **Cantilevered Section Frame** | Asymmetric wall/beam overhang balancing solid mass against open architectural void | `A4`, `A6` (`FORM-08`) |
