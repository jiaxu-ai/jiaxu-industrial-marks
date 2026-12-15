#!/usr/bin/env python3
"""L1 Anti-Frankenstein Genome & Originality Validator.

Validates single genome manifests or multi-direction 01-directions.json files
against references/compatibility-matrix.yaml and references/style-profile.yaml.

Usage:
  python3 scripts/check_genome.py --manifest genome.json [--floor laser_etch_12mm]
  python3 scripts/check_genome.py --directions work/01-directions.json [--brief work/00-brief.yaml]
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path
from typing import Any

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

FORBIDDEN_IMITATION_PATTERNS = [
    re.compile(r"\bin\s+the\s+style\s+of\b", re.IGNORECASE),
    re.compile(r"\blike\s+(apple|nike|tesla|siemens|hilti|kuka|caterpillar|autodesk|pentagram|starforge|snøhetta|snohetta)\b", re.IGNORECASE),
    re.compile(r"\bcopy\s+from\b", re.IGNORECASE),
    re.compile(r"模仿.{0,8}(苹果|西门子|卡特彼勒|欧特克|喜利得|库卡)"),
]

KNOWN_SLOP_TAGS = {
    "literal_multi_tooth_cog",
    "wrench_hammer_clipart",
    "hardhat_shield_clipart",
    "three_triangle_roof",
    "glowing_cyan_circuit_nodes",
    "swooshing_globe",
    "unmodified_barlow_condensed",
    "fake_brushed_chrome",
    "soft_playful_mascot",
}


def load_matrix() -> dict[str, Any]:
    return common.load_structured(common.REFS_DIR / "compatibility-matrix.yaml")


def load_profile() -> dict[str, Any]:
    return common.load_structured(common.REFS_DIR / "style-profile.yaml")


def validate_manifest(
    manifest: dict[str, Any],
    fabrication_floor: str | None = None,
    matrix: dict[str, Any] | None = None,
    free_text_fields: list[str] | None = None,
) -> dict[str, Any]:
    """Validate one genome_manifest against budget, native/forbidden bindings, and collisions."""
    mat = matrix or load_matrix()
    valid = mat["valid_atoms"]
    bindings = mat["archetype_bindings"]
    collisions = mat.get("hard_pair_collisions", [])
    floor_rules = mat.get("fabrication_floor_constraints", {})

    findings: list[dict[str, str]] = []

    def add(level: str, code: str, message: str) -> None:
        findings.append({"level": level, "code": code, "message": message})

    # 1. Archetype budget (must be exactly 1 valid archetype)
    arch = manifest.get("archetype")
    if isinstance(arch, list):
        add("FAIL", "budget-archetype-multi", f"Multiple archetypes supplied ({arch}); strictly 1 archetype allowed.")
        arch = arch[0] if arch else None
    if not arch or arch not in bindings:
        add("FAIL", "invalid-archetype", f"Archetype '{arch}' is missing or unknown. Valid: {sorted(bindings.keys())}")
        return {
            "status": "FAIL",
            "conflicts": sum(1 for f in findings if f["level"] == "FAIL"),
            "warnings": sum(1 for f in findings if f["level"] == "WARN"),
            "findings": findings,
        }

    rule = bindings[arch]

    # 2. Forms budget (1 primary + at most 1 secondary)
    primary_form = manifest.get("primary_form")
    secondary_raw = manifest.get("secondary_form")
    if isinstance(primary_form, list):
        add("FAIL", "budget-primary-form", "Only 1 primary_form is permitted.")
        primary_form = primary_form[0] if primary_form else None

    if not primary_form:
        add("FAIL", "missing-primary-form", "primary_form is required.")
    elif primary_form not in valid["forms"]:
        add("FAIL", "invalid-form", f"Unknown primary_form '{primary_form}'.")

    secondary_forms: list[str] = []
    if isinstance(secondary_raw, list):
        if len(secondary_raw) > mat["budget"]["secondary_form_max"]:
            add(
                "FAIL",
                "budget-secondary-form",
                f"Too many secondary forms ({len(secondary_raw)} > {mat['budget']['secondary_form_max']}).",
            )
        secondary_forms = [s for s in secondary_raw if s]
    elif isinstance(secondary_raw, str) and secondary_raw:
        secondary_forms = [secondary_raw]

    for sf in secondary_forms:
        if sf not in valid["forms"]:
            add("FAIL", "invalid-form", f"Unknown secondary_form '{sf}'.")
        if sf == primary_form:
            add("WARN", "duplicate-form", f"secondary_form '{sf}' duplicates primary_form.")

    all_forms = [f for f in [primary_form, *secondary_forms] if f]

    # 3. Single-slot orthogonal atoms
    grid = manifest.get("grid")
    type_pair = manifest.get("type_pair")
    color_sys = manifest.get("color_system")
    surface = manifest.get("surface")

    for field_name, val, valid_key, required in [
        ("grid", grid, "grids", True),
        ("type_pair", type_pair, "types", True),
        ("color_system", color_sys, "colors", True),
        ("surface", surface, "surfaces", False),
    ]:
        if isinstance(val, list):
            add("FAIL", f"budget-{field_name}", f"Only 1 '{field_name}' allowed; got list {val}.")
        elif required and not val:
            add("FAIL", f"missing-{field_name}", f"Required field '{field_name}' is missing.")
        elif val and val not in valid[valid_key]:
            add("FAIL", f"invalid-{field_name}", f"Unknown {field_name} '{val}'.")

    # 4. Archetype native / forbidden checks
    for fm in all_forms:
        if fm in rule.get("forbidden_forms", []):
            add("FAIL", "forbidden-form-for-archetype", f"{fm} is FORBIDDEN in {arch} (prevents style mashup).")
        elif fm not in rule.get("native_forms", []):
            add("WARN", "non-native-form", f"{fm} is not native to {arch}; justify explicitly or switch archetype.")

    if isinstance(grid, str) and grid and grid not in rule.get("native_grids", []):
        add("WARN", "non-native-grid", f"{grid} is outside native grids {rule.get('native_grids')} for {arch}.")

    if isinstance(type_pair, str) and type_pair:
        if type_pair in rule.get("forbidden_types", []):
            add("FAIL", "forbidden-type-for-archetype", f"{type_pair} is FORBIDDEN in {arch}.")
        elif type_pair not in rule.get("native_types", []):
            add("WARN", "non-native-type", f"{type_pair} is not native to {arch}.")

    if isinstance(color_sys, str) and color_sys and color_sys not in rule.get("native_colors", []):
        add("WARN", "non-native-color", f"{color_sys} is not native to {arch}.")

    if isinstance(surface, str) and surface:
        if surface in rule.get("forbidden_surfaces", []):
            add("FAIL", "forbidden-surface-for-archetype", f"{surface} is FORBIDDEN in {arch}.")
        elif surface not in rule.get("native_surfaces", []):
            add("WARN", "non-native-surface", f"{surface} is not native to {arch}.")

    # 5. Hard pair collisions across all active atoms
    active_atoms = set(all_forms)
    for item in (grid, type_pair, color_sys, surface):
        if isinstance(item, str) and item:
            active_atoms.add(item)

    for col in collisions:
        pair = col.get("pair", [])
        if len(pair) == 2 and pair[0] in active_atoms and pair[1] in active_atoms:
            add(
                "FAIL",
                "hard-pair-collision",
                f"Collision {pair[0]} x {pair[1]}: {col.get('reason', 'incompatible pair')}",
            )

    # 6. Fabrication floor constraints
    if fabrication_floor and fabrication_floor in floor_rules:
        frule = floor_rules[fabrication_floor]
        for fm in all_forms:
            if fm in frule.get("forbidden_forms", []):
                add(
                    "FAIL",
                    "fabrication-floor-incompatible",
                    f"{fm} violates fabrication_floor '{fabrication_floor}': {frule.get('reason', '')}",
                )

    # 7. Slop tags & originality firewall
    slop_hits = [t for t in manifest.get("slop_tags", []) if t in KNOWN_SLOP_TAGS]
    for s in slop_hits:
        add("FAIL", "industrial-slop-hit", f"Unapproved industry cliché detected: '{s}'.")

    external_refs = 0
    for txt in free_text_fields or []:
        if not txt:
            continue
        for pat in FORBIDDEN_IMITATION_PATTERNS:
            if pat.search(txt):
                external_refs += 1
                add(
                    "FAIL",
                    "originality-imitation-leak",
                    f"Forbidden brand/artist imitation phrase matched ({pat.pattern}) in prompt/rationale.",
                )

    conflicts = sum(1 for f in findings if f["level"] == "FAIL")
    warnings = sum(1 for f in findings if f["level"] == "WARN")
    return {
        "status": "PASS" if conflicts == 0 else "FAIL",
        "archetype": arch,
        "conflicts": conflicts,
        "warnings": warnings,
        "external_brand_refs": external_refs,
        "slop_hits": slop_hits,
        "findings": findings,
    }


def validate_directions(
    directions_doc: dict[str, Any],
    brief_doc: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Validate a 3-direction work/01-directions.json bundle."""
    mat = load_matrix()
    floor = None
    if brief_doc:
        floor = brief_doc.get("fabrication_floor")
    if not floor:
        floor = directions_doc.get("fabrication_floor")

    directions = directions_doc.get("directions", [])
    results: dict[str, Any] = {}
    archetypes_seen: list[str] = []
    bundle_findings: list[dict[str, str]] = []

    if len(directions) < 1:
        bundle_findings.append({"level": "FAIL", "code": "empty-directions", "message": "No directions provided."})

    for idx, entry in enumerate(directions):
        label = entry.get("id") or f"dir_{idx + 1}"
        manifest = entry.get("genome_manifest", entry)
        texts = [
            entry.get("name", ""),
            entry.get("rationale", ""),
            entry.get("prompt", ""),
            entry.get("structural_essence", ""),
        ]
        res = validate_manifest(manifest, fabrication_floor=floor, matrix=mat, free_text_fields=texts)
        results[label] = res
        if manifest.get("archetype"):
            archetypes_seen.append(manifest["archetype"])

    # Enforce distinct archetypes across directions (no recolor-only pseudo-concepts)
    if len(archetypes_seen) > 1 and len(set(archetypes_seen)) < len(archetypes_seen):
        bundle_findings.append(
            {
                "level": "FAIL",
                "code": "duplicate-direction-archetypes",
                "message": f"Directions share duplicate archetypes {archetypes_seen}; each concept must represent a distinct Archetype.",
            }
        )

    total_conflicts = sum(r["conflicts"] for r in results.values()) + sum(
        1 for f in bundle_findings if f["level"] == "FAIL"
    )
    return {
        "status": "PASS" if total_conflicts == 0 else "FAIL",
        "fabrication_floor": floor,
        "total_conflicts": total_conflicts,
        "bundle_findings": bundle_findings,
        "directions": results,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate Anti-Frankenstein genome manifests.")
    parser.add_argument("--manifest", help="Path to a single genome_manifest JSON/YAML file.")
    parser.add_argument("--directions", help="Path to work/01-directions.json with multiple directions.")
    parser.add_argument("--direction", help="Optional specific direction ID inside --directions to validate alone.")
    parser.add_argument("--brief", help="Optional path to work/00-brief.yaml for fabrication_floor.")
    parser.add_argument("--floor", help="Explicit fabrication_floor override.")
    parser.add_argument("--out", help="Optional path to write JSON report.")
    args = parser.parse_args()

    brief = common.load_structured(args.brief) if args.brief else None
    floor = args.floor or (brief.get("fabrication_floor") if brief else None)

    if args.manifest:
        doc = common.load_structured(args.manifest)
        manifest = doc.get("genome_manifest", doc)
        report = validate_manifest(manifest, fabrication_floor=floor)
    elif args.directions:
        doc = common.load_structured(args.directions)
        if args.direction:
            matched = [d for d in doc.get("directions", []) if d.get("id") == args.direction]
            if not matched:
                print(f"ERROR: direction '{args.direction}' not found in {args.directions}", file=sys.stderr)
                return 2
            entry = matched[0]
            manifest = entry.get("genome_manifest", entry)
            texts = [entry.get("name", ""), entry.get("rationale", ""), entry.get("prompt", "")]
            report = validate_manifest(manifest, fabrication_floor=floor or doc.get("fabrication_floor"), free_text_fields=texts)
        else:
            report = validate_directions(doc, brief_doc=brief)
    else:
        parser.error("Provide either --manifest or --directions.")
        return 2

    out_str = common.dump_json(report, args.out)
    print(out_str, end="")
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
