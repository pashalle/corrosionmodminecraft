# Corrosion 0.2.4

Minecraft 1.21.1 / NeoForge 21.1.235. Corrosion is distributed as one JAR
containing two mod IDs: `corrosion` 0.2.4 and bundled **Rusted Modern**
1.2.2+mc1.21.1-neoforge.

The release details below were checked against the supplied
`corrosion-0.2.4.jar`, not inferred from the older source baseline.

## 0.2.4 changes

- **Flaky-rust and galvanized-layer face direction:** placement, survival and
  neighbor updates follow the vanilla glow-lichen face convention. The face
  property points toward the supporting block, so the coating is rendered on
  the clicked face.
- **Multiface placement:** using the same coating item on an existing coating
  adds a vacant face. The block remains replaceable while a face is vacant.
- **Passive flaky-rust conversion:** `weather.flakyToRustDryChance` (default
  `0.005`) allows flaky rust to evolve during dry pulses. Wet evolution uses
  `weather.flakyToRustChance` (default `0.02`). The key order in the dry
  setting is significant; it is not `weather.dryFlakyToRustChance`.
- **Glow-lichen conversion:** all attached faces and the waterlogged flag are
  transferred to the replacement flaky rust.
- **Rusty-arrow attachment:** ground placement uses the downward attachment
  face.
- **Skyscraper world generation:** three concrete-and-iron jigsaw templates
  are registered as `corrosion:skyscraper`.

## Skyscraper world generation

The 0.2.4 JAR uses these exact registry names and paths:

| Resource | Registry ID / value |
|---|---|
| Structure | `corrosion:skyscraper` — `data/corrosion/worldgen/structure/skyscraper.json` |
| Structure set | `corrosion:skyscrapers` — `data/corrosion/worldgen/structure_set/skyscrapers.json` |
| Start pool | `corrosion:skyscraper/start` — `data/corrosion/worldgen/template_pool/skyscraper/start.json` |
| Biome tag | `#corrosion:has_structure/skyscrapers` — `data/corrosion/tags/worldgen/biomes/has_structure/skyscrapers.json` |

The biome tag contains **17** vanilla biome IDs. Placement is random spread
with spacing **24**, separation **8**, and salt **711024**.

The three structure templates are stored under
`data/corrosion/structure/skyscraper/`:

| Template | Dimensions | Non-air blocks |
|---|---:|---:|
| `tower_a.nbt` | 11 × 40 × 11 | 2,485 |
| `tower_b.nbt` | 9 × 28 × 9 | 1,282 |
| `tower_c.nbt` | 13 × 16 × 13 | 1,367 |
| **Total** | **9,812 cells** | **5,134** |

These are the dimensions and palette counts in the supplied JAR. They replace
the older `rust_skyscrapers` names, 12-biome description, spacing 52 /
separation 26, and larger template dimensions previously written here.

## Particle resources

The JAR contains both
`assets/corrosion/particles/rust.json` and
`assets/corrosion/particles/rust_particle.json`. Both select the
`corrosion:rust_particle` texture. Rusted-biome effect definitions use the
registered particle type `corrosion:rust_particle`.

## Bundled mod metadata

`META-INF/neoforge.mods.toml` declares:

- `corrosion` version `0.2.4`
- `rusted` version `1.2.2+mc1.21.1-neoforge`

The bundled Rusted metadata includes its mixin configuration, dependencies,
and license files. Use this combined JAR instead of installing a separate
Rusted Modern JAR alongside it.

## Repository build status

The repository contains the 0.2.4 release documentation and an update applier,
but the current `main` tree is **not yet a complete, self-contained 0.2.4
source build**:

- `.github/overrides/apply_024.py` references bundle segments
  `java_p2.txt`, `java_p3.txt`, `java_p4.txt`, and `lang_p1.txt` that are
  not present in the current tree.
- The current `.github/workflows/` directory has no GitHub Actions YAML
  workflow file.

Consequently, the checked-in material does not currently reproduce the
supplied 0.2.4 JAR by itself. Do not treat a successful build of the older
0.2.3 baseline as verification of the 0.2.4 artifact. The exact supplied JAR
and the resource-only repository patch are recorded in
`RELEASE_AUDIT_0.2.4.md`.

A reproducible source release requires the remaining bundle parts and a
checked-in build workflow. Once those are present, build with Java 21 and
NeoForge 21.1.235, then validate the JAR and its resources before publishing.
