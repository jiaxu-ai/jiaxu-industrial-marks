# Anti-Cliché Firewall, EHS Safety Guard & Honest Reproduction

## 1. The 9 Industrial AI Slops (Default Reject List)

Before drafting concepts in `S1`, explicitly declare 3 sector-specific clichés to avoid. Unless the client explicitly owns legacy equity and justifies retention in writing, reject all 9:

1. **Literal Multi-Tooth Cog / Gear**: 10+ tiny gear teeth blur into a fuzzy ring at 24 px and fail CNC/laser etching.
2. **Clip-Art Wrench, Hammer, Excavator, or Hardhat Shield**: Reads as a generic stock badge rather than an engineered brand.
3. **3-Triangle Roofline / Bar-Chart Skyscraper Silhouette**: Commodity real-estate template; conveys zero architectural space or structural engineering.
4. **Glowing Cyan/Purple Circuit Traces & Hexagon Node Webs**: Generic "AI smart manufacturing" cliché; collapses in 1-bit monochrome.
5. **Swooshing Orbit Ring / Globe**: Dated 1990s export-trading cliché with fragile tapering tips.
6. **Unmodified `Barlow Condensed` / `Impact` Bold Italic in a Shield or Hex**: Empirically measured top LLM stereotype for construction and logistics briefs.
7. **Fake Brushed Chrome / 3D Bevel Metallic Gradients in Master Logo**: Fails laser marking, metal stamping, embroidery, and 16 px toolbars.
8. **Hairline Perspective Blueprints Used as Primary Micro-Mark**: Ultra-thin architectural wireframe illustrations look refined on posters but vanish completely at 16–32 px or 12 mm steel nameplates (use only as large-format secondary graphics).
9. **Consumer Playful Soft-3D Squircles / Glassmorphism Blobs for CAD/Robotics Icons**: Undermines engineering authority on professional workstations.

## 2. The Reflex Test (Mandatory in S2)

Ask of every proposed mark, font, and palette:
> **"Could I hand this exact same concept to three unrelated competitors in this industry without changing a thing?"**

If the answer is **yes**, the idea is a category stereotype, not an identity. Replace the metaphor or geometric mechanism before presenting.

## 3. ISO 3864 / GB 2893 / ISO 7010 Industrial Safety-Sign Guardrail

Unlike consumer apps, industrial and construction marks appear on **machinery housings, factory walls, hardhats, crane booms, and chemical/electrical enclosures**. Accidental resemblance to standardized EHS safety signs creates genuine workplace hazards:

- **Warning Sign Collision (High Risk)**: Equilateral triangle (or sharp chevron border) + high-chroma safety yellow (`OKLCH H ≈ 75°–100°`) + black icon/stripe pattern.
  - *Mitigation*: If using black + amber/yellow (heavy machinery heritage), use monolithic rectangular/chamfered block geometry, avoid triangular frames, and shift hue slightly warmer toward industrial amber/ochre.
- **Prohibition Sign Collision (High Risk)**: Saturated red circle with diagonal crossbar slash.
- **Mandatory / Safe Condition Caution**: Solid blue circle with white pictogram or solid green square with white cross/arrow—avoid mimicking standard PPE or emergency-exit signage silhouettes on factory doors/equipment.

## 4. Honest Industrial Color, Print & Coating Reproduction

Scripts compute exact mathematical spaces; **never invent physical standards**.

| Space / Standard | Policy |
|---|---|
| **sRGB HEX, OKLCH, CIELAB D50** | Computed deterministically by `scripts/color_safety_audit.py`. Label Lab D50 as `source: derived_from_sRGB`. |
| **Grayscale CIE `L*`, APCA `Lc`, CVD (Deuteranopia / Protanopia)** | Measured automatically. ~8% of male industrial engineers and operators have red-green CVD—never rely on red-vs-green hue alone! |
| **CMYK** | **NEVER compute by naive RGB→CMYK formula.** Leave `cmyk: null` until converted via a named ICC profile (e.g., PSO Coated v3 / FOGRA51, FOGRA52, GRACoL). |
| **RAL Classic / RAL Design / Pantone Solid Coated / NCS** | **NEVER guess or hallucinate codes.** Leave `ral_ref: null`, `pantone_ref: null`, `ncs_ref: null` with explicit handoff note: *"Select and approve against physical fan-deck swatch under D50/D65 lighting on the actual coated metal/substrate."* |
| **Anodizing / Powder Coating / Laser Marking** | Specify that 1-bit black/white vector masters drive laser etching, stamping, and CNC engraving; dark anodized aluminum laser marks optically expand (use `master-reversed-thinned.svg` with 2–4% thinning). |
