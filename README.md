# Corrosion 0.2.4

Minecraft 1.21.1 / NeoForge 21.1.235 mod source. Corrosion ships the full rust
infection engine plus the bundled **Rusted Modern 1.2.2** payload (single jar,
two mod ids: `corrosion` 0.2.4 and `rusted` 1.2.2+mc1.21.1-neoforge).

## What 0.2.4 adds on top of 0.2.3

- **Correct flaky rust / galvanized layer faces** — placement, survival and
  neighbor updates follow the vanilla glow-lichen convention exactly
  (`MultifaceBlock` semantics, verified against the decompiled 1.21.1
  sources). The coating renders on the face you clicked, not its opposite.
- **Multiside placement** — click an existing coating with its own item to add
  a face to it; the block stays replaceable while any face is vacant.
- **Passive conversion** — `weather.dryFlakyToRustChance` (default 0.005):
  flaky rust evolves into full rust blocks even without rain, snow or water.
  Wet spots keep the faster wet rate.
- **Glow lichen conversion carries faces** — every attached lichen face and
  the waterlogged flag are carried into the replacement coating
  (`Corrosion.ofLichen`).
- **Concrete–iron skyscraper structures** — three generated templates
  (9,590 blocks total) wired as a data-driven jigsaw structure
  (`corrosion:rust_skyscrapers`) across twelve temperate overworld biomes.
  The binary NBT templates are regenerated deterministically in CI by
  `gen_nbt.py`, so the repository stays text-only.

## How the build works

The authoritative full source tree is built in CI from the text-only
repository:

1. extract the source baseline `.github/workflows/corrosion-source-prepared.tar.xz (1).tar`
2. run `.github/overrides/apply_024.py`, which copies the authoritative Java
   (`java024/`) and resource (`resources024/`) overrides, writes the two
   base64-delivered binaries (crusted armadillo texture, four refactored
   Rusted payload classes), regenerates the three skyscraper templates with
   `gen_nbt.py`, bumps the version to 0.2.4 and validates the merged tree
   (canonical TOML descriptor, lang keys, every JSON resource, worldgen files)
3. Gradle (Java 21) builds `corrosion-0.2.4.jar`
4. the jar and a fresh source tarball are uploaded as artifacts and attached
   to the GitHub release

The workflow triggers on push of the workflow file itself and can be run
manually from the Actions tab (`workflow_dispatch`). Check the latest Actions
run for the real Gradle result — build status is never assumed.

## Local build

```bash
tar -xf corrosion-source-0.2.4.tar.xz
gradle build -x test
# -> build/libs/corrosion-0.2.4.jar
```

Requires Java 21; the Gradle build downloads NeoForge 21.1.235 and the
NeoForm runtime on first run.

## History

- 0.2.3 fixes (contaminated water `isSame` family semantics, chunk-scanner
  resync, biome particle ids) are part of the baseline lineage and remain in
  place; see `CHANGELOG.md` for the full list carried into 0.2.4.
