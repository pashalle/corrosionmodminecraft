# Corrosion 0.2.3

Minecraft 1.21.1 / NeoForge 21.1.235 mod source. The source bundle is stored as `corrosion-source.tar.xz`; the GitHub Actions workflow unpacks it, applies the verified fixes from `.github/overrides/`, and runs the Gradle build using Java 21.

## 0.2.3 fixes (applied by the workflow on top of the source bundle)

- **Contaminated water spread** — `ContaminatedWaterFluid` overrides `isSame()` so the registered source and flowing variants count as one fluid family, matching vanilla `WaterFluid` semantics. Without it, flowing cells dried up on every tick and the liquid oscillated in place instead of spreading.
- **Scanner chunk tracking** — `EngineEvents` rebuilds its chunk set every second straight from `ChunkMap.getChunks()` (reflected once, ticking chunks only), so the scanner no longer goes blind on chunks that were already fully loaded when the listener registered. Dedicated servers previously never scanned their pre-generated spawn chunks at all.
- **Biome particle ids** — all 58 `rusted_*.json` biome files reference the registered `corrosion:rust_particle` id instead of the stale `corrosion:rust` id, which previously prevented worlds from loading.
- **Version pinning** — the build is bumped to 0.2.3 (`gradle.properties` + `neoforge.mods.toml`) so the produced JAR is identifiable.

Both core fixes were verified on a headless NeoForge 21.1.268 server: contaminated water now spreads and stabilises instead of oscillating, the deterministic conversions work (water to contaminated water, two-stage iron rust, oak to hollowed, stone and lava immune), lava coexistence holds, and the scanner drives conversions in every ticking chunk (9/9 probe pads hit immediately).

The workflow runs on pushes and can also be started manually from the Actions tab. A successful build uploads the mod JAR and build logs as an Actions artifact.

Build status is not assumed: check the latest Actions run for the actual Gradle result.
