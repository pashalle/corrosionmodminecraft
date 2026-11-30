from pathlib import Path

root = Path.cwd()

# --- 0.2.3 delivery: copy the verified scanner fix over the bundled baseline ---
# EngineEvents in the source bundle still tracks chunks via ChunkEvent.Load alone,
# which misses every chunk already fully loaded before the listener registered
# (dedicated servers never scan their pre-generated spawn chunks). The override in
# .github/overrides/java rebuilds the chunk set every second straight from
# ChunkMap.getChunks() (reflected once, BLOCK_TICKING/ENTITY_TICKING only).
# It is copied here so the specification patch below applies on top of it.
import shutil

overrides_dir = Path(__file__).resolve().parent
engine_override = overrides_dir / 'java/com/corrosion/corrosion/EngineEvents.java'
if not engine_override.is_file():
    raise SystemExit('missing override: .github/overrides/java/com/corrosion/corrosion/EngineEvents.java')
shutil.copyfile(engine_override, root / 'main/java/com/corrosion/corrosion/EngineEvents.java')

def replace_once(path: str, old: str, new: str, count: int = 1) -> None:
    file = root / path
    text = file.read_text(encoding='utf-8')
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f'{path}: expected {count} occurrence(s), found {actual} for patch {old[:90]!r}')
    file.write_text(text.replace(old, new), encoding='utf-8')

# Pin the build to 0.2.3 so the produced JAR carries the release version.
replace_once(
    'gradle.properties',
    'mod_version=0.2.2',
    'mod_version=0.2.3',
)
replace_once(
    'main/resources/META-INF/neoforge.mods.toml',
    'version="0.2.2"',
    'version="0.2.3"',
)

# Liquid blocks must be replaceable so players can place blocks inside
# contaminated water just as they can inside vanilla water. Apply to both
# source and flowing block registrations.
replace_once(
    'main/java/com/corrosion/registry/ModRegistry.java',
    'BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).noCollission().strength(100.0f).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY).noLootTable().liquid());',
    'BlockBehaviour.Properties.of().mapColor(MapColor.COLOR_ORANGE).noCollission().strength(100.0f).pushReaction(net.minecraft.world.level.material.PushReaction.DESTROY).noLootTable().liquid().replaceable());',
    count=2,
)

# Preserve the source block's physical properties, so plant-like blocks remain
# pass-through and non-colliding after rust infection.
replace_once(
    'main/java/com/corrosion/registry/ModRegistry.java',
    'BlockBehaviour.Properties props = BlockBehaviour.Properties.of().mapColor(source.defaultMapColor()).strength(0.6f).sound(SoundType.GRAVEL).noOcclusion().randomTicks().noLootTable();',
    'BlockBehaviour.Properties props = BlockBehaviour.Properties.ofFullCopy(source).randomTicks().noLootTable()\n'
    '                            .lightLevel(state -> sourceId.getPath().equals("crying_obsidian") ? 10 : 0);'
)

# Desertification's desert_sand is loaded by registry id. Resolving an absent
# id is harmless, so Corrosion remains a soft dependency and needs no mod jar.
replace_once(
    'main/java/com/corrosion/Config.java',
    '    private static final ModConfigSpec.ConfigValue<List<? extends String>> METAL_WHITELIST = BUILDER.comment("Material names that count as metal (applies to ore and block). A full block id (with namespace) is also accepted.").defineListAllowEmpty("conversion.metalWhitelist", List.of("iron", "gold", "copper", "netherite"), () -> "", o -> o instanceof String s && !s.isBlank());\n',
    '    private static final ModConfigSpec.ConfigValue<List<? extends String>> METAL_WHITELIST = BUILDER.comment("Material names that count as metal (applies to ore and block). A full block id (with namespace) is also accepted.").defineListAllowEmpty("conversion.metalWhitelist", List.of("iron", "gold", "copper", "netherite"), () -> "", o -> o instanceof String s && !s.isBlank());\n'
    '    private static final ModConfigSpec.ConfigValue<List<? extends String>> SAND_WHITELIST = BUILDER.comment("Blocks treated as sand infection carriers. Desertification desert sand is included by default when installed.").defineListAllowEmpty("conversion.sandWhitelist", List.of("desert:desert_sand"), () -> "", o -> o instanceof String s && !s.isBlank());\n'
)
replace_once(
    'main/java/com/corrosion/Config.java',
    '        Corrosion.reloadMetalWhitelist(List.copyOf((List)METAL_WHITELIST.get()));\n',
    '        Corrosion.reloadMetalWhitelist(List.copyOf((List)METAL_WHITELIST.get()));\n'
    '        Corrosion.reloadSandWhitelist(SAND_WHITELIST.get().stream().map(String::valueOf).toList());\n'
)

# Extra carriers are resolved only when present; vanilla sand is always kept.
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '    private static volatile Set<Block> metalBlocksCache = null;\n',
    '    private static volatile Set<Block> metalBlocksCache = null;\n'
    '    private static volatile Set<Block> sandWhitelist = Set.of(Blocks.SAND, Blocks.RED_SAND);\n'
)
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '    public static void reloadExtraUnrustable(List<String> ids) {\n',
    '    /** Reloads additional sand-carrier ids; vanilla sand and red sand are always included. */\n'
    '    public static void reloadSandWhitelist(List<String> ids) {\n'
    '        Set<Block> blocks = new HashSet<>();\n'
    '        blocks.add(Blocks.SAND);\n'
    '        blocks.add(Blocks.RED_SAND);\n'
    '        for (String id : ids) {\n'
    '            ResourceLocation rl = ResourceLocation.tryParse(id.trim());\n'
    '            if (rl != null) {\n'
    '                BuiltInRegistries.BLOCK.getOptional(rl).ifPresent(blocks::add);\n'
    '            }\n'
    '        }\n'
    '        sandWhitelist = Set.copyOf(blocks);\n'
    '    }\n\n'
    '    public static boolean isSandBlock(BlockState state) {\n'
    '        return sandWhitelist.contains(state.getBlock());\n'
    '    }\n\n'
    '    public static void reloadExtraUnrustable(List<String> ids) {\n'
)
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '        if (state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)) {\n            return true;\n        }',
    '        if (isSandBlock(state)) {\n            return true;\n        }'
)
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '        if (state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)) {\n            SandTracker.track(level, pos);\n            return true;\n        }',
    '        if (isSandBlock(state)) {\n            SandTracker.track(level, pos);\n            return true;\n        }'
)
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '            if (!scaffold && level.getBlockState(pos).is(Blocks.SAND)) {\n                SandTracker.track(level, pos);\n            }',
    '            if (!scaffold && isSandBlock(level.getBlockState(pos))) {\n                SandTracker.track(level, pos);\n            }'
)

# Include fluid implementations whose block wrapper is not LiquidBlock.
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '        if (state.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock\n'
    '                && !fluidState.isEmpty() && isContaminatableFluid(fluidState)) {',
    '        if (!fluidState.isEmpty()\n'
    '                && (isContaminatableFluid(fluidState) || isCorrosiveFluid(fluidState))) {'
)

# All other sand consumers use the same whitelist.
replace_once(
    'main/java/com/corrosion/corrosion/SandTracker.java',
    '                if (!state.is(Blocks.SAND) && !state.is(Blocks.RED_SAND)) {',
    '                if (!Corrosion.isSandBlock(state)) {'
)
replace_once(
    'main/java/com/corrosion/corrosion/EngineEvents.java',
    '                        if (state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)) {',
    '                        if (Corrosion.isSandBlock(state)) {'
)
replace_once(
    'main/java/com/corrosion/corrosion/ScaffoldTracker.java',
    '                || state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)\n',
    '                || Corrosion.isSandBlock(state)\n'
)
replace_once(
    'main/java/com/corrosion/corrosion/StructuralEngine.java',
    '        if (state.getBlock() instanceof FallingBlock || state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)\n',
    '        if (state.getBlock() instanceof FallingBlock || Corrosion.isSandBlock(state)\n'
)

print('Corrosion CI patches applied successfully.')
