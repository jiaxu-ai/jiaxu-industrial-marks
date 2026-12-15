# Inspiration Curation & Distillation Protocol (SOP-B · C0 → C4)

Use this mode whenever the user supplies Pinterest boards, Behance case studies, design books, or local screenshot folders to expand `jiaxu-industrial-marks` **without turning the skill into a style mashup or leaking copyrighted marks**.

## C0 · Source & Quality Triage (Reject Clichés First)

Evaluate every reference image before abstracting a single rule:

- **PASS C0 only if**:
  1. The mark holds strong structure in **1-bit monochrome** and at **32 px** (not a weak graphic rescued by photorealistic 3D mockups).
  2. It belongs authentically to manufacturing, machining, robotics, heavy industry, architecture, construction, or engineering software (or offers a rigorously justifiable cross-disciplinary structural grid).
  3. It avoids Freepik/stock-template tropes (multi-tooth literal cogs, excavator/wrench clip-art shields, cyan-magenta real-estate roofs, `YOUR SLOGAN HERE` badges, glossy consumer squircles).
- **REJECT at C0**: Log rejected items as explicit counter-examples in `anti-cliche-and-safety.md` if they illustrate a recurring failure mode (e.g., hairline architectural wireframes that snap at 16 px or laser etching).

## C1 · Structural Abstraction & De-Branding (Rules Only, Never Pixels)

For each C0-passing reference, extract **only transferable structural DNA**:

1. **Geometric primitives & angle family** (e.g., 180° rotational dual-half, 45° chamfer, 30°/60° isometric fold, parallel equal-weight tracks).
2. **Proportion & tolerance metrics** (module grid, stroke-to-gap ratio, negative-space counterform trick).
3. **Typography & layout mechanics** (headline/annotation contrast, 1 px Bento spec grid, 3-column numbered index).
4. **Color role architecture & tactile substrates** (ground vs primary vs single signal ratio; anodized aluminum, debossed stock, concrete, scaffolding mesh).
5. **De-branding firewall**: Strip ALL brand names, studio names, copyrighted silhouettes, and trademarked letter combinations from the final rules. Never copy raw images into the skill package.

## C2 · Classification & Mandatory Collision Rules

Decide where the abstracted DNA belongs:
- **Reinforces an existing Archetype (`A1`–`A6`)**: Append concise rule refinement to that single `references/archetypes/A*.md`.
- **New Orthogonal Atom (e.g., `FORM-11`)**: Add card to `references/atoms/` AND update `references/compatibility-matrix.yaml`.
- **New Pure Archetype (e.g., `A7`)**: Only create when the aesthetic worldview is internally coherent AND incompatible with all existing `A1`–`A6`.

**Hard Rule**: No new atom or archetype may be merged unless you also add **at least 2 explicit `forbidden_*` or `hard_pair_collisions` entries** in `compatibility-matrix.yaml`. Elements without exclusion boundaries cause style mashups!

## C3 · Anti-Contamination Regression Test

After updating any reference file:
1. Run `python3 -m unittest discover -s tests -v`.
2. Dry-run `S1` routing on 3 fixed benchmark briefs:
   - Benchmark 1: 5-axis CNC mold factory + Windows CAD plugin (`cnc_machining_and_molds`)
   - Benchmark 2: Heavy structural steel & tower-crane contractor (`construction_and_civil_eng`)
   - Benchmark 3: Boutique minimalist architecture practice (`architecture_and_materials`)
3. Confirm every generated `genome_manifest` passes `check_genome.py` with zero cross-contamination (e.g., architecture studio never inherits anodized hardware neon or stencil crate cuts).

## C4 · Lightweight Archive Commit

- Keep raw third-party reference images strictly in local ignored folders (`private-references/` or `moodboards/`, listed in `.gitignore`).
- Verify `SKILL.md` stays `< 350` lines and `genome-index.yaml` stays `< 150` lines.
- Commit only distilled, copyright-clean YAML/Markdown rules and passing regression tests.
