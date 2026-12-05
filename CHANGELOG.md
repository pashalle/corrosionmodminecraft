# Changelog

## 0.2.4

### Fixed

- Flaky rust and galvanized layer now use the vanilla glow-lichen face
  convention. The stored face points toward its host block, so placement,
  survival and neighbor updates agree about which side is attached.
- Glow lichen converts to flaky rust with all attached faces and the
  waterlogged flag preserved (`Corrosion.ofLichen`).
- Rusty arrows seed flaky rust with the correct downward attachment face.
- Passive flaky-rust evolution now runs during dry pulses as well as wet
  conditions.

### Added

- Multiface placement: using the corresponding coating item on an existing
  flaky-rust or galvanized-layer block adds a vacant face.
- Dry conversion setting:
  `weather.flakyToRustDryChance` (default `0.005`). Wet evolution remains
  `weather.flakyToRustChance` (default `0.02`). The dry key is
  `flakyToRustDryChance`, not `dryFlakyToRustChance`.
- Concrete-and-iron skyscraper world generation:
  - Structure ID: `corrosion:skyscraper`.
  - Structure-set ID: `corrosion:skyscrapers`.
  - Jigsaw start pool: `corrosion:skyscraper/start`.
  - Biome tag: `#corrosion:has_structure/skyscrapers` (17 vanilla biome IDs).
  - Random-spread placement: spacing 24, separation 8, salt 711024.
  - Templates: `tower_a.nbt` (11×40×11), `tower_b.nbt` (9×28×9),
    and `tower_c.nbt` (13×16×13), stored under
    `data/corrosion/structure/skyscraper/`. Their combined structure data
    contains 9,812 cells, of which 5,134 are non-air blocks.
- Both `assets/corrosion/particles/rust.json` and
  `assets/corrosion/particles/rust_particle.json` point to the
  `corrosion:rust_particle` texture; biome effects use particle type
  `corrosion:rust_particle`.

### Carried from the 0.2.3-fixed code line

- Directional rust-overlay shading in the dynamic variant model.
- Crusted Armadillo texture/model-height correction.
- Flowing contaminated-water and block language keys.
- Sand-carrier throttling, chunk-resync self-healing and `isLoaded` guards.
- Config screen registration through the `IConfigScreenFactory` extension
  point.
- The combined JAR retains the bundled Rusted Modern 1.2.2 payload.

### Build and packaging notes

- The combined JAR declares Corrosion 0.2.4 and Rusted
  1.2.2+mc1.21.1-neoforge in `META-INF/neoforge.mods.toml`.
- The supplied JAR and its repository-resource-patched copy are documented
  by SHA-256 in `RELEASE_AUDIT_0.2.4.md`.
- The current repository tree still lacks four source-bundle segments
  referenced by `apply_024.py` and has no GitHub Actions workflow YAML.
  A complete reproducible 0.2.4 source build is therefore not yet available
  from the current `main` tree alone.
