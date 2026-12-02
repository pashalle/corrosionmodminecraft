# Corrosion 0.2.4 — Release Notice

**Corrosion 0.2.4** (with bundled Rusted Modern 1.2.2) for **Minecraft 1.21.1 / NeoForge 21.1.235**.

## What's new

### Flaky rust faces fixed — no more opposite-side textures
Placing flaky rust (or a galvanized layer) used to render the coating on the
face opposite the one you clicked. Placement now uses the exact vanilla
glow-lichen convention: the stored face points **toward the host block**, so
what you aim at is what you get. The same convention now governs survival and
neighbor updates for both coating blocks.

### Multiside placement
Flaky rust is a true multiface coating now: click an existing coating with
another flaky rust item and the new face is **added** to it, vanilla-lichen
style. Clicking an existing galvanized layer with another galvanized layer does
the same. Placing into water still produces a waterlogged coating.

### Passive conversion — rust never stalls without weather
New config: `weather.dryFlakyToRustChance` (default `0.005`). Flaky rust now
evolve into a full rust block even with **no rain, no snow and no water**
around, just more slowly. Wet spots keep the faster `weather.flakyToRustChance`
rate. Spread pulses were already passive (`spread.dryIntervalTicks`); the
evolution step is what never stalled — now it can't.

Glow lichen also converts correctly now: every face the lichen was attached to
is carried over to the flaky rust that replaces it (previously it became a
single coating facing the wrong way and lost the rest).

### Concrete–iron skyscrapers in worldgen
Three new generated structures — ruined modern high-rises of gray concrete
curtain walls, iron-block frame columns, barred windows and floor plates —
spawn across temperate overworld biomes (plains, forest, taiga, savanna,
meadow and friends; spacing 52 / separation 26). Let the rust get to them:
iron frames rust, concrete decays through the chain. Templates:
`rust_skyscraper_a/b/c` (16×47×16, 14×31×12, 14×34×14; 9,590 blocks total),
regenerated deterministically by `gen_nbt.py`.

## Downloads
- `corrosion-0.2.4.jar` — drop into `mods/` (replaces the separate Rusted jar;
  the `rusted` mod is bundled).
- `corrosion-source-0.2.4.tar.xz` — complete buildable source tree.

## Upgrade notes
- Version jumps 0.2.3 → 0.2.4; config keys are additive only
  (`weather.dryFlakyToRustChance`), existing configs keep working.
- Servers and clients should both update; the coating placement fix and the
  multiside behaviour change how block states are written, but old worlds load
  as-is.
