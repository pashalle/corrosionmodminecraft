# Corrosion 0.2.4 — Release Notice

**Corrosion 0.2.4** (with bundled Rusted Modern 1.2.2) targets
**Minecraft 1.21.1 / NeoForge 21.1.235**. One JAR declares both the
`corrosion` and `rusted` mod IDs.

## What's new

### Flaky-rust faces fixed

Flaky rust and galvanized layers now use the vanilla glow-lichen convention:
the stored face points **toward the host block**. Placement, survival and
neighbor updates use the same orientation.

### Multiside placement

Using another flaky-rust item on an existing flaky-rust coating adds a
vacant face. Galvanized layers behave the same way with their own item.
Waterlogged placement remains supported.

### Passive conversion

The dry evolution setting is
`weather.flakyToRustDryChance` (default `0.005`). Wet evolution remains
`weather.flakyToRustChance` (default `0.02`). The order of the words in
the dry setting is part of the config key.

### Glow-lichen conversion

Every lichen attachment face and its waterlogged state are carried into the
flaky-rust replacement.

### Concrete-and-iron skyscrapers

The JAR contains three data-driven jigsaw templates. The structure ID is
`corrosion:skyscraper`, the structure set is `corrosion:skyscrapers`,
and the start pool is `corrosion:skyscraper/start`. The biome tag
`#corrosion:has_structure/skyscrapers` contains 17 vanilla biomes.
Random-spread placement uses spacing 24, separation 8 and salt 711024.

| Template | Dimensions | Non-air blocks |
|---|---:|---:|
| `tower_a` | 11 × 40 × 11 | 2,485 |
| `tower_b` | 9 × 28 × 9 | 1,282 |
| `tower_c` | 13 × 16 × 13 | 1,367 |
| **Total** | **9,812 cells** | **5,134** |

The NBT files are located at
`data/corrosion/structure/skyscraper/tower_a.nbt`,
`tower_b.nbt` and `tower_c.nbt`.

## Combined mod metadata

`META-INF/neoforge.mods.toml` declares Corrosion 0.2.4 and bundled Rusted
Modern 1.2.2+mc1.21.1-neoforge. Do not install the separate Rusted Modern JAR
alongside this combined JAR.

## Artifact and source status

The supplied binary is audited in `RELEASE_AUDIT_0.2.4.md`. A copy patched
with the repository's four resource overrides is distributed separately;
the only changed JAR entry is the Crusted Armadillo texture.

The current GitHub repository still lacks the remaining source-bundle
segments required by `apply_024.py`, and no Actions workflow YAML is
currently present. The repository is therefore not yet a complete,
reproducible 0.2.4 source release. The binary artifact should not be described
as a fresh build from the current checked-in source tree.

## Upgrade notes

- The dry-conversion config key is `weather.flakyToRustDryChance`; the wet
  key remains `weather.flakyToRustChance`.
- Servers and clients should both update. Existing worlds load as-is; the
  changed coating placement and multiface behavior affect newly written
  block states.
