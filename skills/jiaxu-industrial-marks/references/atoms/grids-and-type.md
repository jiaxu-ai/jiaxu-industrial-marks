# Grid & Typography Atoms (`GRID-01` – `GRID-05`, `TYPE-01` – `TYPE-04`)

Lock **1 Grid atom** and **1 Type pair** per concept, obeying `references/compatibility-matrix.yaml`.

---

## Grid Atoms

- **`GRID-01` · Integer Engineering Module (`8×8` / `12×12` / `16×16` / `24×24`)**
  - All primary stroke widths, gaps, chamfers, and clear-space `X` units are integer multiples of base unit `U`. Ideal for CNC, industrial software icons, and geometric monograms.
- **`GRID-02` · DIN `1:√2` Architectural Sheet Ratio**
  - Proportions derived from ISO 216 (`A1`/`A3`/`A4`) architectural drawing sheets (`1 : 1.414`). Clean orthogonal alignment; **forbidden with 30°/60° isometric forms (`FORM-07`, `FORM-10`)**.
- **`GRID-03` · 30°/60° Isometric Triangular Grid**
  - Strict axonometric lattice (`±30°` horizontals, `90°` verticals) for extruded folds, folded ribbons, and architectural corner volumes (`FORM-07`, `FORM-10`).
- **`GRID-04` · Exposed 1 px Bento Spec Grid (VI & Presentation Cards)**
  - Visible crisp 1 px hairline cell divisions carrying structured metadata (Part ID, revision code, clearance level, wireframe preview, tolerance callout). Used on spec sheets, hardware ID cards, and brand books—not inside the 16 px icon itself.
- **`GRID-05` · Swiss 3-Column Technical Index (`01 / 02 / 03`)**
  - Left-aligned dense technical index lists paired with oversized hero mark or material macro shot.

---

## Typography Pair Atoms (Anti-Cliché Verified)

> **Warning**: Never default blindly to unmodified `Barlow Condensed` (measured LLM construction stereotype) or stock `Inter` without deliberate customization. Always verify commercial license allows logo use, and convert all final wordmark glyphs to outlined SVG paths.

- **`TYPE-01` · Extended Geometric Sans + Technical Monospace Metadata**
  - *Lineage*: Wide industrial grotesque / extended sans (e.g., *Eurostile/Microgramma lineage, Space Grotesk customized, Jura, Archivo Expanded, Noto Sans SC Bold* for CJK) + crisp engineering monospace (*IBM Plex Mono, JetBrains Mono*) for micro-labels (`REV 04 · TOL ±0.02`, `LOAD 01/20`).
  - *Best for*: `A1`, `A3`, `A5`.
- **`TYPE-02` · Constructed Grotesk + Ultra-Light Technical Grotesk**
  - *Lineage*: Crisp neo-grotesque / Swiss grotesque (*Neue Haas / Akzidenz-Grotesk / Aktiv / FK Grotesk / Instrument Sans / Source Han Sans Bold*) paired with a disciplined thin/light engineering tabular companion for spec tables and numeric callouts.
  - *Best for*: `A1`, `A2`, `A3`, `A4`, `A5` (the most versatile industrial backbone).
- **`TYPE-03` · Architectural Editorial Serif + Precision Annotation Sans**
  - *Lineage*: High-contrast architectural / literary editorial serif (*Editorial New / Rhymes / Instrument Serif / Source Han Serif SemiBold*) paired with clean, neutral technical annotation sans (*Selecta / Helvetica Neue / IBM Plex Sans*).
  - *Best for*: `A4`, `A6` ONLY. **Forbidden** with `A2`, `A3`, `A5`, stencil cutouts (`FORM-05`), or neon safety accents (`COLOR-01`).
- **`TYPE-04` · Custom Chamfered / Stencil Display + DIN Engineering Body**
  - *Lineage*: Custom-cut heavy block/chamfered or bridged-stencil display logotype paired with DIN-lineage tabular sans (*DIN 1451 / Bahnschrift / Rajdhani carefully customized / HarmonyOS Sans*) for engineering clarity.
  - *Best for*: `A2` ONLY. Always draw custom letterforms as true geometric paths rather than typing raw stock stencil fonts.
