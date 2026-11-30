package com.corrosion.corrosion;

import com.corrosion.block.RustyAnvilBlock;
import com.corrosion.corrosion.Corrosion;
import com.corrosion.corrosion.StructuralEngine;
import com.corrosion.entity.CrustedArmadilloEntity;
import com.corrosion.entity.DustDevilEntity;
import com.corrosion.entity.DwarfEntity;
import com.corrosion.entity.RustedCreeperEntity;
import com.corrosion.entity.ThrownAnvilEntity;
import com.corrosion.registry.ModRegistry;
import com.mojang.logging.LogUtils;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.FullChunkStatus;
import net.minecraft.server.level.GenerationChunkHolder;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.ChunkPos;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.levelgen.Heightmap;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.neoforge.event.entity.living.LivingEntityUseItemEvent;
import net.neoforged.neoforge.event.level.BlockEvent;
import net.neoforged.neoforge.event.level.ChunkEvent;
import net.neoforged.neoforge.event.level.ExplosionEvent;
import net.neoforged.neoforge.event.tick.ServerTickEvent;
import org.slf4j.Logger;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.ConcurrentHashMap;

/**
 * Server-side driver of the infection:
 * - wet sand, wet iron ore and wet oxidized copper tick as infectors (chunk sampler)
 * - heavily rusted chunks develop airborne rust that infects every 10 ticks
 * - meteors crash onto high stone / iron ore ground
 * - rusty dustdevils spawn with the weather
 * - rust mobs add effects + flaky rust to their explosions
 * - glass deals damage when broken; lockjaw stops eating
 */
public final class EngineEvents {
    private static final Logger LOGGER = LogUtils.getLogger();

    // --- tunables pushed by Config ---
    public static boolean AIRBORNE_ENABLED = true;
    public static int AIRBORNE_ROWS_REQUIRED = 3;
    public static int AIRBORNE_MAX_INFECTIONS = 4;
    public static boolean METEOR_ENABLED = true;
    public static double METEOR_CHANCE_PER_TICK = 1.0 / 9600.0;
    public static int METEOR_MIN_Y = 100;
    public static boolean DUSTDEVIL_ENABLED = true;
    public static boolean DWARF_CAVES_ENABLED = true;

    private static final Map<ResourceKey<Level>, Set<ChunkPos>> LOADED_CHUNKS = new ConcurrentHashMap<>();
    private static final Map<ResourceKey<Level>, Integer> SCAN_CURSOR = new ConcurrentHashMap<>();
    private static final int CHUNK_SAMPLES_PER_PULSE = 2;
    private static final int COLUMNS_PER_CHUNK_SAMPLE = 8;

    /** Reflects ChunkMap.getChunks() so the scanner can rebuild its chunk set. */
    private static volatile Method CHUNK_HOLDER_ITERATOR;

    private static final java.util.Random METEOR_RANDOM = new java.util.Random();
    private static MinecraftServer activeServer;

    private EngineEvents() {
    }

    /**
     * ChunkEvent.Load alone misses every chunk that was already fully loaded
     * before the listener registered (dedicated servers start inside their
     * pre-generated spawn chunks), which left the scanner blind on headless
     * servers. Every second, rebuild the tracked set straight from the chunk
     * map so it can never drift: only chunks that are actually ticking
     * (BLOCK_TICKING / ENTITY_TICKING) are scanned.
     */
    private static void resyncLoadedChunks(MinecraftServer server, long tick) {
        boolean loggedFailure = false;
        for (ServerLevel level : server.getAllLevels()) {
            Set<ChunkPos> positions = LOADED_CHUNKS.computeIfAbsent(level.dimension(), k -> ConcurrentHashMap.newKeySet());
            try {
                Method iterator = CHUNK_HOLDER_ITERATOR;
                if (iterator == null) {
                    // ChunkMap.getChunks() is protected; reflect it once per classloader.
                    iterator = level.getChunkSource().chunkMap.getClass().getDeclaredMethod("getChunks");
                    iterator.setAccessible(true);
                    CHUNK_HOLDER_ITERATOR = iterator;
                    LOGGER.info("corrosion: chunk-holder resync hook installed ({})", (Object) iterator);
                }
                Iterable<?> holders = (Iterable<?>) iterator.invoke(level.getChunkSource().chunkMap, new Object[0]);
                positions.clear();
                for (Object holderObj : holders) {
                    if (!(holderObj instanceof GenerationChunkHolder)) {
                        continue;
                    }
                    GenerationChunkHolder holder = (GenerationChunkHolder) holderObj;
                    FullChunkStatus fullStatus = holder.getFullStatus();
                    if (fullStatus != FullChunkStatus.BLOCK_TICKING && fullStatus != FullChunkStatus.ENTITY_TICKING) {
                        continue;
                    }
                    positions.add(holder.getPos());
                }
            } catch (Throwable throwable) {
                if (loggedFailure) {
                    continue;
                }
                loggedFailure = true;
                LOGGER.warn("corrosion: chunk resync failed: {}", throwable.toString());
            }
        }
    }

    // ------------------------------------------------------------------ events

    private static void ensureServer(MinecraftServer server) {
        if (activeServer != server) {
            LOADED_CHUNKS.clear();
            SCAN_CURSOR.clear();
            activeServer = server;
        }
    }

    @SubscribeEvent
    public static void onChunkLoad(ChunkEvent.Load event) {
        if (event.getChunk() instanceof net.minecraft.world.level.chunk.LevelChunk chunk
                && event.getLevel() instanceof ServerLevel level) {
            ensureServer(level.getServer());
            LOADED_CHUNKS.computeIfAbsent(level.dimension(), k -> ConcurrentHashMap.newKeySet()).add(chunk.getPos());
        }
    }

    @SubscribeEvent
    public static void onChunkUnload(ChunkEvent.Unload event) {
        if (event.getChunk() instanceof net.minecraft.world.level.chunk.LevelChunk chunk
                && event.getLevel() instanceof ServerLevel level) {
            Set<ChunkPos> positions = LOADED_CHUNKS.get(level.dimension());
            if (positions != null) {
                positions.remove(chunk.getPos());
            }
        }
    }

    /** Player-broken or player-placed blocks are never scaffold. */
    @SubscribeEvent
    public static void onScaffoldBreak(BlockEvent.BreakEvent event) {
        if (event.getLevel() instanceof ServerLevel level) {
            ScaffoldTracker.clear(level, event.getPos());
            TreatedTracker.unmark(level, event.getPos());
        }
    }

    @SubscribeEvent
    public static void onScaffoldPlace(BlockEvent.EntityPlaceEvent event) {
        if (!(event.getLevel() instanceof ServerLevel level)) {
            return;
        }
        ScaffoldTracker.clear(level, event.getPos());
        TreatedTracker.unmark(level, event.getPos());
        if (event.getEntity() instanceof net.minecraft.world.entity.LivingEntity living) {
            // EntityPlaceEvent does not expose the InteractionHand. Only accept a
            // uniquely matching BlockItem, so a treated offhand block of a
            // different type cannot accidentally protect the block placed from main hand.
            net.minecraft.world.level.block.Block placed = event.getPlacedBlock().getBlock();
            ItemStack candidate = ItemStack.EMPTY;
            int matchingStacks = 0;
            for (ItemStack held : new ItemStack[]{living.getMainHandItem(), living.getOffhandItem()}) {
                if (held.getItem() instanceof net.minecraft.world.item.BlockItem blockItem
                        && blockItem.getBlock() == placed) {
                    candidate = held;
                    matchingStacks++;
                }
            }
            if (matchingStacks == 1) {
                var data = candidate.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);
                if (data != null && data.copyTag().getBoolean("Treated")) {
                    TreatedTracker.mark(level, event.getPos());
                }
            }
        }
    }

    @SubscribeEvent
    public static void onServerTick(ServerTickEvent.Post event) {
        ensureServer(event.getServer());
        long tick = event.getServer().getTickCount();
        if (tick % 20 == 0) {
            resyncLoadedChunks(event.getServer(), tick);
        }
        for (Map.Entry<ResourceKey<Level>, Set<ChunkPos>> entry : LOADED_CHUNKS.entrySet()) {
            ServerLevel level = event.getServer().getLevel(entry.getKey());
            if (level == null || entry.getValue().isEmpty()) {
                continue;
            }
            if (tick % Corrosion.SPREAD_INTERVAL_TICKS == 0) {
                scanChunkSample(level, entry.getValue());
                RustedBiomes.pass(level, entry.getValue(), tick);
            }
            if (AIRBORNE_ENABLED && tick % 10 == 0) {
                airbornePass(level, entry.getValue(), tick);
            }
            if (DUSTDEVIL_ENABLED && tick % 600 == 0) {
                trySpawnDustdevils(level);
            }
            if (DWARF_CAVES_ENABLED && tick % 1200 == 0) {
                trySpawnDwarves(level);
            }
        }
        // Sand carriers pulse on the same rhythm as every other spreader.
        SandTracker.pulse(event.getServer(), tick);
        if (METEOR_ENABLED) {
            meteorTick(event.getServer());
        }
        // the structural nightmare: topples, span collapses, displacement
        StructuralEngine.tick(event.getServer());
    }

    // ------------------------------------------------------------------ secondary infectors

    /**
     * Wet sand, iron ore and oxidized copper count as infectors. Sampling a few
     * random columns of a few chunks per pulse keeps this cheap while guaranteeing
     * that any given chunk is visited regularly.
     */
    private static void scanChunkSample(ServerLevel level, Set<ChunkPos> chunks) {
        List<ChunkPos> list = new ArrayList<>(chunks);
        Collections.shuffle(list, new java.util.Random(level.getRandom().nextLong()));
        for (int i = 0; i < Math.min(CHUNK_SAMPLES_PER_PULSE, list.size()); i++) {
            ChunkPos chunkPos = list.get(i);
            RandomSource random = level.getRandom();
            for (int c = 0; c < COLUMNS_PER_CHUNK_SAMPLE; c++) {
                int x = chunkPos.getMinBlockX() + random.nextInt(16);
                int z = chunkPos.getMinBlockZ() + random.nextInt(16);
                int top = level.getHeight(Heightmap.Types.WORLD_SURFACE, x, z);
                for (int y = top; y >= level.getMinBuildHeight(); y--) {
                    BlockPos pos = new BlockPos(x, y, z);
                    BlockState state = level.getBlockState(pos);
                    if (state.isAir()) {
                        continue;
                    }
                    if (Corrosion.isSecondaryInfector(state) && !Corrosion.isRustFamily(state)) {
                        if (state.is(Blocks.SAND) || state.is(Blocks.RED_SAND)) {
                            SandTracker.track(level, pos);
                        }
                        // wet: always; dry: only the slow default fraction of the time
                        float dryShare = (float) Corrosion.SPREAD_INTERVAL_TICKS / Math.max(1, Corrosion.DRY_SPREAD_INTERVAL_TICKS);
                        if (Corrosion.isWet(level, pos, false) || random.nextFloat() < dryShare) {
                            infectNeighbours(level, pos, random);
                            LOGGER.debug("corrosion: scanner hit {} at {} y={}", level.dimension().location(), pos.toShortString(), y);
                        }
                        break; // one hit per column is enough
                    }
                    // compat: corrosive fluids (acid, nuclear waste sludge) eat their surroundings
                    if (!state.getFluidState().isEmpty() && Corrosion.isCorrosiveFluid(state.getFluidState())) {
                        infectNeighbours(level, pos, random);
                        break;
                    }
                    if (Corrosion.isCorrosiveBlock(state) && !Corrosion.isRustFamily(state)) {
                        infectNeighbours(level, pos, random);
                        break;
                    }
                }
            }
        }
    }

    private static void infectNeighbours(ServerLevel level, BlockPos pos, RandomSource random) {
        List<BlockPos> offsets = new ArrayList<>(Corrosion.NEIGHBOURS26);
        Collections.shuffle(offsets, new java.util.Random(random.nextLong()));
        int count = Math.min(Corrosion.SPREADS_PER_PULSE, offsets.size());
        for (int i = 0; i < count; i++) {
            Corrosion.infect(level, pos.offset(offsets.get(i)));
        }
    }

    // ------------------------------------------------------------------ airborne rust

    private static void airbornePass(ServerLevel level, Set<ChunkPos> chunks, long tick) {
        if (tick % 10 != 0) {
            return;
        }
        List<ChunkPos> list = new ArrayList<>(chunks);
        Collections.shuffle(list, new java.util.Random(level.getRandom().nextLong()));
        int budget = Math.max(4, Math.min(16, list.size() / 4));
        for (ChunkPos chunkPos : list) {
            if (budget-- <= 0) {
                break;
            }
            analyzeChunkForAirborne(level, chunkPos);
        }
    }

    private static void analyzeChunkForAirborne(ServerLevel level, ChunkPos chunkPos) {
        RandomSource random = level.getRandom();
        int rustedCount = 0;
        int[] rowScore = new int[16];
        int[] colScore = new int[16];
        for (int x = 0; x < 16; x++) {
            for (int z = 0; z < 16; z++) {
                int wx = chunkPos.getMinBlockX() + x;
                int wz = chunkPos.getMinBlockZ() + z;
                int top = level.getHeight(Heightmap.Types.WORLD_SURFACE, wx, wz);
                BlockState surface = level.getBlockState(new BlockPos(wx, top - 1, wz));
                boolean rusted = Corrosion.isRustFamily(surface) || surface.is(ModRegistry.DECAYED_MASS.get());
                boolean allowed = surface.isAir() || rusted || Corrosion.isUnrustable(surface)
                        || surface.getDestroySpeed(level, new BlockPos(wx, top - 1, wz)) < 0.0F;
                if (rusted) {
                    rustedCount++;
                }
                if (allowed) {
                    rowScore[x]++;
                    colScore[z]++;
                }
            }
        }
        int fullRows = 0;
        int fullCols = 0;
        for (int i = 0; i < 16; i++) {
            if (rowScore[i] == 16) {
                fullRows++;
            }
            if (colScore[i] == 16) {
                fullCols++;
            }
        }
        if (fullRows <= AIRBORNE_ROWS_REQUIRED && fullCols <= AIRBORNE_ROWS_REQUIRED) {
            return;
        }
        float fraction = rustedCount / 256.0F;
        if (fraction <= 0.0F) {
            return;
        }
        int infections = Math.max(1, (int) Math.ceil(fraction * AIRBORNE_MAX_INFECTIONS));
        for (int i = 0; i < infections; i++) {
            int x = chunkPos.getMinBlockX() + random.nextInt(16);
            int z = chunkPos.getMinBlockZ() + random.nextInt(16);
            int top = level.getHeight(Heightmap.Types.WORLD_SURFACE, x, z);
            int y = top - 4 + random.nextInt(6);
            BlockPos at = new BlockPos(x, y, z);
            if (Corrosion.infect(level, at)) {
                // the brown 9-pixel star marks where the airborne rust lands
                level.sendParticles(com.corrosion.registry.ModRegistry.RUST_PARTICLE.get(),
                        at.getX() + 0.5, at.getY() + 0.6, at.getZ() + 0.5, 2, 0.4, 0.4, 0.4, 0.02);
            }
        }
    }

    // ------------------------------------------------------------------ meteors

    private static void meteorTick(net.minecraft.server.MinecraftServer server) {
        if (METEOR_RANDOM.nextDouble() >= METEOR_CHANCE_PER_TICK) {
            return;
        }
        List<net.minecraft.server.level.ServerPlayer> players = new ArrayList<>(server.getPlayerList().getPlayers());
        if (players.isEmpty()) {
            return;
        }
        net.minecraft.server.level.ServerPlayer player = players.get(METEOR_RANDOM.nextInt(players.size()));
        ServerLevel level = player.serverLevel();
        RandomSource random = level.getRandom();
        int dx = random.nextInt(128) - 64;
        int dz = random.nextInt(128) - 64;
        int x = player.getBlockX() + dx + (dx >= 0 ? 48 : -48);
        int z = player.getBlockZ() + dz + (dz >= 0 ? 48 : -48);
        crashMeteor(level, new BlockPos(x, level.getHeight(Heightmap.Types.WORLD_SURFACE, x, z), z), random);
    }

    /** Forces a meteor crash (used by /corrosion meteor). */
    public static void crashMeteor(ServerLevel level, BlockPos surfacePos, RandomSource random) {
        int x = surfacePos.getX();
        int y = surfacePos.getY();
        int z = surfacePos.getZ();
        if (y < METEOR_MIN_Y) {
            return;
        }
        BlockState surface = level.getBlockState(surfacePos.below());
        boolean stoneTarget = surface.is(Blocks.STONE)
                || surface.is(Blocks.IRON_ORE)
                || surface.is(Blocks.DEEPSLATE_IRON_ORE)
                || surface.is(Blocks.IRON_BLOCK)
                || surface.is(Blocks.GRANITE)
                || surface.is(Blocks.ANDESITE);
        if (!stoneTarget) {
            return;
        }
        level.explode(null, x + 0.5, y - 2, z + 0.5, 5.0F, Level.ExplosionInteraction.TNT);
        // The impact site is seeded with a rust block and a ring of flaky rust;
        // the infection then spreads on its own.
        level.setBlock(new BlockPos(x, y - 1, z), ModRegistry.RUST_BLOCK.get().defaultBlockState(), Block.UPDATE_ALL);
        Corrosion.infectArea(level, new BlockPos(x, y, z), 4, 30, random);
    }

    // ------------------------------------------------------------------ dustdevils

    private static void trySpawnDustdevils(ServerLevel level) {
        RandomSource random = level.getRandom();
        for (var player : level.players()) {
            float chance = random.nextFloat();
            if (chance > 0.05F) {
                continue;
            }
            int variant;
            BlockPos at = player.blockPosition();
            if (level.isThundering() && level.canSeeSky(at)) {
                variant = DustDevilEntity.VARIANT_TORNADO;
            } else if (level.isRaining() && level.canSeeSky(at)) {
                variant = DustDevilEntity.VARIANT_RAIN;
            } else if (isDesertish(level, at)) {
                variant = DustDevilEntity.VARIANT_SANDSTORM;
            } else if (at.getY() > 100) {
                variant = DustDevilEntity.VARIANT_UPDRAFT;
            } else {
                continue;
            }
            int dx = random.nextInt(40) - 20;
            int dz = random.nextInt(40) - 20;
            BlockPos spawn = new BlockPos(at.getX() + dx, level.getHeight(Heightmap.Types.WORLD_SURFACE, at.getX() + dx, at.getZ() + dz), at.getZ() + dz);
            DustDevilEntity devil = ModRegistry.DUST_DEVIL.get().create(level);
            if (devil != null) {
                devil.moveTo(spawn.getX() + 0.5, spawn.getY(), spawn.getZ() + 0.5, random.nextFloat() * 360.0F, 0.0F);
                devil.setVariant(variant);
                level.addFreshEntity(devil);
            }
        }
    }

    private static boolean isDesertish(ServerLevel level, BlockPos pos) {
        return level.getBiome(pos).unwrapKey()
                .map(key -> key.location().getPath().contains("desert") || key.location().getPath().contains("badlands"))
                .orElse(false);
    }

    // ------------------------------------------------------------------ dwarves

    /**
     * Dwarves naturally spawn deep underground: every two minutes a random
     * dark cave spot near a player is tried. They persist once spawned.
     */
    private static void trySpawnDwarves(ServerLevel level) {
        if (level.players().isEmpty() || level.getDifficulty() == net.minecraft.world.Difficulty.PEACEFUL) {
            return;
        }
        RandomSource random = level.getRandom();
        var player = level.players().get(random.nextInt(level.players().size()));
        int minY = level.getMinBuildHeight() + 6;
        int maxY = Math.min(level.getSeaLevel() - 6, player.getBlockY() + 40);
        if (maxY <= minY) {
            return;
        }
        for (int attempt = 0; attempt < 10; attempt++) {
            int x = player.getBlockX() + random.nextInt(65) - 32;
            int z = player.getBlockZ() + random.nextInt(65) - 32;
            int y = minY + random.nextInt(maxY - minY);
            BlockPos pos = new BlockPos(x, y, z);
            if (!level.hasChunkAt(pos)) {
                continue;
            }
            if (!level.getBlockState(pos).isAir()
                    || !level.getBlockState(pos.below()).isSolidRender(level, pos)
                    || level.getMaxLocalRawBrightness(pos) >= 9
                    || !level.getFluidState(pos).isEmpty()) {
                continue;
            }
            int count = 1 + random.nextInt(2);
            for (int i = 0; i < count; i++) {
                DwarfEntity dwarf = ModRegistry.DWARF.get().create(level);
                if (dwarf == null) {
                    return;
                }
                dwarf.moveTo(pos.getX() + 0.5 + (i - 0.5) * 0.6, pos.getY(), pos.getZ() + 0.5 + (i - 0.5) * 0.6,
                        random.nextFloat() * 360.0F, 0.0F);
                dwarf.setPersistenceRequired();
                level.addFreshEntity(dwarf);
            }
            return;
        }
    }

    // ------------------------------------------------------------------ rust mob explosions

    @SubscribeEvent
    public static void onExplosionDetonate(ExplosionEvent.Detonate event) {
        if (!(event.getLevel() instanceof ServerLevel level)) {
            return;
        }
        var source = event.getExplosion().getDirectSourceEntity();
        if (Corrosion.isCorrosiveEntity(source)) {
            Corrosion.applyCorrosiveBlast(level, source);
        }
    }

    // ------------------------------------------------------------------ glass hurts

    @SubscribeEvent
    public static void onBreakGlass(BlockEvent.BreakEvent event) {
        BlockState state = event.getState();
        Block block = state.getBlock();
        boolean glass = block == Blocks.GLASS || block == Blocks.GLASS_PANE || block == Blocks.TINTED_GLASS
                || BuiltInRegistries.BLOCK.getKey(block).getPath().contains("stained_glass");
        if (glass && event.getPlayer() != null && !event.getPlayer().getAbilities().instabuild) {
            event.getPlayer().hurt(event.getPlayer().damageSources().generic(), 1.0F);
        }
    }

    // ------------------------------------------------------------------ lockjaw

    @SubscribeEvent
    public static void onUseItem(LivingEntityUseItemEvent.Start event) {
        if (event.getEntity().hasEffect(ModRegistry.LOCKJAW)
                && event.getItem().has(net.minecraft.core.component.DataComponents.FOOD)) {
            event.setCanceled(true); // lockjaw: the mouth does not open
        }
    }

    // ------------------------------------------------------------------ thrown anvils

    /** Right-clicking with an anvil throws it instead of nothing. */
    @SubscribeEvent
    public static void onRightClick(net.neoforged.neoforge.event.entity.player.PlayerInteractEvent.RightClickItem event) {
        ItemStack stack = event.getItemStack();
        boolean rustyAnvil = stack.getItem() == ModRegistry.RUSTY_ANVIL_ITEM.get();
        if (!stack.is(net.minecraft.world.item.Items.ANVIL) && !rustyAnvil) {
            return;
        }
        if (!(event.getLevel() instanceof net.minecraft.server.level.ServerLevel level)) {
            return;
        }
        ThrownAnvilEntity anvil = new ThrownAnvilEntity(level, event.getEntity(), rustyAnvil);
        anvil.shootFromRotation(event.getEntity(), event.getEntity().getXRot(), event.getEntity().getYRot(), 0.0F, 1.6F, 0.6F);
        level.addFreshEntity(anvil);
        stack.shrink(1);
        event.getEntity().getCooldowns().addCooldown(stack.getItem() == ModRegistry.RUSTY_ANVIL_ITEM.get()
                ? ModRegistry.RUSTY_ANVIL_ITEM.get() : net.minecraft.world.item.Items.ANVIL, 15);
        event.setCanceled(true);
    }

    // ------------------------------------------------------------------ enchantment: rusty + creamed up

    /**
     * rusty: all harvested blocks are rusted (the block itself, not the drop).
     * creamed up: rusted harvests drop the original block instead.
     */
    @SubscribeEvent
    public static void onBreakBlock(BlockEvent.BreakEvent event) {
        if (!(event.getLevel() instanceof net.minecraft.server.level.ServerLevel level)) {
            return;
        }
        net.minecraft.world.entity.player.Player player = event.getPlayer();
        if (player == null || player.getAbilities().instabuild) {
            return;
        }
        ItemStack tool = player.getMainHandItem();
        BlockState state = event.getState();
        // creamed up: rusted blocks hand out the original
        if (state.getBlock() instanceof com.corrosion.block.RustedBlock rusted
                && hasEnchant(tool, CREAMED_UP_NAME)) {
            event.setCanceled(true);
            level.setBlock(event.getPos(), net.minecraft.world.level.block.Blocks.AIR.defaultBlockState(), Block.UPDATE_ALL);
            net.minecraft.world.entity.item.ItemEntity drop = new net.minecraft.world.entity.item.ItemEntity(
                    level, event.getPos().getX() + 0.5, event.getPos().getY() + 0.5, event.getPos().getZ() + 0.5,
                    new ItemStack(rusted.getSource()));
            level.addFreshEntity(drop);
            tool.getItem().mineBlock(tool, level, state, event.getPos(), player);
            return;
        }
        // rusty: the harvested block rusts instead of dropping
        if (hasEnchant(tool, RUSTY_NAME) && Corrosion.infect(level, event.getPos())) {
            event.setCanceled(true);
            tool.getItem().mineBlock(tool, level, state, event.getPos(), player);
        }
    }

    private static final String RUSTY_NAME = "corrosion:rusty";
    private static final String CREAMED_UP_NAME = "corrosion:creamed_up";

    private static boolean hasEnchant(ItemStack stack, String id) {
        var ench = stack.get(net.minecraft.core.component.DataComponents.ENCHANTMENTS);
        if (ench == null) {
            return false;
        }
        for (var holder : ench.keySet()) {
            if (holder.getRegisteredName().equals(id)) {
                return true;
            }
        }
        return false;
    }

    /**
     * rusty in combat: rust I on hit (datapack), tetanus when hitting a rusted
     * victim, and lockjaw 50% of the time when hitting a tetanus victim.
     */
    @SubscribeEvent
    public static void onDamage(net.neoforged.neoforge.event.entity.living.LivingDamageEvent.Post event) {
        if (event.getSource().getDirectEntity() instanceof net.minecraft.world.entity.LivingEntity attacker) {
            ItemStack weapon = attacker.getMainHandItem();
            if (hasEnchant(weapon, RUSTY_NAME)) {
                net.minecraft.world.entity.LivingEntity victim = event.getEntity();
                if (victim.hasEffect(ModRegistry.RUST)) {
                    victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(ModRegistry.TETANUS, 300, 0), attacker);
                }
                if (victim.hasEffect(ModRegistry.TETANUS)
                        && attacker.getRandom().nextFloat() < 0.5F) {
                    victim.addEffect(new net.minecraft.world.effect.MobEffectInstance(ModRegistry.LOCKJAW, 300, 0), attacker);
                }
            }
        }
    }

    /** Dying with rust, tetanus or lockjaw rusts the ground below. */
    @SubscribeEvent
    public static void onDeath(net.neoforged.neoforge.event.entity.living.LivingDeathEvent event) {
        if (!(event.getEntity().level() instanceof net.minecraft.server.level.ServerLevel level)) {
            return;
        }
        net.minecraft.world.entity.LivingEntity entity = event.getEntity();
        if (entity.hasEffect(ModRegistry.RUST) || entity.hasEffect(ModRegistry.TETANUS) || entity.hasEffect(ModRegistry.LOCKJAW)) {
            Corrosion.infectArea(level, entity.blockPosition(), 2, 8, level.getRandom());
            if (entity instanceof net.minecraft.world.entity.animal.IronGolem golem) {
                Corrosion.rustGolem(level, golem);
            }
        }
    }
}
