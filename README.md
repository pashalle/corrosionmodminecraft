# Corrosion 0.2.3

Minecraft 1.21.1 / NeoForge 21.1.235 mod source. The source bundle is stored as `corrosion-source.tar.xz`; the GitHub Actions workflow unpacks it and runs the Gradle build using Java 21.

The workflow runs on pushes and can also be started manually from the Actions tab. A successful build uploads the mod JAR and build logs as an Actions artifact.

Build status is not assumed: check the latest Actions run for the actual Gradle result.

## 0.2.3: contaminated-water flow and infection-engine fixes

- Contaminated water now behaves like water: its registered source and
  flowing variants are paired via `isSame`, so flow sticks instead of
  oscillating between spread and retract (the fluid override in
  `.github/overrides/java/com/corrosion/fluid/ContaminatedWaterFluid.java`).
- The infection engine no longer starves on dedicated servers:
  `ChunkEvent.Load` does not reliably register spawn chunks and forceload
  promotions, so the loaded-chunk set is rebuilt from the chunk map's
  ticking holders every 20 ticks (see `patch_sources.py`). A purely
  additive set also accumulated stale unloaded positions whose sampling
  forced synchronous chunk generation on the server thread.
- Version metadata bumped to 0.2.3 in `gradle.properties` and
  `neoforge.mods.toml`.
