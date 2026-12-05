# Corrosion 0.2.4 JAR audit

Audit date: 2026-12-05  
Target: Minecraft 1.21.1 / NeoForge 21.1.235

## Supplied binary

- File: `corrosion-0.2.4.jar`
- Size: 2,420,857 bytes
- SHA-256: `b6f93180e8055354b7875fbc9a8fdcc5c14db984f3fb3b83944708e7fe276ca1`
- ZIP entries: 4,085
- Class files: 124
- JSON files: 3,736
- ZIP integrity: passed

The JAR's `META-INF/neoforge.mods.toml` declares two mods:

- `corrosion` — `0.2.4`
- `rusted` — `1.2.2+mc1.21.1-neoforge`

## Config key verified from bytecode

The dry flaky-rust setting in `com/corrosion/Config.class` is
`weather.flakyToRustDryChance`, default `0.005`. The wet setting is
`weather.flakyToRustChance`, default `0.02`.

The previously documented spelling `weather.dryFlakyToRustChance` does
not match the supplied binary.

## Worldgen verified from JAR resources

- Structure: `corrosion:skyscraper`
  (`data/corrosion/worldgen/structure/skyscraper.json`).
- Structure set: `corrosion:skyscrapers`
  (`data/corrosion/worldgen/structure_set/skyscrapers.json`).
- Start pool: `corrosion:skyscraper/start`
  (`data/corrosion/worldgen/template_pool/skyscraper/start.json`).
- Biome tag: `#corrosion:has_structure/skyscrapers`, 17 values.
- Random spread: spacing 24, separation 8, salt 711024.
- NBT templates:
  - `tower_a.nbt`: 11×40×11, 2,485 non-air blocks.
  - `tower_b.nbt`: 9×28×9, 1,282 non-air blocks.
  - `tower_c.nbt`: 13×16×13, 1,367 non-air blocks.
  - Totals: 9,812 cells and 5,134 non-air blocks.

## Applying repository resources to the JAR

Repository override directory:
`.github/overrides/resources/assets/corrosion/`.

| Resource | Repository / original JAR comparison |
|---|---|
| `blockstates/flaky_rust.json` | Identical |
| `textures/block/flaky_rust.png` | Identical |
| `textures/block/rust_shell.png` | Identical |
| `textures/entity/crusted_armadillo.png` | Repository copy replaces the older JAR copy |

The Crusted Armadillo texture changes from 2,241 bytes in the supplied JAR
to the repository override's 2,507-byte file. Its repository Git blob SHA is
`33e72aeab2be9f6da718d9aa8640ae5160cac796`.

## Repository-resource-patched copy

- File: `corrosion-0.2.4-repository-patched.jar`
- Size: 2,421,123 bytes
- SHA-256: `cd0d84619c19afed996f947ae9c9a794644999f9e69d9f97d84788a13ee958e7`
- ZIP entries: 4,085
- ZIP integrity: passed
- Changed uncompressed JAR entry: only
  `assets/corrosion/textures/entity/crusted_armadillo.png`.

All other entry contents, including all 124 compiled class files,
`META-INF/neoforge.mods.toml`, worldgen resources and bundled Rusted
payload, were preserved.

The 0.2.4 class files were retained instead of replacing them with older
source overrides from the 0.2.3 baseline. Bytecode inspection confirmed the
0.2.4 classes expose the multiface placement and face-update methods in
`FlakyRustBlock`, source-variant restoration/queue methods in
`RustedBlock`, and server-change/chunk-resync methods in `EngineEvents`.
This is a resource-only patch; it is not a fresh Gradle compilation or a
Minecraft runtime test.

## Reproducibility caveat

The current repository tree does not contain the source bundle segments
`java_p2.txt`, `java_p3.txt`, `java_p4.txt` or `lang_p1.txt` required by
`apply_024.py`, and has no Actions workflow YAML in
`.github/workflows/`. The current branch therefore does not independently
rebuild the supplied 0.2.4 JAR.
