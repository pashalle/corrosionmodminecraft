from pathlib import Path

root = Path.cwd()

def replace_once(path: str, old: str, new: str, count: int = 1) -> None:
    file = root / path
    text = file.read_text(encoding='utf-8')
    actual = text.count(old)
    if actual != count:
        raise SystemExit(f'{path}: expected {count} occurrence(s), found {actual} for patch {old[:90]!r}')
    file.write_text(text.replace(old, new), encoding='utf-8')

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


# ---------------------------------------------------------------------------
# 0.2.3: contaminated-water flow and infection-engine fixes.
#
# (a) ChunkEvent.Load does not reliably register spawn chunks and forceload
#     promotions on dedicated servers, which starved the whole infection
#     engine (verified on a live headless server: armed sand carriers pulsed
#     fine while chunk discovery stayed empty). Every 20 ticks the loaded
#     chunk set is rebuilt from the chunk map's ticking holders, so engine
#     ticks never starve regardless of event delivery.
# (b) The set is rebuilt from scratch each pass: a purely additive set
#     accumulates stale positions of chunks that unloaded after world-gen
#     churn, and sampling those makes Level.getHeight() synchronously
#     generate chunks on the server thread, collapsing the tick rate.
# (c) Version bookkeeping for the fix release.
replace_once(
    'main/java/com/corrosion/corrosion/EngineEvents.java',
    '    private static final Map<ResourceKey<Level>, Set<ChunkPos>> LOADED_CHUNKS = new ConcurrentHashMap<>();\n',
    '''    private static final Map<ResourceKey<Level>, Set<ChunkPos>> LOADED_CHUNKS = new ConcurrentHashMap<>();
    private static final org.slf4j.Logger LOGGER = com.mojang.logging.LogUtils.getLogger();
    /**
     * NeoForge's ChunkEvent.Load proved unreliable for populating the loaded
     * chunk set on dedicated servers (spawn chunks and forceload promotions
     * never register, starving the whole scan engine - verified on a live
     * headless server: armed sand carriers pulsed fine while chunk discovery
     * stayed empty). Every 20 ticks the set is rebuilt from the chunk map's
     * ticking holders, so engine ticks never starve regardless of event
     * delivery, and stale unloaded positions never trigger sync chunk loads.
     */
    private static volatile java.lang.reflect.Method CHUNK_HOLDER_ITERATOR;

    private static void resyncLoadedChunks(MinecraftServer server) {
        boolean loggedFailure = false;
        for (ServerLevel level : server.getAllLevels()) {
            Set<ChunkPos> positions = LOADED_CHUNKS.computeIfAbsent(level.dimension(), k -> ConcurrentHashMap.newKeySet());
            try {
                java.lang.reflect.Method iterator = CHUNK_HOLDER_ITERATOR;
                if (iterator == null) {
                    iterator = level.getChunkSource().chunkMap.getClass().getDeclaredMethod("getChunks");
                    iterator.setAccessible(true);
                    CHUNK_HOLDER_ITERATOR = iterator;
                    LOGGER.info("corrosion: chunk-holder resync hook installed ({})", iterator);
                }
                Iterable<?> holders = (Iterable<?>) iterator.invoke(level.getChunkSource().chunkMap);
                positions.clear();
                for (Object holderObj : holders) {
                    if (holderObj instanceof net.minecraft.server.level.GenerationChunkHolder holder) {
                        // Only ticking chunks matter: scheduled ticks (fluid
                        // spread, carriers) and block ticks never run elsewhere.
                        var fullStatus = holder.getFullStatus();
                        if (fullStatus == net.minecraft.server.level.FullChunkStatus.BLOCK_TICKING
                                || fullStatus == net.minecraft.server.level.FullChunkStatus.ENTITY_TICKING) {
                            positions.add(holder.getPos());
                        }
                    }
                }
            } catch (Throwable throwable) {
                if (!loggedFailure) {
                    loggedFailure = true;
                    LOGGER.warn("corrosion: chunk resync failed: {}", throwable.toString());
                }
            }
        }
    }
''',
)
replace_once(
    'main/java/com/corrosion/corrosion/EngineEvents.java',
    '''        ensureServer(event.getServer());
        long tick = event.getServer().getTickCount();
        for (Map.Entry<ResourceKey<Level>, Set<ChunkPos>> entry : LOADED_CHUNKS.entrySet()) {''',
    '''        ensureServer(event.getServer());
        long tick = event.getServer().getTickCount();
        if (tick % 20 == 0L) {
            resyncLoadedChunks(event.getServer());
        }
        for (Map.Entry<ResourceKey<Level>, Set<ChunkPos>> entry : LOADED_CHUNKS.entrySet()) {''',
)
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

print('Corrosion CI patches applied successfully.')
