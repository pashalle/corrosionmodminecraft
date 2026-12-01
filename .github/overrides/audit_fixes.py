from pathlib import Path

root = Path.cwd()

def replace_once(path: str, old: str, new: str, count: int = 1) -> None:
    file = root / path
    source = file.read_text(encoding="utf-8")
    actual = source.count(old)
    if actual != count:
        raise SystemExit(
            f"{path}: expected {count} occurrence(s), found {actual} "
            f"for patch {old[:120]!r}"
        )
    file.write_text(source.replace(old, new), encoding="utf-8")


# 1) Distinguish standalone fluid blocks from solids carrying a waterlogged
# fluid state. A waterlogged fence/slab/stair must never be replaced wholesale
# with contaminated water.
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "    public static boolean isContaminatableFluid(FluidState state) {\n",
    """    /** True only for a fluid block, not a solid block carrying a fluid state. */
    public static boolean isStandaloneFluidBlock(BlockState state) {
        if (state.getBlock() instanceof net.minecraft.world.level.block.LiquidBlock) {
            return true;
        }
        if (state.hasProperty(net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED)
                && state.getValue(net.minecraft.world.level.block.state.properties.BlockStateProperties.WATERLOGGED)) {
            return false;
        }
        // Soft-compatible custom fluid blocks may not extend LiquidBlock.
        // Ordinary replaceable plants are excluded by the vanilla tag.
        return state.canBeReplaced() && !state.is(BlockTags.REPLACEABLE);
    }

    public static boolean isContaminatableFluid(FluidState state) {
"""
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "        if (!fluidState.isEmpty()\n"
    "                && (isContaminatableFluid(fluidState) || isCorrosiveFluid(fluidState))) {",
    "        if (!fluidState.isEmpty() && isStandaloneFluidBlock(state)\n"
    "                && (isContaminatableFluid(fluidState) || isCorrosiveFluid(fluidState))) {",
)
replace_once(
    "main/java/com/corrosion/block/ContaminatedWaterBlock.java",
    """            FluidState fluid = serverLevel.getFluidState(target);
            if (!fluid.isEmpty() && (Corrosion.isContaminatableFluid(fluid) || Corrosion.isCorrosiveFluid(fluid))) {
                serverLevel.setBlock(target, ModRegistry.CONTAMINATED_WATER.get().defaultBlockState(), net.minecraft.world.level.block.Block.UPDATE_ALL);
                continue;
            }
            BlockState state = serverLevel.getBlockState(target);
            if (!state.isAir() && !Corrosion.isRustFamily(state) && state.getFluidState().isEmpty()) {
                Corrosion.infect(serverLevel, target);
            }""",
    """            BlockState state = serverLevel.getBlockState(target);
            FluidState fluid = state.getFluidState();
            if (!fluid.isEmpty() && Corrosion.isStandaloneFluidBlock(state)
                    && (Corrosion.isContaminatableFluid(fluid) || Corrosion.isCorrosiveFluid(fluid))) {
                serverLevel.setBlock(target, ModRegistry.CONTAMINATED_WATER.get().defaultBlockState(), net.minecraft.world.level.block.Block.UPDATE_ALL);
                continue;
            }
            // Waterlogged solids are infected as blocks; their fluid state must
            // not cause the entire fence/slab/stair to be replaced by a fluid.
            if (!state.isAir() && !Corrosion.isRustFamily(state)) {
                Corrosion.infect(serverLevel, target);
            }"""
)

# 2) Add snow precipitation to wet-weather checks. Vanilla isRainingAt only
# reports rain; snowing biomes need the biome precipitation test as well.
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "    /** A spreader is wet when it holds water, touches water, or has rain falling on it. */\n",
    """    /** Rain or snowfall is reaching this position from the sky. */
    public static boolean isWetWeatherAt(ServerLevel level, BlockPos pos) {
        if (level.isRainingAt(pos)) {
            return true;
        }
        return level.isRaining()
                && level.canSeeSky(pos)
                && level.getBiome(pos).value().getPrecipitationAt(pos)
                        == net.minecraft.world.level.biome.Biome.Precipitation.SNOW;
    }

    /** A spreader is wet when it holds water, touches water, or has precipitation falling on it. */
"""
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "        if (level.isRainingAt(pos.above())) {",
    "        if (isWetWeatherAt(level, pos.above())) {",
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "        } else if (level.isRainingAt(pos.above())) {",
    "        } else if (isWetWeatherAt(level, pos.above())) {",
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    "        // Rain reaches the block when the cell directly above it is receiving rain\n"
    "        // (vanilla isRainingAt handles heightmap and biome checks).\n"
    "        return level.isRainingAt(pos.above());",
    "        // Rain or snow reaches the block when the cell above it is exposed.\n"
    "        return isWetWeatherAt(level, pos.above());",
)
replace_once(
    "main/java/com/corrosion/block/CorrodedMetalBlock.java",
    "        } else if (level.isRainingAt(pos.above())) {",
    "        } else if (Corrosion.isWetWeatherAt(level, pos.above())) {",
)
replace_once(
    "main/java/com/corrosion/block/CorrodedMetalBlock.java",
    "        if (level.isRainingAt(pos.above()) && level.getBlockState(pos.above()).isAir()",
    "        if (Corrosion.isWetWeatherAt(level, pos.above()) && level.getBlockState(pos.above()).isAir()",
)

# 3) Tetanus and Glasssharded reduce healing; they do not independently deal
# damage-over-time or movement/attack debuffs. Apply both in the heal event.
replace_once(
    "main/java/com/corrosion/effect/TetanusEffect.java",
    """import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

public class TetanusEffect
extends MobEffect {
    public TetanusEffect() {
        super(MobEffectCategory.HARMFUL, 5982778);
        this.addAttributeModifier(Attributes.MOVEMENT_SPEED, ResourceLocation.fromNamespaceAndPath("corrosion", "tetanus_speed"), -0.25, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        this.addAttributeModifier(Attributes.ATTACK_DAMAGE, ResourceLocation.fromNamespaceAndPath("corrosion", "tetanus_damage"), -2.0, AttributeModifier.Operation.ADD_VALUE);
    }

    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return duration % 80 == 0;
    }

    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        entity.hurt(entity.damageSources().magic(), 0.5f + (float)amplifier * 0.5f);
        return true;
    }
}""",
    """import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Tetanus reduces healing; it does not independently deal damage. */
public class TetanusEffect extends MobEffect {
    public TetanusEffect() {
        super(MobEffectCategory.HARMFUL, 5982778);
    }
}""",
)
replace_once(
    "main/java/com/corrosion/effect/GlassshardedEffect.java",
    """import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;

/**
 * Glasssharded: the glass-mirror twin of tetanus. Glass dust in the wounds
 * slows and weakens, but never infects.
 */
public class GlassshardedEffect
extends MobEffect {
    public GlassshardedEffect() {
        super(MobEffectCategory.HARMFUL, 0xDDDDDD);
        this.addAttributeModifier(Attributes.MOVEMENT_SPEED, ResourceLocation.fromNamespaceAndPath("corrosion", "glasssharded_speed"), -0.25, AttributeModifier.Operation.ADD_MULTIPLIED_TOTAL);
        this.addAttributeModifier(Attributes.ATTACK_DAMAGE, ResourceLocation.fromNamespaceAndPath("corrosion", "glasssharded_damage"), -2.0, AttributeModifier.Operation.ADD_VALUE);
    }

    @Override
    public boolean shouldApplyEffectTickThisTick(int duration, int amplifier) {
        return duration % 80 == 0;
    }

    @Override
    public boolean applyEffectTick(LivingEntity entity, int amplifier) {
        entity.hurt(entity.damageSources().magic(), 0.5F + amplifier * 0.5F);
        return true;
    }
}""",
    """import net.minecraft.world.effect.MobEffect;
import net.minecraft.world.effect.MobEffectCategory;

/** Glasssharded mirrors Tetanus's healing reduction without rust infection. */
public class GlassshardedEffect extends MobEffect {
    public GlassshardedEffect() {
        super(MobEffectCategory.HARMFUL, 0xDDDDDD);
    }
}""",
)
replace_once(
    "main/java/com/corrosion/corrosion/EngineEvents.java",
    """        if (event.getEntity().hasEffect(ModRegistry.LOCKJAW)
                && event.getItem().has(net.minecraft.core.component.DataComponents.FOOD)) {""",
    """        if ((event.getEntity().hasEffect(ModRegistry.LOCKJAW)
                || event.getEntity().hasEffect(ModRegistry.MICROGLASS))
                && event.getItem().has(net.minecraft.core.component.DataComponents.FOOD)) {""",
)
replace_once(
    "main/java/com/corrosion/corrosion/EngineEvents.java",
    """        var tetanus = event.getEntity().getEffect(ModRegistry.TETANUS);
        if (tetanus != null) {
            float multiplier = Math.max(0.10F, 0.50F - 0.10F * tetanus.getAmplifier());
            event.setAmount(event.getAmount() * multiplier);
        }""",
    """        float multiplier = 1.0F;
        var tetanus = event.getEntity().getEffect(ModRegistry.TETANUS);
        if (tetanus != null) {
            multiplier *= Math.max(0.10F, 0.50F - 0.10F * tetanus.getAmplifier());
        }
        var glasssharded = event.getEntity().getEffect(ModRegistry.GLASSSHARDED);
        if (glasssharded != null) {
            multiplier *= Math.max(0.10F, 0.50F - 0.10F * glasssharded.getAmplifier());
        }
        if (multiplier < 1.0F) {
            event.setAmount(event.getAmount() * multiplier);
        }""",
)
replace_once(
    "main/java/com/corrosion/corrosion/EngineEvents.java",
    "        if (event.getSource().getDirectEntity() instanceof net.minecraft.world.entity.LivingEntity attacker) {",
    "        if (event.getSource().getEntity() instanceof net.minecraft.world.entity.LivingEntity attacker) {",
)

# 4) Glass armour must remain worse than a full leather set (7 armour points).
replace_once(
    "main/java/com/corrosion/item/GlassArmorMaterial.java",
    "new ArmorMaterial(Map.of(ArmorItem.Type.BOOTS, 8, ArmorItem.Type.LEGGINGS, 10, ArmorItem.Type.CHESTPLATE, 12, ArmorItem.Type.HELMET, 8), 12, SoundEvents.ARMOR_EQUIP_GENERIC, () -> Ingredient.of((ItemLike[])new ItemLike[]{(ItemLike)ModRegistry.GLASS_INGOT.get()}), List.of(new ArmorMaterial.Layer(ResourceLocation.fromNamespaceAndPath(\"corrosion\", \"glass\"))), 4.0f, 0.4f)",
    "new ArmorMaterial(Map.of(ArmorItem.Type.BOOTS, 1, ArmorItem.Type.LEGGINGS, 1, ArmorItem.Type.CHESTPLATE, 2, ArmorItem.Type.HELMET, 1), 12, SoundEvents.ARMOR_EQUIP_GENERIC, () -> Ingredient.of((ItemLike[])new ItemLike[]{(ItemLike)ModRegistry.GLASS_INGOT.get()}), List.of(new ArmorMaterial.Layer(ResourceLocation.fromNamespaceAndPath(\"corrosion\", \"glass\"))), 0.0f, 0.0f)",
)
# Rust tools keep their gold-equivalent mining/attack characteristics but have
# fewer uses than vanilla gold tools (32).
replace_once(
    "main/java/com/corrosion/item/RustTier.java",
    "        return 250;",
    "        return 16;",
)

# 5) Hollowed wood covers wood, stripped logs and stripped wood, not just logs.
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """    /** The vanilla logs that become hollowed wood. */
    public static final List<String> HOLLOWED_SOURCES = List.of(
            "minecraft:oak_log", "minecraft:spruce_log", "minecraft:birch_log", "minecraft:jungle_log",
            "minecraft:acacia_log", "minecraft:dark_oak_log", "minecraft:mangrove_log", "minecraft:cherry_log");""",
    """    /** Vanilla log, wood, stripped-log and stripped-wood blocks become hollowed wood. */
    public static final List<String> HOLLOWED_SOURCES = List.of(
            "minecraft:oak_log", "minecraft:oak_wood", "minecraft:stripped_oak_log", "minecraft:stripped_oak_wood",
            "minecraft:spruce_log", "minecraft:spruce_wood", "minecraft:stripped_spruce_log", "minecraft:stripped_spruce_wood",
            "minecraft:birch_log", "minecraft:birch_wood", "minecraft:stripped_birch_log", "minecraft:stripped_birch_wood",
            "minecraft:jungle_log", "minecraft:jungle_wood", "minecraft:stripped_jungle_log", "minecraft:stripped_jungle_wood",
            "minecraft:acacia_log", "minecraft:acacia_wood", "minecraft:stripped_acacia_log", "minecraft:stripped_acacia_wood",
            "minecraft:dark_oak_log", "minecraft:dark_oak_wood", "minecraft:stripped_dark_oak_log", "minecraft:stripped_dark_oak_wood",
            "minecraft:mangrove_log", "minecraft:mangrove_wood", "minecraft:stripped_mangrove_log", "minecraft:stripped_mangrove_wood",
            "minecraft:cherry_log", "minecraft:cherry_wood", "minecraft:stripped_cherry_log", "minecraft:stripped_cherry_wood",
            "minecraft:bamboo_block", "minecraft:stripped_bamboo_block");""",
)

# 6) Fix column crushing: count the base structural block toward the configured
# height, and do not treat the base as a bottom if a crushable column block sits
# directly underneath it.
replace_once(
    "main/java/com/corrosion/corrosion/StructuralEngine.java",
    """        // this must be the bottom: nothing structural below
        if (level.getBlockState(pos.below()).getBlock() instanceof FallingBlock
                || isStructural(level.getBlockState(pos.below()))) {
            return;
        }""",
    """        // This must be the bottom of the complete crushable column.
        BlockPos belowPos = pos.below();
        if (isColumnBlock(level, belowPos, level.getBlockState(belowPos))) {
            return;
        }""",
)
replace_once(
    "main/java/com/corrosion/corrosion/StructuralEngine.java",
    "        if (height < CRUSH_HEIGHT) {",
    "        if (height + 1 < CRUSH_HEIGHT) {",
)

# 7) Biome JSON must reference the exact particle registry id registered by
# ModRegistry. The old "corrosion:rust" id did not exist; the registered id is
# "corrosion:rust_particle", and the bad reference prevents worlds from loading.
import json

biome_dir = root / "main/resources/data/corrosion/worldgen/biome"
biome_files = sorted(biome_dir.glob("rusted_*.json"))
if not biome_files:
    raise SystemExit(f"No generated rusted biome JSON files found under {biome_dir}")

registered = (root / "main/java/com/corrosion/registry/ModRegistry.java").read_text(encoding="utf-8")
if 'PARTICLES.register("rust_particle"' not in registered:
    raise SystemExit("ModRegistry does not register corrosion:rust_particle")

old_particle_ref = '"type": "corrosion:rust"'
new_particle_ref = '"type": "corrosion:rust_particle"'
fixed_biomes = 0
registered_particle_biomes = 0
for biome_file in biome_files:
    biome_text = biome_file.read_text(encoding="utf-8")
    if old_particle_ref in biome_text:
        fixed_biomes += biome_text.count(old_particle_ref)
        biome_text = biome_text.replace(old_particle_ref, new_particle_ref)
        biome_file.write_text(biome_text, encoding="utf-8")
    biome_data = json.loads(biome_text)
    particle = biome_data.get("effects", {}).get("particle")
    if particle is not None:
        particle_type = particle.get("options", {}).get("type")
        if particle_type == "corrosion:rust":
            raise SystemExit(
                f"{biome_file}: stale particle registry id corrosion:rust"
            )
        if particle_type == "corrosion:rust_particle":
            registered_particle_biomes += 1

if registered_particle_biomes == 0:
    raise SystemExit("No rusted biome references the registered corrosion:rust_particle")

print("Corrosion correctness fixes applied successfully.")



# 7) Source-verified Alex's Caves and Desertification compatibility.
# Replace the old guessed-registry scan with identifiers and tags confirmed
# from the 1.21.1 NeoForge Alex's Caves source and Desertification's public docs.
(root / "main/java/com/corrosion/compat/CompatHooks.java").write_text(r'''package com.corrosion.compat;

import com.corrosion.Config;
import com.corrosion.corrosion.Corrosion;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.neoforged.fml.ModList;
import net.neoforged.fml.event.lifecycle.FMLCommonSetupEvent;

import java.util.ArrayList;
import java.util.List;

/** Soft compatibility using source-verified registry IDs and documented tags. */
public final class CompatHooks {
    private static volatile List<String> autoCorrosiveFluids = List.of();
    private static volatile List<String> autoCorrosiveBlocks = List.of();
    private static volatile List<String> autoSpottedBlocks = List.of();
    private static volatile List<String> autoDecayBlocks = List.of();
    private static volatile List<String> autoSandBlocks = List.of();

    private CompatHooks() {
    }

    public static void onCommonSetup(FMLCommonSetupEvent event) {
        event.enqueueWork(CompatHooks::detectAutoHooks);
    }

    private static void detectAutoHooks() {
        List<String> fluids = new ArrayList<>();
        List<String> blocks = new ArrayList<>();
        List<String> spotted = new ArrayList<>();
        List<String> decay = new ArrayList<>();
        List<String> sand = new ArrayList<>();

        if (ModList.get().isLoaded("alexscaves")) {
            // ACFluidRegistry: Source "acid" and Flowing "acid_flowing".
            // Purple soda is deliberately not corrosive.
            fluids.add("alexscaves:acid");
            fluids.add("alexscaves:acid_flowing");

            // ACBlockRegistry: UnrefinedWasteBlock is a falling irradiated
            // block, not a fluid. It spreads corrosion as its own carrier.
            blocks.add("alexscaves:unrefined_waste");

            // SundropBlock is the Candy Cavity rainbow emitter. Other candy
            // structures get brown spots rather than being replaced. The
            // sixteen rock-candy colours are covered by ACTagRegistry.ROCK_CANDIES.
            spotted.add("alexscaves:sundrop");
            spotted.add("alexscaves:sugar_glass");
            spotted.add("alexscaves:frostmint");
            spotted.add("alexscaves:candy_cane");
            spotted.add("alexscaves:candy_cane_block");
            spotted.add("alexscaves:chiseled_candy_cane_block");
            spotted.add("alexscaves:stripped_candy_cane_block");
            spotted.add("alexscaves:candy_cane_pole");
            spotted.add("alexscaves:stripped_candy_cane_pole");
        }

        // Desertification publishes these exact sand block IDs. Vanilla red
        // sand remains part of Corrosion's built-in sand family.
        addRegisteredBlock(sand, "desert:desert_sand");
        addRegisteredBlock(sand, "desert:orange_sand");

        // Retain the user-configured namespace scan only for infection-mod
        // biomass blocks (Spore, Phayriosis, etc.), not for AC or Desertification.
        for (String namespace : Config.compatDecayNamespaces()) {
            String ns = namespace.trim().toLowerCase();
            if (ns.isEmpty()) {
                continue;
            }
            for (Block block : BuiltInRegistries.BLOCK) {
                ResourceLocation id = BuiltInRegistries.BLOCK.getKey(block);
                if (!id.getNamespace().equals(ns)) {
                    continue;
                }
                String path = id.getPath();
                if (path.contains("biomass") || path.contains("flesh")
                        || path.contains("growth") || path.contains("infected")) {
                    decay.add(id.toString());
                }
            }
        }

        autoCorrosiveFluids = List.copyOf(fluids);
        autoCorrosiveBlocks = List.copyOf(blocks);
        autoSpottedBlocks = List.copyOf(spotted);
        autoDecayBlocks = List.copyOf(decay);
        autoSandBlocks = List.copyOf(sand);
        refreshFromConfig();
    }

    private static void addRegisteredBlock(List<String> target, String idText) {
        ResourceLocation id = ResourceLocation.tryParse(idText);
        if (id != null && BuiltInRegistries.BLOCK.containsKey(id)) {
            target.add(id.toString());
        }
    }

    public static void refreshFromConfig() {
        List<String> corrosiveFluids = new ArrayList<>(configList(Config::compatCorrosiveFluids));
        corrosiveFluids.addAll(autoCorrosiveFluids);
        List<String> corrosiveBlocks = new ArrayList<>(configList(Config::compatCorrosiveBlocks));
        corrosiveBlocks.addAll(autoCorrosiveBlocks);
        List<String> spotted = new ArrayList<>(configList(Config::compatSpottedBlocks));
        spotted.addAll(autoSpottedBlocks);
        List<String> decay = new ArrayList<>(configList(Config::compatDecayBlocks));
        decay.addAll(autoDecayBlocks);
        List<String> contaminatable = new ArrayList<>(configList(Config::contaminatableFluids));
        contaminatable.addAll(autoCorrosiveFluids);

        Corrosion.reloadCorrosiveFluids(corrosiveFluids);
        Corrosion.reloadCorrosiveBlocks(corrosiveBlocks);
        Corrosion.reloadBrownSpotBlocks(spotted);
        Corrosion.reloadDecayBlocks(decay);
        Corrosion.reloadContaminatableFluids(contaminatable);

        List<String> sandBlocks = new ArrayList<>(configList(Config::sandWhitelist));
        sandBlocks.addAll(autoSandBlocks);
        Corrosion.reloadSandWhitelist(sandBlocks);
    }

    private static List<String> configList(java.util.function.Supplier<List<? extends String>> supplier) {
        try {
            return new ArrayList<>(supplier.get());
        } catch (IllegalStateException unloaded) {
            return new ArrayList<>();
        }
    }
}
''', encoding="utf-8")

# Include both documented NeoForge flowing-fluid naming patterns. Alex's
# Caves uses <fluid>_flowing rather than flowing_<fluid>.
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    '''                BuiltInRegistries.FLUID.getOptional(ResourceLocation.fromNamespaceAndPath(rl.getNamespace(), "flowing_" + rl.getPath()))
                        .ifPresent(fluids::add);
''',
    '''                BuiltInRegistries.FLUID.getOptional(ResourceLocation.fromNamespaceAndPath(rl.getNamespace(), "flowing_" + rl.getPath()))
                        .ifPresent(fluids::add);
                BuiltInRegistries.FLUID.getOptional(ResourceLocation.fromNamespaceAndPath(rl.getNamespace(), rl.getPath() + "_flowing"))
                        .ifPresent(fluids::add);
'''
)

# Respect Desertification's explicit cross-infection exemption tag, and
# Alex's Caves' authoritative rock-candy tag.
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    '''    private static final TagKey<Block> UNRUSTABLE_TAG = TagKey.create(Registries.BLOCK,
            ResourceLocation.fromNamespaceAndPath("corrosion", "unrustable"));
''',
    '''    private static final TagKey<Block> UNRUSTABLE_TAG = TagKey.create(Registries.BLOCK,
            ResourceLocation.fromNamespaceAndPath("corrosion", "unrustable"));
    private static final TagKey<Block> DESERTIFICATION_OTHER_MODS_UNINFECTABLE = TagKey.create(
            Registries.BLOCK, ResourceLocation.fromNamespaceAndPath("desert", "other_mods_uninfectable"));
    private static final TagKey<Block> ALEXSCAVES_ROCK_CANDIES = TagKey.create(
            Registries.BLOCK, ResourceLocation.fromNamespaceAndPath("alexscaves", "rock_candies"));
'''
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    '''    public static boolean isBrownSpotBlock(BlockState state) {
        return brownSpotBlocks.contains(state.getBlock());
    }
''',
    '''    public static boolean isBrownSpotBlock(BlockState state) {
        return brownSpotBlocks.contains(state.getBlock()) || state.is(ALEXSCAVES_ROCK_CANDIES);
    }
'''
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    '''    public static boolean isUnrustable(BlockState state) {
        return state.is(UNRUSTABLE_TAG) || extraUnrustable.contains(state.getBlock());
    }
''',
    '''    public static boolean isUnrustable(BlockState state) {
        return state.is(UNRUSTABLE_TAG)
                || state.is(DESERTIFICATION_OTHER_MODS_UNINFECTABLE)
                || extraUnrustable.contains(state.getBlock());
    }
'''
)
replace_once(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    '''        if (isRustFamily(state)) {
            return false;
        }
        // treated blocks were crafted with the anti-rust treatment and never rust
''',
    '''        if (isRustFamily(state)) {
            return false;
        }
        // Desertification explicitly marks blocks which other infection mods
        // must leave alone. Check before sand, metal, biomass or candy handlers.
        if (state.is(DESERTIFICATION_OTHER_MODS_UNINFECTABLE)) {
            return false;
        }
        // treated blocks were crafted with the anti-rust treatment and never rust
'''
)

# Add Desertification's orange sand alongside its primary desert sand.
replace_once(
    "main/java/com/corrosion/Config.java",
    '''    private static final ModConfigSpec.ConfigValue<List<? extends String>> SAND_WHITELIST = BUILDER.comment("Blocks treated as sand infection carriers. Desertification sand is auto-detected when available; add full block ids here for other sand types.").defineListAllowEmpty("conversion.sandWhitelist", List.of("desert:desert_sand"), () -> "", o -> o instanceof String s && !s.isBlank());
''',
    '''    private static final ModConfigSpec.ConfigValue<List<? extends String>> SAND_WHITELIST = BUILDER.comment("Blocks treated as sand infection carriers. Desertification desert_sand and orange_sand are included when present; vanilla sand and red sand are always included.").defineListAllowEmpty("conversion.sandWhitelist", List.of("desert:desert_sand", "desert:orange_sand"), () -> "", o -> o instanceof String s && !s.isBlank());
'''
)

# Alex's Caves spawns this particle beam from Sundrop POIs. A small server
# overlay follows the same semicircular geometry when either endpoint has
# grown Corrosion's brown flaky-rust spots. No AC classes are hard-linked.
(root / "main/java/com/corrosion/compat/SundropRainbowCompat.java").write_text(r'''package com.corrosion.compat;

import com.corrosion.block.FlakyRustBlock;
import com.corrosion.registry.ModRegistry;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.ResourceKey;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.ai.village.poi.PoiManager;
import net.minecraft.world.entity.ai.village.poi.PoiType;
import net.minecraft.world.phys.Vec3;
import net.neoforged.fml.ModList;

import java.util.Optional;

public final class SundropRainbowCompat {
    private static final ResourceLocation SUNDROP_BLOCK =
            ResourceLocation.fromNamespaceAndPath("alexscaves", "sundrop");
    private static final ResourceKey<PoiType> SUNDROP_POI = ResourceKey.create(
            Registries.POINT_OF_INTEREST_TYPE,
            ResourceLocation.fromNamespaceAndPath("alexscaves", "sundrop"));
    private static final int SEARCH_RADIUS = 30;
    private static final int SPECKLE_COUNT = 18;

    private SundropRainbowCompat() {
    }

    public static void tick(MinecraftServer server, long gameTick) {
        if (gameTick % 40L != 0L || !ModList.get().isLoaded("alexscaves")) {
            return;
        }
        for (ServerPlayer player : server.getPlayerList().getPlayers()) {
            ServerLevel level = player.serverLevel();
            RandomSource random = level.getRandom();
            BlockPos originSearch = player.blockPosition();
            Optional<BlockPos> fromResult = level.getPoiManager().getRandom(
                    holder -> holder.is(SUNDROP_POI),
                    candidate -> level.hasChunkAt(candidate)
                            && candidate.distSqr(originSearch) <= SEARCH_RADIUS * SEARCH_RADIUS,
                    PoiManager.Occupancy.ANY, originSearch, SEARCH_RADIUS, random);
            if (fromResult.isEmpty()) {
                continue;
            }
            BlockPos from = fromResult.get();
            if (!isSundrop(level, from)) {
                continue;
            }
            Optional<BlockPos> toResult = level.getPoiManager().getRandom(
                    holder -> holder.is(SUNDROP_POI),
                    candidate -> !candidate.equals(from)
                            && candidate.distSqr(from) < SEARCH_RADIUS * SEARCH_RADIUS
                            && level.hasChunkAt(candidate),
                    PoiManager.Occupancy.ANY, from, SEARCH_RADIUS, random);
            if (toResult.isEmpty()) {
                continue;
            }
            BlockPos to = toResult.get();
            if (!isSundrop(level, to) || (!hasRustSpots(level, from) && !hasRustSpots(level, to))) {
                continue;
            }
            spawnBrownSpeckles(level, from, to, random);
        }
    }

    private static boolean isSundrop(ServerLevel level, BlockPos pos) {
        return BuiltInRegistries.BLOCK.getKey(level.getBlockState(pos).getBlock()).equals(SUNDROP_BLOCK);
    }

    private static boolean hasRustSpots(ServerLevel level, BlockPos sundropPos) {
        for (Direction direction : Direction.values()) {
            BlockPos spotPos = sundropPos.relative(direction);
            var state = level.getBlockState(spotPos);
            if (state.getBlock() instanceof FlakyRustBlock
                    && state.getValue(FlakyRustBlock.faceProperty(direction.getOpposite()))) {
                return true;
            }
        }
        return false;
    }

    private static void spawnBrownSpeckles(ServerLevel level, BlockPos from, BlockPos to,
                                           RandomSource random) {
        Vec3 start = Vec3.atCenterOf(from);
        Vec3 end = Vec3.atCenterOf(to);
        double distance = start.distanceTo(end);
        double dx = end.x - start.x;
        double dz = end.z - start.z;
        double horizontal = Math.sqrt(dx * dx + dz * dz);
        if (horizontal < 1.0E-5D) {
            return;
        }
        double dirX = dx / horizontal;
        double dirZ = dz / horizontal;
        for (int i = 0; i < SPECKLE_COUNT; i++) {
            double t = (i + random.nextDouble()) / SPECKLE_COUNT;
            double x = start.x + dirX * distance * t;
            double y = start.y + Math.sin(Math.PI * t) * Math.max(distance, 1.0D);
            double z = start.z + dirZ * distance * t;
            level.sendParticles(ModRegistry.RUST_PARTICLE.get(), x, y, z,
                    1, 0.025D, 0.025D, 0.025D, 0.0D);
        }
    }
}
''', encoding="utf-8")

replace_once(
    "main/java/com/corrosion/corrosion/EngineEvents.java",
    '''        // the structural nightmare: topples, span collapses, displacement
        StructuralEngine.tick(event.getServer());
''',
    '''        // the structural nightmare: topples, span collapses, displacement
        StructuralEngine.tick(event.getServer());
        // Brown-rust speckles appear along Alex's Caves Sundrop rainbow.
        com.corrosion.compat.SundropRainbowCompat.tick(event.getServer(), tick);
'''
)

# Regression checks are intentionally coupled to the exact source contracts.
compat = (root / "main/java/com/corrosion/compat/CompatHooks.java").read_text(encoding="utf-8")
corrosion = (root / "main/java/com/corrosion/corrosion/Corrosion.java").read_text(encoding="utf-8")
events = (root / "main/java/com/corrosion/corrosion/EngineEvents.java").read_text(encoding="utf-8")
config = (root / "main/java/com/corrosion/Config.java").read_text(encoding="utf-8")
rainbow = (root / "main/java/com/corrosion/compat/SundropRainbowCompat.java").read_text(encoding="utf-8")
for needle in ('"alexscaves:acid"', '"alexscaves:acid_flowing"', '"alexscaves:unrefined_waste"',
               '"alexscaves:sundrop"', '"desert:desert_sand"', '"desert:orange_sand"'):
    assert needle in compat or needle in config, f"missing explicit compat id {needle}"
assert "nuclear_waste" not in compat and 'path.contains("sand")' not in compat
assert 'ResourceLocation.fromNamespaceAndPath("desert", "other_mods_uninfectable")' in corrosion
assert 'ResourceLocation.fromNamespaceAndPath("alexscaves", "rock_candies")' in corrosion
assert 'rl.getPath() + "_flowing"' in corrosion
assert "SundropRainbowCompat.tick(event.getServer(), tick)" in events
assert "SPECKLE_COUNT" in rainbow and "SUNDROP_POI" in rainbow
print("Source-verified Alex's Caves and Desertification compatibility applied.")


# Rusted variants: particle alias, dynamic block registration, item models and
# source-behaviour delegation.
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """    public static final DeferredHolder<net.minecraft.core.particles.ParticleType<?>, net.minecraft.core.particles.SimpleParticleType> RUST_PARTICLE =
            PARTICLES.register("rust_particle", () -> new net.minecraft.core.particles.SimpleParticleType(false));""",
    """    public static final DeferredHolder<net.minecraft.core.particles.ParticleType<?>, net.minecraft.core.particles.SimpleParticleType> RUST_PARTICLE =
            PARTICLES.register("rust_particle", () -> new net.minecraft.core.particles.SimpleParticleType(false));
    /** Backward-compatible alias for older biome JSON and datapacks. */
    public static final DeferredHolder<net.minecraft.core.particles.ParticleType<?>, net.minecraft.core.particles.SimpleParticleType> RUST_PARTICLE_ALIAS =
            PARTICLES.register("rust", () -> new net.minecraft.core.particles.SimpleParticleType(false));"""
)
replace_once(
    "main/java/com/corrosion/client/ClientSetup.java",
    "        event.registerSpriteSet(ModRegistry.RUST_PARTICLE.get(), RustParticle.Provider::new);",
    "        event.registerSpriteSet(ModRegistry.RUST_PARTICLE.get(), RustParticle.Provider::new);\n"
    "        event.registerSpriteSet(ModRegistry.RUST_PARTICLE_ALIAS.get(), RustParticle.Provider::new);"
)
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """                    Block source = BuiltInRegistries.BLOCK.get(sourceId);
                    if (source == null || source.defaultBlockState().isAir() || source.defaultDestroyTime() < 0.0f) continue;""",
    """                    Block source = BuiltInRegistries.BLOCK.get(sourceId);
                    if (source == null || source.defaultBlockState().isAir()
                            || source.defaultDestroyTime() < 0.0f
                            || source instanceof net.minecraft.world.level.block.EntityBlock
                            || source instanceof net.minecraft.world.level.block.LiquidBlock) continue;"""
)
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """                    RUSTED_BY_SOURCE.put(source, rusted);
                }
                // stubborn life: the leaves' rusted form""",
    """                    RUSTED_BY_SOURCE.put(source, rusted);
                }
                // Discover blocks registered by mods which loaded before Corrosion.
                // Block-entity blocks are excluded: their BlockEntityType registrations
                // are tied to the original block and cannot be copied by a Block wrapper.
                for (Block source : BuiltInRegistries.BLOCK) {
                    ResourceLocation sourceId = BuiltInRegistries.BLOCK.getKey(source);
                    if (sourceId == null || sourceId.getNamespace().equals("corrosion")
                            || RUSTED_BY_SOURCE.containsKey(source)
                            || source.defaultBlockState().isAir()
                            || source.defaultDestroyTime() < 0.0f
                            || source instanceof net.minecraft.world.level.block.EntityBlock
                            || source instanceof net.minecraft.world.level.block.LiquidBlock) {
                        continue;
                    }
                    String dynamicId = "rusted_" + sourceId.getNamespace() + "_" + sourceId.getPath();
                    BlockBehaviour.Properties props = BlockBehaviour.Properties.ofFullCopy(source)
                            .randomTicks().noLootTable()
                            .lightLevel(state -> sourceId.getPath().equals("crying_obsidian") ? 10 : 0);
                    RustedBlock rusted = RustedBlock.create(source, props);
                    helper.register(ResourceLocation.fromNamespaceAndPath("corrosion", dynamicId), rusted);
                    RUSTED_BY_SOURCE.put(source, rusted);
                }
                // stubborn life: the leaves' rusted form"""
)
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """                // Register rusted variants and stubborn life as items for the custom tab.
                for (RustedEntry entry : RUSTED_LIST) {
                    Block source = BuiltInRegistries.BLOCK.get(ResourceLocation.parse(entry.source()));
                    Block rusted = RUSTED_BY_SOURCE.get(source);
                    if (rusted == null) continue;
                    BlockItem item = new BlockItem(rusted, new Item.Properties());
                    helper.register(ResourceLocation.fromNamespaceAndPath("corrosion", entry.id()), item);
                    RUSTED_VARIANT_ITEMS.add(item);
                }""",
    """                // Block and item IDs are identical for all generated variants,
                // including runtime-discovered modded blocks.
                for (Map.Entry<Block, Block> rustedEntry : RUSTED_BY_SOURCE.entrySet()) {
                    if (rustedEntry.getKey() instanceof net.minecraft.world.level.block.EntityBlock) continue;
                    ResourceLocation rustedId = BuiltInRegistries.BLOCK.getKey(rustedEntry.getValue());
                    if (rustedId == null) continue;
                    BlockItem item = new BlockItem(rustedEntry.getValue(), new Item.Properties());
                    helper.register(rustedId, item);
                    RUSTED_VARIANT_ITEMS.add(item);
                }"""
)
(root / "main/java/com/corrosion/block/RustedBlock.java").write_text("package com.corrosion.block;\n\nimport com.corrosion.corrosion.Corrosion;\nimport com.mojang.serialization.MapCodec;\nimport com.mojang.serialization.codecs.RecordCodecBuilder;\nimport net.minecraft.core.BlockPos;\nimport net.minecraft.core.Direction;\nimport net.minecraft.core.registries.BuiltInRegistries;\nimport net.minecraft.resources.ResourceLocation;\nimport net.minecraft.server.level.ServerLevel;\nimport net.minecraft.util.RandomSource;\nimport net.minecraft.world.InteractionResult;\nimport net.minecraft.world.ItemInteractionResult;\nimport net.minecraft.world.entity.Entity;\nimport net.minecraft.world.entity.LivingEntity;\nimport net.minecraft.world.entity.player.Player;\nimport net.minecraft.world.item.ItemStack;\nimport net.minecraft.world.item.context.BlockPlaceContext;\nimport net.minecraft.world.level.BlockGetter;\nimport net.minecraft.world.level.Level;\nimport net.minecraft.world.level.LevelAccessor;\nimport net.minecraft.world.level.LevelReader;\nimport net.minecraft.world.level.block.Block;\nimport net.minecraft.world.level.block.Blocks;\nimport net.minecraft.world.level.block.Mirror;\nimport net.minecraft.world.level.block.Rotation;\nimport net.minecraft.world.level.block.state.BlockBehaviour;\nimport net.minecraft.world.level.block.state.BlockState;\nimport net.minecraft.world.level.block.state.StateDefinition;\nimport net.minecraft.world.level.block.state.properties.Property;\nimport net.minecraft.world.level.material.Fluid;\nimport net.minecraft.world.level.material.FluidState;\nimport net.minecraft.world.level.pathfinder.PathComputationType;\nimport net.minecraft.world.level.storage.loot.LootParams;\nimport net.minecraft.world.phys.BlockHitResult;\nimport net.minecraft.world.phys.shapes.CollisionContext;\nimport net.minecraft.world.phys.shapes.VoxelShape;\n\nimport java.util.ArrayList;\nimport java.util.List;\n\n/** Rusted form retaining the source block's properties, state and behaviour. */\npublic class RustedBlock extends SpreadingBlock {\n    public static final MapCodec<RustedBlock> CODEC = RecordCodecBuilder.mapCodec(instance ->\n            instance.group(ResourceLocation.CODEC.fieldOf(\"source\")\n                    .forGetter(block -> BuiltInRegistries.BLOCK.getKey(block.source)))\n                    .apply(instance, RustedBlock::fromCodec));\n\n    private static final ThreadLocal<Block> DEFINING_SOURCE = new ThreadLocal<>();\n    private final Block source;\n\n    public static RustedBlock create(Block source, BlockBehaviour.Properties properties) {\n        DEFINING_SOURCE.set(source);\n        try {\n            return new RustedBlock(source, properties);\n        } finally {\n            DEFINING_SOURCE.remove();\n        }\n    }\n\n    private static RustedBlock fromCodec(ResourceLocation id) {\n        Block source = BuiltInRegistries.BLOCK.getOptional(id).orElse(Blocks.STONE);\n        BlockBehaviour.Properties properties = BlockBehaviour.Properties.ofFullCopy(source)\n                .randomTicks().noLootTable()\n                .lightLevel(state -> source == Blocks.CRYING_OBSIDIAN ? 10 : 0);\n        return create(source, properties);\n    }\n\n    public RustedBlock(Block source, BlockBehaviour.Properties properties) {\n        super(properties);\n        this.source = source;\n        this.registerDefaultState(copyProperties(this.defaultBlockState(), source.defaultBlockState()));\n    }\n\n    @Override\n    protected MapCodec<? extends Block> codec() {\n        return CODEC;\n    }\n\n    @Override\n    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {\n        super.createBlockStateDefinition(builder);\n        Block defining = DEFINING_SOURCE.get();\n        if (defining != null) {\n            for (Property<?> property : defining.defaultBlockState().getProperties()) {\n                builder.add(property);\n            }\n        }\n    }\n\n    public Block getSource() {\n        return source;\n    }\n\n    public BlockState stateFromSource(BlockState sourceState) {\n        return copyProperties(defaultBlockState(), sourceState);\n    }\n\n    public BlockState stateToSource(BlockState rustedState) {\n        return copyProperties(source.defaultBlockState(), rustedState);\n    }\n\n    private static BlockState sourceEquivalent(BlockState state) {\n        return state.getBlock() instanceof RustedBlock rusted ? rusted.stateToSource(state) : state;\n    }\n\n    private static BlockState copyProperties(BlockState target, BlockState values) {\n        for (Property<?> property : values.getProperties()) {\n            if (target.hasProperty(property)) {\n                target = copyProperty(target, values, property);\n            }\n        }\n        return target;\n    }\n\n    @SuppressWarnings({\"rawtypes\", \"unchecked\"})\n    private static BlockState copyProperty(BlockState target, BlockState values, Property property) {\n        return target.setValue(property, values.getValue(property));\n    }\n\n    private void restoreSourceVariants(Level level, BlockPos origin) {\n        if (level.isClientSide) return;\n        List<BlockPos> positions = new ArrayList<>(7);\n        positions.add(origin);\n        for (Direction direction : Direction.values()) positions.add(origin.relative(direction));\n        for (BlockPos target : positions) {\n            BlockState current = level.getBlockState(target);\n            if (current.getBlock() == source) {\n                level.setBlock(target, stateFromSource(current),\n                        Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE);\n            }\n        }\n    }\n\n    @Override\n    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {\n        return stateToSource(state).getShape(level, pos, context);\n    }\n\n    @Override\n    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {\n        return stateToSource(state).getCollisionShape(level, pos, context);\n    }\n\n    @Override\n    protected VoxelShape getOcclusionShape(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).getOcclusionShape(level, pos);\n    }\n\n    @Override\n    protected VoxelShape getBlockSupportShape(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).getBlockSupportShape(level, pos);\n    }\n\n    @Override\n    protected VoxelShape getInteractionShape(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).getInteractionShape(level, pos);\n    }\n\n    @Override\n    protected VoxelShape getVisualShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {\n        return stateToSource(state).getVisualShape(level, pos, context);\n    }\n\n    @Override\n    protected boolean isPathfindable(BlockState state, PathComputationType type) {\n        return stateToSource(state).isPathfindable(type);\n    }\n\n    @Override\n    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {\n        return stateToSource(state).canSurvive(level, pos);\n    }\n\n    @Override\n    protected boolean canBeReplaced(BlockState state, BlockPlaceContext context) {\n        return stateToSource(state).canBeReplaced(context);\n    }\n\n    @Override\n    protected boolean canBeReplaced(BlockState state, Fluid fluid) {\n        return stateToSource(state).canBeReplaced(fluid);\n    }\n\n    @Override\n    protected FluidState getFluidState(BlockState state) {\n        return stateToSource(state).getFluidState();\n    }\n\n    @Override\n    public BlockState getStateForPlacement(BlockPlaceContext context) {\n        BlockState placed = source.getStateForPlacement(context);\n        return placed == null ? null : stateFromSource(placed);\n    }\n\n    @Override\n    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,\n                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {\n        BlockState updated = stateToSource(state).updateShape(\n                direction, sourceEquivalent(neighborState), level, pos, neighborPos);\n        return stateFromSource(updated);\n    }\n\n    @Override\n    protected BlockState rotate(BlockState state, Rotation rotation) {\n        return stateFromSource(stateToSource(state).rotate(rotation));\n    }\n\n    @Override\n    protected BlockState mirror(BlockState state, Mirror mirror) {\n        return stateFromSource(stateToSource(state).mirror(mirror));\n    }\n\n    @Override\n    protected net.minecraft.world.level.block.RenderShape getRenderShape(BlockState state) {\n        return stateToSource(state).getRenderShape();\n    }\n\n    @Override\n    protected boolean propagatesSkylightDown(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).propagatesSkylightDown(level, pos);\n    }\n\n    @Override\n    protected boolean useShapeForLightOcclusion(BlockState state) {\n        return stateToSource(state).useShapeForLightOcclusion();\n    }\n\n    @Override\n    protected float getShadeBrightness(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).getShadeBrightness(level, pos);\n    }\n\n    @Override\n    protected boolean isSuffocating(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).isSuffocating(level, pos);\n    }\n\n    @Override\n    protected boolean isViewBlocking(BlockState state, BlockGetter level, BlockPos pos) {\n        return stateToSource(state).isViewBlocking(level, pos);\n    }\n\n    @Override\n    protected boolean isValidSpawn(BlockState state, BlockGetter level, BlockPos pos, net.minecraft.world.entity.EntityType<?> entityType) {\n        return stateToSource(state).isValidSpawn(level, pos, entityType);\n    }\n\n    @Override\n    protected boolean isSignalSource(BlockState state) {\n        return stateToSource(state).isSignalSource();\n    }\n\n    @Override\n    protected int getSignal(BlockState state, BlockGetter level, BlockPos pos, Direction direction) {\n        return stateToSource(state).getSignal(level, pos, direction);\n    }\n\n    @Override\n    protected int getDirectSignal(BlockState state, BlockGetter level, BlockPos pos, Direction direction) {\n        return stateToSource(state).getDirectSignal(level, pos, direction);\n    }\n\n    @Override\n    protected boolean hasAnalogOutputSignal(BlockState state) {\n        return stateToSource(state).hasAnalogOutputSignal();\n    }\n\n    @Override\n    protected int getAnalogOutputSignal(BlockState state, Level level, BlockPos pos) {\n        return stateToSource(state).getAnalogOutputSignal(level, pos);\n    }\n\n    @Override\n    protected net.minecraft.world.MenuProvider getMenuProvider(BlockState state, Level level, BlockPos pos) {\n        return stateToSource(state).getMenuProvider(level, pos);\n    }\n\n    @Override\n    protected InteractionResult useWithoutItem(BlockState state, Level level, BlockPos pos,\n                                               Player player, BlockHitResult hit) {\n        InteractionResult result = stateToSource(state).useWithoutItem(level, player, hit);\n        restoreSourceVariants(level, pos);\n        return result;\n    }\n\n    @Override\n    protected ItemInteractionResult useItemOn(ItemStack stack, BlockState state, Level level,\n                                               BlockPos pos, Player player,\n                                               net.minecraft.world.InteractionHand hand, BlockHitResult hit) {\n        ItemInteractionResult result = stateToSource(state).useItemOn(stack, level, player, hand, hit);\n        restoreSourceVariants(level, pos);\n        return result;\n    }\n\n    @Override\n    protected void attack(BlockState state, Level level, BlockPos pos, Player player) {\n        stateToSource(state).attack(level, pos, player);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    protected void entityInside(BlockState state, Level level, BlockPos pos, Entity entity) {\n        stateToSource(state).entityInside(level, pos, entity);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    public void stepOn(Level level, BlockPos pos, BlockState state, Entity entity) {\n        source.stepOn(level, pos, stateToSource(state), entity);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    public void fallOn(Level level, BlockState state, BlockPos pos, Entity entity, float fallDistance) {\n        source.fallOn(level, stateToSource(state), pos, entity, fallDistance);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    public void updateEntityAfterFallOn(BlockGetter level, Entity entity) {\n        source.updateEntityAfterFallOn(level, entity);\n    }\n\n    @Override\n    public void setPlacedBy(Level level, BlockPos pos, BlockState state, LivingEntity placer, ItemStack stack) {\n        source.setPlacedBy(level, pos, stateToSource(state), placer, stack);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    public void handlePrecipitation(BlockState state, Level level, BlockPos pos,\n                                    net.minecraft.world.level.biome.Biome.Precipitation precipitation) {\n        source.handlePrecipitation(stateToSource(state), level, pos, precipitation);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    protected void onPlace(BlockState state, Level level, BlockPos pos, BlockState oldState, boolean movedByPiston) {\n        super.onPlace(state, level, pos, oldState, movedByPiston);\n        BlockState oldSource = oldState.getBlock() instanceof RustedBlock oldRusted\n                ? oldRusted.stateToSource(oldState) : oldState;\n        stateToSource(state).onPlace(level, pos, oldSource, movedByPiston);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    protected void onRemove(BlockState state, Level level, BlockPos pos, BlockState newState, boolean movedByPiston) {\n        super.onRemove(state, level, pos, newState, movedByPiston);\n        BlockState newSource = newState.getBlock() instanceof RustedBlock newRusted\n                ? newRusted.stateToSource(newState) : newState;\n        stateToSource(state).onRemove(level, pos, newSource, movedByPiston);\n    }\n\n    @Override\n    protected void neighborChanged(BlockState state, Level level, BlockPos pos, Block neighborBlock,\n                                   BlockPos neighborPos, boolean movedByPiston) {\n        super.neighborChanged(state, level, pos, neighborBlock, neighborPos, movedByPiston);\n        stateToSource(state).handleNeighborChanged(level, pos, neighborBlock, neighborPos, movedByPiston);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    protected void onProjectileHit(Level level, BlockState state, BlockHitResult hit,\n                                   net.minecraft.world.entity.projectile.Projectile projectile) {\n        stateToSource(state).onProjectileHit(level, hit.getBlockPos(), hit, projectile);\n        restoreSourceVariants(level, hit.getBlockPos());\n    }\n\n    @Override\n    public void wasExploded(Level level, BlockPos pos, net.minecraft.world.level.Explosion explosion) {\n        source.wasExploded(level, pos, explosion);\n        restoreSourceVariants(level, pos);\n    }\n\n    @Override\n    public BlockState playerWillDestroy(Level level, BlockPos pos, BlockState state, Player player) {\n        source.playerWillDestroy(level, pos, stateToSource(state), player);\n        restoreSourceVariants(level, pos);\n        return state;\n    }\n\n    @Override\n    protected List<ItemStack> getDrops(BlockState state, LootParams.Builder builder) {\n        return List.of(new ItemStack(this));\n    }\n\n    @Override\n    public ItemStack getCloneItemStack(LevelReader level, BlockPos pos, BlockState state) {\n        return new ItemStack(this);\n    }\n\n    @Override\n    protected boolean skipRendering(BlockState state, BlockState neighbor, Direction direction) {\n        return stateToSource(state).skipRendering(sourceEquivalent(neighbor), direction)\n                || super.skipRendering(state, neighbor, direction);\n    }\n\n    @Override\n    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {\n        if (com.corrosion.corrosion.ScaffoldTracker.isScaffold(level, pos)) return;\n        if (!level.getBlockTicks().hasScheduledTick(pos, this)) {\n            level.scheduleTick(pos, this, Corrosion.rustedStageDelay(level, pos, random));\n        }\n    }\n\n    @Override\n    protected void afterSpread(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {\n        if (com.corrosion.corrosion.ScaffoldTracker.isScaffold(level, pos)) return;\n        float chance = Corrosion.RUSTED_DECAY_CHANCE;\n        if (random.nextFloat() < chance) {\n            Corrosion.decayRusted(level, pos, source);\n        } else {\n            level.scheduleTick(pos, this, Corrosion.rustedStageDelay(level, pos, random));\n        }\n    }\n\n    @Override\n    protected boolean isWaterlogged(BlockState state) {\n        FluidState fluid = stateToSource(state).getFluidState();\n        return !fluid.isEmpty() && fluid.is(net.minecraft.tags.FluidTags.WATER);\n    }\n}\n", encoding="utf-8")

# Do not turn a source block's deliberate replacement (for example a
# self-removing plant) back into the same rusted block.
replace_once(
    "main/java/com/corrosion/block/RustedBlock.java",
    "return placed == null ? null : stateFromSource(placed);",
    "return placed == null ? null : (placed.getBlock() == source ? stateFromSource(placed) : placed);",
)
replace_once(
    "main/java/com/corrosion/block/RustedBlock.java",
    "return stateFromSource(updated);",
    "return updated.getBlock() == source ? stateFromSource(updated) : updated;",
)

# Snapshot the source registry before registering new rusted blocks; adding
# registry entries while iterating BuiltInRegistries.BLOCK mutates the registry.
# Only discover third-party blocks here: vanilla sources are already covered by
# the maintained rusted_blocks.json list.
replace_once(
    "main/java/com/corrosion/registry/ModRegistry.java",
    """                for (Block source : BuiltInRegistries.BLOCK) {
                    ResourceLocation sourceId = BuiltInRegistries.BLOCK.getKey(source);
                    if (sourceId == null || sourceId.getNamespace().equals("corrosion")
                            || RUSTED_BY_SOURCE.containsKey(source)""",
    """                List<Block> candidateSources = new ArrayList<>();
                BuiltInRegistries.BLOCK.forEach(candidateSources::add);
                for (Block source : candidateSources) {
                    ResourceLocation sourceId = BuiltInRegistries.BLOCK.getKey(source);
                    if (sourceId == null || sourceId.getNamespace().equals("corrosion")
                            || sourceId.getNamespace().equals("minecraft")
                            || RUSTED_BY_SOURCE.containsKey(source)""",
)

# Align source callbacks with the NeoForge/Minecraft 1.21.1 signatures.
# The three spawn/occlusion predicates are copied by Properties.ofFullCopy and
# are not overridable Block methods in this target version.
replace_once(
    "main/java/com/corrosion/block/RustedBlock.java",
    """    @Override
    protected boolean isSuffocating(BlockState state, BlockGetter level, BlockPos pos) {
        return stateToSource(state).isSuffocating(level, pos);
    }

    @Override
    protected boolean isViewBlocking(BlockState state, BlockGetter level, BlockPos pos) {
        return stateToSource(state).isViewBlocking(level, pos);
    }

    @Override
    protected boolean isValidSpawn(BlockState state, BlockGetter level, BlockPos pos, net.minecraft.world.entity.EntityType<?> entityType) {
        return stateToSource(state).isValidSpawn(level, pos, entityType);
    }

""",
    "",
)
replace_once(
    "main/java/com/corrosion/block/RustedBlock.java",
    "stateToSource(state).onProjectileHit(level, hit.getBlockPos(), hit, projectile);",
    "stateToSource(state).onProjectileHit(level, stateToSource(state), hit, projectile);",
)

# The runtime map drives all models. These JSON parents remove the 1,043
# missing rusted item-model warnings in installations using the bundled list.
rusted_entries = json.loads((root / "main/resources/assets/corrosion/rusted_blocks.json").read_text(encoding="utf-8"))
item_model_dir = root / "main/resources/assets/corrosion/models/item"
item_model_dir.mkdir(parents=True, exist_ok=True)
for variant_id in rusted_entries:
    (item_model_dir / (variant_id + ".json")).write_text(
        json.dumps({"parent": "corrosion:block/" + variant_id}, indent=2) + "\n",
        encoding="utf-8",
    )

model_dir = root / "main/java/com/corrosion/client/model"
model_dir.mkdir(parents=True, exist_ok=True)
(model_dir / "RustedBakedModel.java").write_text("package com.corrosion.client.model;\n\nimport com.corrosion.block.RustedBlock;\nimport net.minecraft.client.renderer.RenderType;\nimport net.minecraft.client.renderer.block.model.BakedQuad;\nimport net.minecraft.client.renderer.block.model.ItemTransforms;\nimport net.minecraft.client.renderer.block.model.ItemOverrides;\nimport net.minecraft.client.renderer.texture.TextureAtlasSprite;\nimport net.minecraft.client.resources.model.BakedModel;\nimport net.minecraft.core.BlockPos;\nimport net.minecraft.core.Direction;\nimport net.minecraft.util.RandomSource;\nimport net.minecraft.world.level.BlockAndTintGetter;\nimport net.minecraft.world.level.block.state.BlockState;\nimport net.minecraft.world.item.ItemDisplayContext;\nimport net.minecraft.world.item.ItemStack;\nimport net.neoforged.neoforge.client.extensions.IBakedModelExtension;\nimport net.neoforged.neoforge.client.model.data.ModelData;\nimport net.neoforged.neoforge.common.util.TriState;\nimport com.mojang.blaze3d.vertex.PoseStack;\n\nimport java.util.ArrayList;\nimport java.util.List;\n\npublic final class RustedBakedModel implements BakedModel {\n    private static final int VERTEX_STRIDE = 8;\n    private static final int UV_OFFSET = 4;\n    private final BakedModel original;\n    private final RustedBlock rustedBlock;\n    private final TextureAtlasSprite rustSprite;\n\n    public RustedBakedModel(BakedModel original, RustedBlock rustedBlock, TextureAtlasSprite rustSprite) {\n        this.original = original;\n        this.rustedBlock = rustedBlock;\n        this.rustSprite = rustSprite;\n    }\n\n    private BlockState sourceState(BlockState state) {\n        return state != null && rustedBlock != null ? rustedBlock.stateToSource(state) : state;\n    }\n\n    private List<BakedQuad> overlay(List<BakedQuad> baseQuads) {\n        if (rustSprite == null || baseQuads.isEmpty()) return baseQuads;\n        List<BakedQuad> result = new ArrayList<>(baseQuads.size() * 2);\n        result.addAll(baseQuads);\n        for (BakedQuad quad : baseQuads) {\n            TextureAtlasSprite sourceSprite = quad.getSprite();\n            if (sourceSprite == null) continue;\n            int[] vertices = quad.getVertices().clone();\n            float sourceU = sourceSprite.getU0();\n            float sourceV = sourceSprite.getV0();\n            float sourceURange = sourceSprite.getU1() - sourceU;\n            float sourceVRange = sourceSprite.getV1() - sourceV;\n            Direction face = quad.getDirection();\n            float nx = face.getStepX() * 0.0005F;\n            float ny = face.getStepY() * 0.0005F;\n            float nz = face.getStepZ() * 0.0005F;\n            for (int vertex = 0; vertex < 4; vertex++) {\n                int offset = vertex * VERTEX_STRIDE;\n                float x = Float.intBitsToFloat(vertices[offset]);\n                float y = Float.intBitsToFloat(vertices[offset + 1]);\n                float z = Float.intBitsToFloat(vertices[offset + 2]);\n                vertices[offset] = Float.floatToRawIntBits(x + nx);\n                vertices[offset + 1] = Float.floatToRawIntBits(y + ny);\n                vertices[offset + 2] = Float.floatToRawIntBits(z + nz);\n                vertices[offset + 3] = -1;\n                float oldU = Float.intBitsToFloat(vertices[offset + UV_OFFSET]);\n                float oldV = Float.intBitsToFloat(vertices[offset + UV_OFFSET + 1]);\n                float localU = sourceURange == 0 ? 0 : (oldU - sourceU) / sourceURange * 16.0F;\n                float localV = sourceVRange == 0 ? 0 : (oldV - sourceV) / sourceVRange * 16.0F;\n                localU = Math.max(0.0F, Math.min(16.0F, localU));\n                localV = Math.max(0.0F, Math.min(16.0F, localV));\n                vertices[offset + UV_OFFSET] = Float.floatToRawIntBits(rustSprite.getU(localU));\n                vertices[offset + UV_OFFSET + 1] = Float.floatToRawIntBits(rustSprite.getV(localV));\n            }\n            result.add(new BakedQuad(vertices, -1, face, rustSprite, false, quad.hasAmbientOcclusion()));\n        }\n        return result;\n    }\n\n    @Override\n    public List<BakedQuad> getQuads(BlockState state, Direction direction, RandomSource random) {\n        return overlay(original.getQuads(sourceState(state), direction, random));\n    }\n\n    @Override\n    public List<BakedQuad> getQuads(BlockState state, Direction direction, RandomSource random,\n                                    ModelData modelData, RenderType renderType) {\n        List<BakedQuad> quads = ((IBakedModelExtension) original)\n                .getQuads(sourceState(state), direction, random, modelData, renderType);\n        return overlay(quads);\n    }\n\n    @Override public boolean useAmbientOcclusion() { return original.useAmbientOcclusion(); }\n    @Override public boolean isGui3d() { return original.isGui3d(); }\n    @Override public boolean usesBlockLight() { return original.usesBlockLight(); }\n    @Override public boolean isCustomRenderer() { return original.isCustomRenderer(); }\n    @Override public TextureAtlasSprite getParticleIcon() { return rustSprite != null ? rustSprite : original.getParticleIcon(); }\n    @Override public ItemTransforms getTransforms() { return original.getTransforms(); }\n    @Override public ItemOverrides getOverrides() { return original.getOverrides(); }\n\n    @Override\n    public List<RenderType> getRenderTypes(ItemStack stack, boolean fabulous) {\n        return ((IBakedModelExtension) original).getRenderTypes(stack, fabulous);\n    }\n\n    @Override\n    public List<BakedModel> getRenderPasses(ItemStack stack, boolean fabulous) {\n        List<BakedModel> passes = ((IBakedModelExtension) original).getRenderPasses(stack, fabulous);\n        if (passes == null || passes.isEmpty()) return List.of(this);\n        return passes.stream().map(model -> (BakedModel) new RustedBakedModel(model, rustedBlock, rustSprite)).toList();\n    }\n\n    @Override\n    public net.neoforged.neoforge.client.ChunkRenderTypeSet getRenderTypes(\n            BlockState state, RandomSource random, ModelData data) {\n        return ((IBakedModelExtension) original).getRenderTypes(sourceState(state), random, data);\n    }\n\n    @Override\n    public ModelData getModelData(BlockAndTintGetter level, BlockPos pos, BlockState state, ModelData modelData) {\n        return ((IBakedModelExtension) original).getModelData(level, pos, sourceState(state), modelData);\n    }\n\n    @Override\n    public TriState useAmbientOcclusion(BlockState state, ModelData data, RenderType renderType) {\n        return ((IBakedModelExtension) original).useAmbientOcclusion(sourceState(state), data, renderType);\n    }\n\n    @Override\n    public TextureAtlasSprite getParticleIcon(ModelData data) {\n        return rustSprite != null ? rustSprite : ((IBakedModelExtension) original).getParticleIcon(data);\n    }\n\n    @Override\n    public BakedModel applyTransform(ItemDisplayContext context, PoseStack poseStack, boolean leftHand) {\n        BakedModel transformed = ((IBakedModelExtension) original).applyTransform(context, poseStack, leftHand);\n        return transformed == original ? this : new RustedBakedModel(transformed, rustedBlock, rustSprite);\n    }\n}\n", encoding="utf-8")
(root / "main/java/com/corrosion/client/RustedModelHooks.java").write_text("package com.corrosion.client;\n\nimport com.corrosion.block.RustedBlock;\nimport com.corrosion.client.model.RustedBakedModel;\nimport com.corrosion.registry.ModRegistry;\nimport net.minecraft.client.renderer.block.BlockModelShaper;\nimport net.minecraft.client.renderer.texture.TextureAtlas;\nimport net.minecraft.client.renderer.texture.TextureAtlasSprite;\nimport net.minecraft.client.resources.model.BakedModel;\nimport net.minecraft.client.resources.model.Material;\nimport net.minecraft.client.resources.model.ModelResourceLocation;\nimport net.minecraft.core.registries.BuiltInRegistries;\nimport net.minecraft.resources.ResourceLocation;\nimport net.minecraft.world.level.block.Block;\nimport net.minecraft.world.level.block.state.BlockState;\nimport net.neoforged.api.distmarker.Dist;\nimport net.neoforged.bus.api.SubscribeEvent;\nimport net.neoforged.fml.common.EventBusSubscriber;\nimport net.neoforged.neoforge.client.event.ModelEvent;\n\nimport java.util.Map;\n\n@EventBusSubscriber(modid = \"corrosion\", bus = EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)\npublic final class RustedModelHooks {\n    private RustedModelHooks() {\n    }\n\n    @SubscribeEvent\n    public static void onModifyBakingResult(ModelEvent.ModifyBakingResult event) {\n        Map<ModelResourceLocation, BakedModel> models = event.getModels();\n        TextureAtlasSprite rustSprite = event.getTextureGetter().apply(\n                new Material(TextureAtlas.LOCATION_BLOCKS,\n                        ResourceLocation.fromNamespaceAndPath(\"corrosion\", \"block/rust_shell\")));\n\n        for (Map.Entry<Block, Block> entry : ModRegistry.RUSTED_BY_SOURCE.entrySet()) {\n            if (!(entry.getValue() instanceof RustedBlock rusted)) continue;\n            Block source = entry.getKey();\n\n            for (BlockState sourceState : source.getStateDefinition().getPossibleStates()) {\n                ModelResourceLocation sourceLocation = BlockModelShaper.stateToModelLocation(sourceState);\n                BakedModel sourceModel = models.get(sourceLocation);\n                if (sourceModel == null) continue;\n                BlockState rustedState = rusted.stateFromSource(sourceState);\n                ModelResourceLocation rustedLocation = BlockModelShaper.stateToModelLocation(rustedState);\n                models.put(rustedLocation, new RustedBakedModel(sourceModel, rusted, rustSprite));\n            }\n\n            ResourceLocation sourceItemId = BuiltInRegistries.ITEM.getKey(source.asItem());\n            BakedModel sourceItemModel = sourceItemId == null ? null\n                    : models.get(ModelResourceLocation.inventory(sourceItemId));\n            if (sourceItemModel == null) {\n                sourceItemModel = models.get(BlockModelShaper.stateToModelLocation(source.defaultBlockState()));\n            }\n            ResourceLocation rustedId = BuiltInRegistries.BLOCK.getKey(rusted);\n            if (sourceItemModel != null && rustedId != null) {\n                models.put(ModelResourceLocation.inventory(rustedId),\n                        new RustedBakedModel(sourceItemModel, rusted, rustSprite));\n            }\n        }\n    }\n}\n", encoding="utf-8")

print(f"Rusted particle alias, {len(rusted_entries)} item models, dynamic variants and source-behaviour delegation applied.")

# 16) Preserve source block entities (including their original implementation and ticker).
(root / "main/java/com/corrosion/block/RustedEntityBlock.java").write_text("package com.corrosion.block;\n\nimport net.minecraft.core.BlockPos;\nimport net.minecraft.world.level.Level;\nimport net.minecraft.world.level.block.EntityBlock;\nimport net.minecraft.world.level.block.state.BlockState;\nimport net.minecraft.world.level.block.state.BlockBehaviour;\nimport net.minecraft.world.level.block.entity.BlockEntity;\nimport net.minecraft.world.level.block.entity.BlockEntityTicker;\nimport net.minecraft.world.level.block.entity.BlockEntityType;\n\nimport javax.annotation.Nullable;\n\n/** Rusted wrapper retaining the source block's BlockEntity class and ticker. */\npublic final class RustedEntityBlock extends RustedBlock implements EntityBlock {\n    private final EntityBlock sourceEntityBlock;\n\n    public RustedEntityBlock(net.minecraft.world.level.block.Block source, BlockBehaviour.Properties properties) {\n        super(source, properties);\n        if (!(source instanceof EntityBlock entityBlock)) {\n            throw new IllegalArgumentException(\"RustedEntityBlock requires an EntityBlock source: \" + source);\n        }\n        this.sourceEntityBlock = entityBlock;\n    }\n\n    @Override\n    @Nullable\n    public BlockEntity newBlockEntity(BlockPos pos, BlockState state) {\n        return sourceEntityBlock.newBlockEntity(pos, stateToSource(state));\n    }\n\n    @Override\n    @Nullable\n    public <T extends BlockEntity> BlockEntityTicker<T> getTicker(\n            Level level, BlockState state, BlockEntityType<T> type) {\n        BlockEntityTicker<T> sourceTicker = sourceEntityBlock.getTicker(level, stateToSource(state), type);\n        if (sourceTicker == null) {\n            return null;\n        }\n        return (tickLevel, pos, rustedState, blockEntity) ->\n                sourceTicker.tick(tickLevel, pos, stateToSource(rustedState), blockEntity);\n    }\n}\n", encoding="utf-8")
replace_once("main/java/com/corrosion/block/RustedBlock.java", "            return new RustedBlock(source, properties);", "            return source instanceof net.minecraft.world.level.block.EntityBlock\n                    ? new RustedEntityBlock(source, properties)\n                    : new RustedBlock(source, properties);")
replace_once("main/java/com/corrosion/registry/ModRegistry.java", "                    if (source == null || source.defaultBlockState().isAir()\n                            || source.defaultDestroyTime() < 0.0f\n                            || source instanceof net.minecraft.world.level.block.EntityBlock\n                            || source instanceof net.minecraft.world.level.block.LiquidBlock) continue;", "                    if (source == null || source.defaultBlockState().isAir()\n                            || source.defaultDestroyTime() < 0.0f\n                            || source instanceof net.minecraft.world.level.block.LiquidBlock) continue;")
replace_once("main/java/com/corrosion/registry/ModRegistry.java", "                            || source.defaultBlockState().isAir()\n                            || source.defaultDestroyTime() < 0.0f\n                            || source instanceof net.minecraft.world.level.block.EntityBlock\n                            || source instanceof net.minecraft.world.level.block.LiquidBlock) {", "                            || source.defaultBlockState().isAir()\n                            || source.defaultDestroyTime() < 0.0f\n                            || source instanceof net.minecraft.world.level.block.LiquidBlock) {")
registry_item_path = root / "main/java/com/corrosion/registry/ModRegistry.java"
registry_item_text = registry_item_path.read_text(encoding="utf-8")
registry_item_text = registry_item_text.replace("                    if (rustedEntry.getKey() instanceof net.minecraft.world.level.block.EntityBlock) continue;\n", "")
registry_item_path.write_text(registry_item_text, encoding="utf-8")

const_registry_method = "\n    public static void registerRustedBlockEntityTypes(\n            net.neoforged.neoforge.event.BlockEntityTypeAddBlocksEvent event) {\n        for (net.minecraft.world.level.block.entity.BlockEntityType<?> type\n                : BuiltInRegistries.BLOCK_ENTITY_TYPE) {\n            List<Block> rustedForType = new ArrayList<>();\n            for (Map.Entry<Block, Block> entry : RUSTED_BY_SOURCE.entrySet()) {\n                if (entry.getKey() instanceof net.minecraft.world.level.block.EntityBlock\n                        && type.isValid(entry.getKey().defaultBlockState())) {\n                    rustedForType.add(entry.getValue());\n                }\n            }\n            if (rustedForType.isEmpty()) {\n                continue;\n            }\n            Block[] additions = rustedForType.toArray(Block[]::new);\n            try {\n                event.modify(type, additions);\n            } catch (IllegalArgumentException incompatibleWrapperHierarchy) {\n                // The safe event checks the source blocks' common Java superclass.\n                // A generic wrapper cannot extend every mod's concrete block class,\n                // so NeoForge's own accessor extends the same BE type's valid-block set.\n                java.util.Set<Block> validBlocks = new java.util.HashSet<>(type.getValidBlocks());\n                validBlocks.addAll(rustedForType);\n                ((net.neoforged.neoforge.mixins.BlockEntityTypeAccessor) (Object) type)\n                        .neoforge$setValidBlocks(validBlocks);\n            }\n        }\n    }\n"
replace_once("main/java/com/corrosion/registry/ModRegistry.java", "    private record RustedEntry(String id, String source, String name) {", const_registry_method + "\n    private record RustedEntry(String id, String source, String name) {")
replace_once("main/java/com/corrosion/CorrosionMod.java", "        modBus.addListener(this::onRegisterBlocks);", "        modBus.addListener(this::onRegisterBlocks);\n        modBus.addListener((net.neoforged.neoforge.event.BlockEntityTypeAddBlocksEvent event) ->\n                ModRegistry.registerRustedBlockEntityTypes(event));")

const_migration_method = "\n    /**\n     * Replaces a source with its rusted variant while preserving its full\n     * BlockEntity serialization and a direct snapshot of any Container slots.\n     * If the rusted BE cannot be created or loaded, restore the original block.\n     */\n    private static boolean setRustedPreservingBlockEntity(\n            ServerLevel level, BlockPos pos, BlockState sourceState, RustedBlock rusted) {\n        net.minecraft.world.level.block.entity.BlockEntity before = level.getBlockEntity(pos);\n        net.minecraft.nbt.CompoundTag saved = before == null\n                ? null : before.saveWithFullMetadata(level.registryAccess());\n        List<net.minecraft.world.item.ItemStack> inventory = new ArrayList<>();\n        if (before instanceof net.minecraft.world.Container container) {\n            for (int slot = 0; slot < container.getContainerSize(); slot++) {\n                inventory.add(container.getItem(slot).copy());\n            }\n        }\n\n        BlockState rustedState = rusted.stateFromSource(sourceState);\n        if (!level.setBlock(pos, rustedState, Block.UPDATE_ALL)) {\n            return false;\n        }\n        if (before == null) {\n            return true;\n        }\n\n        net.minecraft.world.level.block.entity.BlockEntity after = level.getBlockEntity(pos);\n        try {\n            if (after == null || !after.getType().isValid(rustedState)) {\n                throw new IllegalStateException(\"Rusted block entity type is not valid for \" + rustedState);\n            }\n            after.loadWithComponents(saved, level.registryAccess());\n            if (after instanceof net.minecraft.world.Container container) {\n                int slots = Math.min(container.getContainerSize(), inventory.size());\n                for (int slot = 0; slot < slots; slot++) {\n                    container.setItem(slot, inventory.get(slot).copy());\n                }\n            }\n            after.setChanged();\n            return true;\n        } catch (RuntimeException migrationFailure) {\n            // Never destroy a modded inventory because its block entity was not\n            // accepted. Fall back to the exact original state and serialized data.\n            level.setBlock(pos, sourceState, Block.UPDATE_ALL);\n            net.minecraft.world.level.block.entity.BlockEntity restored = level.getBlockEntity(pos);\n            if (restored != null) {\n                try {\n                    restored.loadWithComponents(saved, level.registryAccess());\n                    if (restored instanceof net.minecraft.world.Container container) {\n                        int slots = Math.min(container.getContainerSize(), inventory.size());\n                        for (int slot = 0; slot < slots; slot++) {\n                            container.setItem(slot, inventory.get(slot).copy());\n                        }\n                    }\n                    restored.setChanged();\n                } catch (RuntimeException ignored) {\n                    // The original block has been restored; its own save/load\n                    // implementation remains responsible for subsequent saves.\n                }\n            }\n            return false;\n        }\n    }\n"
replace_once("main/java/com/corrosion/corrosion/Corrosion.java", "    // ------------------------------------------------------------------ infection", const_migration_method + "\n    // ------------------------------------------------------------------ infection")
replace_once("main/java/com/corrosion/corrosion/Corrosion.java", "                level.setBlock(pos, ((RustedBlock) rustedMetal).stateFromSource(state), Block.UPDATE_ALL);", "                if (!setRustedPreservingBlockEntity(level, pos, state, (RustedBlock) rustedMetal)) return false;")
replace_once("main/java/com/corrosion/corrosion/Corrosion.java", "            level.setBlock(pos, ((RustedBlock) rusted).stateFromSource(state), Block.UPDATE_ALL);", "            if (!setRustedPreservingBlockEntity(level, pos, state, (RustedBlock) rusted)) return false;")

replace_once("main/java/com/corrosion/block/RustedEntityBlock.java", "import javax.annotation.Nullable;\n", "")
replace_once("main/java/com/corrosion/block/RustedEntityBlock.java", "    @Override\n    @Nullable\n    public BlockEntity newBlockEntity", "    @Override\n    public BlockEntity newBlockEntity")
replace_once("main/java/com/corrosion/block/RustedEntityBlock.java", "    @Override\n    @Nullable\n    public <T extends BlockEntity> BlockEntityTicker<T> getTicker", "    @Override\n    public <T extends BlockEntity> BlockEntityTicker<T> getTicker")
replace_once("main/java/com/corrosion/block/RustedEntityBlock.java", "        return (tickLevel, pos, rustedState, blockEntity) ->\n                sourceTicker.tick(tickLevel, pos, stateToSource(rustedState), blockEntity);", "        return (tickLevel, pos, rustedState, blockEntity) -> {\n            BlockState sourceState = stateToSource(rustedState);\n            blockEntity.setBlockState(sourceState);\n            sourceTicker.tick(tickLevel, pos, sourceState, blockEntity);\n        };")


# 17) Clip rust pixels to pixels present in the source texture. The source
# alpha mask is projected through each baked quad's UV-to-position mapping,
# so cutout textures and partial/non-cube models keep their original silhouette.
rusted_model_source = r"""package com.corrosion.client.model;

import com.corrosion.block.RustedBlock;
import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.block.model.ItemTransforms;
import net.minecraft.client.renderer.block.model.ItemOverrides;
import net.minecraft.client.renderer.texture.TextureAtlasSprite;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.state.BlockState;
import net.neoforged.neoforge.client.extensions.IBakedModelExtension;
import net.neoforged.neoforge.client.model.data.ModelData;
import net.neoforged.neoforge.common.util.TriState;

import java.util.ArrayList;
import java.util.List;

public final class RustedBakedModel implements BakedModel {
    private static final int VERTEX_STRIDE = 8;
    private static final int UV_OFFSET = 4;
    private final BakedModel original;
    private final RustedBlock rustedBlock;
    private final TextureAtlasSprite rustSprite;

    public RustedBakedModel(BakedModel original, RustedBlock rustedBlock, TextureAtlasSprite rustSprite) {
        this.original = original;
        this.rustedBlock = rustedBlock;
        this.rustSprite = rustSprite;
    }

    private BlockState sourceState(BlockState state) {
        return state != null && rustedBlock != null ? rustedBlock.stateToSource(state) : state;
    }

    private List<BakedQuad> overlay(List<BakedQuad> baseQuads) {
        if (rustSprite == null || baseQuads.isEmpty()) return baseQuads;
        List<BakedQuad> result = new ArrayList<>(baseQuads.size() * 8);
        result.addAll(baseQuads);
        for (BakedQuad quad : baseQuads) {
            TextureAtlasSprite sourceSprite = quad.getSprite();
            if (sourceSprite != null) {
                result.addAll(createClippedOverlay(quad, sourceSprite));
            }
        }
        return result;
    }

    /**
     * Emits one small overlay quad for each rust texel that overlaps a
     * non-transparent source texel. This is an alpha-mask intersection, not
     * a full-face overlay, so transparent texture pixels remain untouched.
     */
    private List<BakedQuad> createClippedOverlay(BakedQuad sourceQuad, TextureAtlasSprite sourceSprite) {
        int sourceWidth = sourceSprite.contents().width();
        int sourceHeight = sourceSprite.contents().height();
        int rustWidth = rustSprite.contents().width();
        int rustHeight = rustSprite.contents().height();
        if (sourceWidth <= 0 || sourceHeight <= 0 || rustWidth <= 0 || rustHeight <= 0) {
            return List.of();
        }

        int[] sourceVertices = sourceQuad.getVertices();
        float[] sourceU = new float[4];
        float[] sourceV = new float[4];
        float sourceURange = sourceSprite.getU1() - sourceSprite.getU0();
        float sourceVRange = sourceSprite.getV1() - sourceSprite.getV0();
        if (sourceURange == 0.0F || sourceVRange == 0.0F) return List.of();

        float minU = Float.POSITIVE_INFINITY;
        float minV = Float.POSITIVE_INFINITY;
        float maxU = Float.NEGATIVE_INFINITY;
        float maxV = Float.NEGATIVE_INFINITY;
        for (int vertex = 0; vertex < 4; vertex++) {
            int offset = vertex * VERTEX_STRIDE;
            float atlasU = Float.intBitsToFloat(sourceVertices[offset + UV_OFFSET]);
            float atlasV = Float.intBitsToFloat(sourceVertices[offset + UV_OFFSET + 1]);
            sourceU[vertex] = (atlasU - sourceSprite.getU0()) / sourceURange * sourceWidth;
            sourceV[vertex] = (atlasV - sourceSprite.getV0()) / sourceVRange * sourceHeight;
            minU = Math.min(minU, sourceU[vertex]);
            minV = Math.min(minV, sourceV[vertex]);
            maxU = Math.max(maxU, sourceU[vertex]);
            maxV = Math.max(maxV, sourceV[vertex]);
        }

        minU = Math.max(0.0F, minU);
        minV = Math.max(0.0F, minV);
        maxU = Math.min((float) sourceWidth, maxU);
        maxV = Math.min((float) sourceHeight, maxV);
        if (maxU <= minU || maxV <= minV) return List.of();

        Direction face = sourceQuad.getDirection();
        UvToPosition mapping = UvToPosition.create(sourceVertices, sourceU, sourceV, face);
        if (mapping == null) return List.of();

        List<BakedQuad> overlays = new ArrayList<>();
        for (int rustY = 0; rustY < rustHeight; rustY++) {
            for (int rustX = 0; rustX < rustWidth; rustX++) {
                int rustPixel = rustSprite.getPixelRGBA(0, rustX, rustY);
                int rustAlpha = (rustPixel >>> 24) & 0xFF;
                if (rustAlpha == 0) continue;

                float cellU0 = rustX * (float) sourceWidth / rustWidth;
                float cellU1 = (rustX + 1) * (float) sourceWidth / rustWidth;
                float cellV0 = rustY * (float) sourceHeight / rustHeight;
                float cellV1 = (rustY + 1) * (float) sourceHeight / rustHeight;

                float u0 = Math.max(cellU0, minU);
                float u1 = Math.min(cellU1, maxU);
                float v0 = Math.max(cellV0, minV);
                float v1 = Math.min(cellV1, maxV);
                if (u1 <= u0 || v1 <= v0) continue;

                int sourceAlpha = maximumSourceAlpha(sourceSprite, u0, v0, u1, v1);
                if (sourceAlpha == 0) continue;

                overlays.add(createPixelQuad(
                        sourceQuad, sourceVertices, sourceU, sourceV, mapping,
                        u0, v0, u1, v1, face, sourceAlpha, rustX, rustY));
            }
        }
        return overlays;
    }

    private static int maximumSourceAlpha(
            TextureAtlasSprite sourceSprite, float u0, float v0, float u1, float v1) {
        int width = sourceSprite.contents().width();
        int height = sourceSprite.contents().height();
        int startX = Math.max(0, (int) Math.floor(u0));
        int startY = Math.max(0, (int) Math.floor(v0));
        int endX = Math.min(width, (int) Math.ceil(u1));
        int endY = Math.min(height, (int) Math.ceil(v1));
        int maximumAlpha = 0;

        for (int y = startY; y < endY; y++) {
            for (int x = startX; x < endX; x++) {
                int alpha = (sourceSprite.getPixelRGBA(0, x, y) >>> 24) & 0xFF;
                maximumAlpha = Math.max(maximumAlpha, alpha);
                if (maximumAlpha == 255) return 255;
            }
        }
        return maximumAlpha;
    }

    private BakedQuad createPixelQuad(
            BakedQuad sourceQuad,
            int[] sourceVertices,
            float[] sourceU,
            float[] sourceV,
            UvToPosition mapping,
            float u0,
            float v0,
            float u1,
            float v1,
            Direction face,
            int sourceAlpha,
            int rustX,
            int rustY) {
        float[] cornerU = {u0, u1, u1, u0};
        float[] cornerV = {v0, v0, v1, v1};
        if (mapping.reverseWinding()) {
            float swapU = cornerU[1];
            cornerU[1] = cornerU[3];
            cornerU[3] = swapU;
            float swapV = cornerV[1];
            cornerV[1] = cornerV[3];
            cornerV[3] = swapV;
        }

        int[] vertices = new int[VERTEX_STRIDE * 4];
        float overlayU = rustSprite.getU(rustX + 0.5F);
        float overlayV = rustSprite.getV(rustY + 0.5F);
        for (int vertex = 0; vertex < 4; vertex++) {
            int offset = vertex * VERTEX_STRIDE;
            int nearestSourceVertex = nearestSourceVertex(
                    cornerU[vertex], cornerV[vertex], sourceU, sourceV);
            System.arraycopy(sourceVertices, nearestSourceVertex * VERTEX_STRIDE,
                    vertices, offset, VERTEX_STRIDE);

            mapping.writePosition(vertices, offset, cornerU[vertex], cornerV[vertex], face);
            // The rust sprite supplies its own alpha; vertex alpha clips it to
            // the source pixel's alpha without multiplying the rust alpha twice.
            vertices[offset + 3] = (sourceAlpha << 24) | 0x00FFFFFF;
            // Sample the middle of the rust texel so neighbouring atlas pixels
            // cannot bleed into this pixel-sized overlay patch.
            vertices[offset + UV_OFFSET] = Float.floatToRawIntBits(overlayU);
            vertices[offset + UV_OFFSET + 1] = Float.floatToRawIntBits(overlayV);
        }
        return new BakedQuad(vertices, -1, face, rustSprite, false, sourceQuad.hasAmbientOcclusion());
    }

    private static int nearestSourceVertex(
            float u, float v, float[] sourceU, float[] sourceV) {
        int nearest = 0;
        float nearestDistance = Float.POSITIVE_INFINITY;
        for (int vertex = 0; vertex < 4; vertex++) {
            float du = sourceU[vertex] - u;
            float dv = sourceV[vertex] - v;
            float distance = du * du + dv * dv;
            if (distance < nearestDistance) {
                nearestDistance = distance;
                nearest = vertex;
            }
        }
        return nearest;
    }

    /** Affine UV-to-world mapping; handles UV rotation and mirroring on faces. */
    private static final class UvToPosition {
        private final float originU;
        private final float originV;
        private final float originX;
        private final float originY;
        private final float originZ;
        private final float uAxisX;
        private final float uAxisY;
        private final float uAxisZ;
        private final float vAxisX;
        private final float vAxisY;
        private final float vAxisZ;
        private final boolean reverseWinding;

        private UvToPosition(
                float originU, float originV,
                float originX, float originY, float originZ,
                float uAxisX, float uAxisY, float uAxisZ,
                float vAxisX, float vAxisY, float vAxisZ,
                boolean reverseWinding) {
            this.originU = originU;
            this.originV = originV;
            this.originX = originX;
            this.originY = originY;
            this.originZ = originZ;
            this.uAxisX = uAxisX;
            this.uAxisY = uAxisY;
            this.uAxisZ = uAxisZ;
            this.vAxisX = vAxisX;
            this.vAxisY = vAxisY;
            this.vAxisZ = vAxisZ;
            this.reverseWinding = reverseWinding;
        }

        private static UvToPosition create(
                int[] vertices, float[] u, float[] v, Direction face) {
            int origin = -1;
            int second = -1;
            int third = -1;
            float bestDeterminant = 0.0F;

            for (int i = 0; i < 4; i++) {
                for (int j = i + 1; j < 4; j++) {
                    for (int k = j + 1; k < 4; k++) {
                        float determinant = (u[j] - u[i]) * (v[k] - v[i])
                                - (u[k] - u[i]) * (v[j] - v[i]);
                        if (Math.abs(determinant) > Math.abs(bestDeterminant)) {
                            bestDeterminant = determinant;
                            origin = i;
                            second = j;
                            third = k;
                        }
                    }
                }
            }
            if (origin < 0 || Math.abs(bestDeterminant) < 1.0E-6F) return null;

            float du1 = u[second] - u[origin];
            float dv1 = v[second] - v[origin];
            float du2 = u[third] - u[origin];
            float dv2 = v[third] - v[origin];
            float determinant = du1 * dv2 - du2 * dv1;

            float x0 = Float.intBitsToFloat(vertices[origin * VERTEX_STRIDE]);
            float y0 = Float.intBitsToFloat(vertices[origin * VERTEX_STRIDE + 1]);
            float z0 = Float.intBitsToFloat(vertices[origin * VERTEX_STRIDE + 2]);
            float x1 = Float.intBitsToFloat(vertices[second * VERTEX_STRIDE]);
            float y1 = Float.intBitsToFloat(vertices[second * VERTEX_STRIDE + 1]);
            float z1 = Float.intBitsToFloat(vertices[second * VERTEX_STRIDE + 2]);
            float x2 = Float.intBitsToFloat(vertices[third * VERTEX_STRIDE]);
            float y2 = Float.intBitsToFloat(vertices[third * VERTEX_STRIDE + 1]);
            float z2 = Float.intBitsToFloat(vertices[third * VERTEX_STRIDE + 2]);

            float p1x = x1 - x0;
            float p1y = y1 - y0;
            float p1z = z1 - z0;
            float p2x = x2 - x0;
            float p2y = y2 - y0;
            float p2z = z2 - z0;

            float uAxisX = (p1x * dv2 - p2x * dv1) / determinant;
            float uAxisY = (p1y * dv2 - p2y * dv1) / determinant;
            float uAxisZ = (p1z * dv2 - p2z * dv1) / determinant;
            float vAxisX = (p2x * du1 - p1x * du2) / determinant;
            float vAxisY = (p2y * du1 - p1y * du2) / determinant;
            float vAxisZ = (p2z * du1 - p1z * du2) / determinant;

            float normalX = uAxisY * vAxisZ - uAxisZ * vAxisY;
            float normalY = uAxisZ * vAxisX - uAxisX * vAxisZ;
            float normalZ = uAxisX * vAxisY - uAxisY * vAxisX;
            boolean reverse = normalX * face.getStepX()
                    + normalY * face.getStepY()
                    + normalZ * face.getStepZ() < 0.0F;

            return new UvToPosition(
                    u[origin], v[origin], x0, y0, z0,
                    uAxisX, uAxisY, uAxisZ, vAxisX, vAxisY, vAxisZ, reverse);
        }

        private boolean reverseWinding() {
            return reverseWinding;
        }

        private void writePosition(
                int[] vertices, int offset, float u, float v, Direction face) {
            float deltaU = u - originU;
            float deltaV = v - originV;
            float x = originX + uAxisX * deltaU + vAxisX * deltaV
                    + face.getStepX() * 0.0005F;
            float y = originY + uAxisY * deltaU + vAxisY * deltaV
                    + face.getStepY() * 0.0005F;
            float z = originZ + uAxisZ * deltaU + vAxisZ * deltaV
                    + face.getStepZ() * 0.0005F;
            vertices[offset] = Float.floatToRawIntBits(x);
            vertices[offset + 1] = Float.floatToRawIntBits(y);
            vertices[offset + 2] = Float.floatToRawIntBits(z);
        }
    }

    @Override
    public List<BakedQuad> getQuads(BlockState state, Direction direction, RandomSource random) {
        return overlay(original.getQuads(sourceState(state), direction, random));
    }

    @Override
    public List<BakedQuad> getQuads(BlockState state, Direction direction, RandomSource random,
                                    ModelData modelData, RenderType renderType) {
        List<BakedQuad> quads = ((IBakedModelExtension) original)
                .getQuads(sourceState(state), direction, random, modelData, renderType);
        return overlay(quads);
    }

    @Override public boolean useAmbientOcclusion() { return original.useAmbientOcclusion(); }
    @Override public boolean isGui3d() { return original.isGui3d(); }
    @Override public boolean usesBlockLight() { return original.usesBlockLight(); }
    @Override public boolean isCustomRenderer() { return original.isCustomRenderer(); }
    @Override public TextureAtlasSprite getParticleIcon() { return rustSprite != null ? rustSprite : original.getParticleIcon(); }
    @Override public ItemTransforms getTransforms() { return original.getTransforms(); }
    @Override public ItemOverrides getOverrides() { return original.getOverrides(); }

    @Override
    public List<RenderType> getRenderTypes(ItemStack stack, boolean fabulous) {
        return ((IBakedModelExtension) original).getRenderTypes(stack, fabulous);
    }

    @Override
    public List<BakedModel> getRenderPasses(ItemStack stack, boolean fabulous) {
        List<BakedModel> passes = ((IBakedModelExtension) original).getRenderPasses(stack, fabulous);
        if (passes == null || passes.isEmpty()) return List.of(this);
        return passes.stream().map(model -> (BakedModel) new RustedBakedModel(model, rustedBlock, rustSprite)).toList();
    }

    @Override
    public net.neoforged.neoforge.client.ChunkRenderTypeSet getRenderTypes(
            BlockState state, RandomSource random, ModelData data) {
        return ((IBakedModelExtension) original).getRenderTypes(sourceState(state), random, data);
    }

    @Override
    public ModelData getModelData(BlockAndTintGetter level, BlockPos pos, BlockState state, ModelData modelData) {
        return ((IBakedModelExtension) original).getModelData(level, pos, sourceState(state), modelData);
    }

    @Override
    public TriState useAmbientOcclusion(BlockState state, ModelData data, RenderType renderType) {
        return ((IBakedModelExtension) original).useAmbientOcclusion(sourceState(state), data, renderType);
    }

    @Override
    public TextureAtlasSprite getParticleIcon(ModelData data) {
        return rustSprite != null ? rustSprite : ((IBakedModelExtension) original).getParticleIcon(data);
    }

    @Override
    public BakedModel applyTransform(ItemDisplayContext context, PoseStack poseStack, boolean leftHand) {
        BakedModel transformed = ((IBakedModelExtension) original).applyTransform(context, poseStack, leftHand);
        return transformed == original ? this : new RustedBakedModel(transformed, rustedBlock, rustSprite);
    }
}
"""
(root / "main/java/com/corrosion/client/model/RustedBakedModel.java").write_text(
    rusted_model_source, encoding="utf-8")
print("Rusted overlay now intersects source texture alpha and follows per-quad UV geometry.")


# Dynamic modded-block and longcut refinements (2026-12-01)
# Register the discovery pass at the lowest mod-bus priority so it observes
# as many other mods' block registrations as the lifecycle permits.
replace_once(
    'main/java/com/corrosion/CorrosionMod.java',
    '        modBus.addListener(this::onRegisterBlocks);',
    '        modBus.addListener(net.neoforged.bus.api.EventPriority.LOWEST, this::onRegisterBlocks);'
)

# The registry pass now wraps EntityBlock sources and extends their valid-block
# sets later; remove the obsolete comment claiming those sources are excluded.
replace_once(
    'main/java/com/corrosion/registry/ModRegistry.java',
    '                // Discover blocks registered by mods which loaded before Corrosion.\n'
    '                // Block-entity blocks are excluded: their BlockEntityType registrations\n'
    '                // are tied to the original block and cannot be copied by a Block wrapper.',
    '                // Discover blocks registered by other mods before this LOWEST-priority pass.\n'
    '                // EntityBlock sources are wrapped by RustedEntityBlock; their BlockEntityType\n'
    '                // valid-block sets are extended in registerRustedBlockEntityTypes.'
)

# Include infection-mod biomass/mat naming conventions in automatic decayed-mass
# compatibility detection. Match "mat" as a path token, not as an arbitrary
# substring (which would catch unrelated names such as "material").
replace_once(
    'main/java/com/corrosion/compat/CompatHooks.java',
    '                if (path.contains("biomass") || path.contains("flesh")\n'
    '                        || path.contains("growth") || path.contains("infected")) {',
    '                if (path.contains("biomass") || path.contains("flesh")\n'
    '                        || path.contains("growth") || path.contains("infected")\n'
    '                        || path.equals("mat") || path.startsWith("mat_")\n'
    '                        || path.endsWith("_mat") || path.contains("_mat_")\n'
    '                        || path.endsWith("_mats") || path.contains("_mats_")) {'
)

# The specification's sculk longcut applies to the whole vanilla sculk family:
# sculk, vein, catalyst, sensor and shrieker all decay to bone block or soul sand.
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '        if (block == Blocks.SCULK || block == Blocks.SCULK_VEIN) {',
    '        if (block == Blocks.SCULK || block == Blocks.SCULK_VEIN\n'
    '                || block == Blocks.SCULK_CATALYST || block == Blocks.SCULK_SENSOR\n'
    '                || block == Blocks.SCULK_SHRIEKER) {'
)
replace_once(
    'main/java/com/corrosion/corrosion/Corrosion.java',
    '        } else if (p.equals("sculk") || p.equals("sculk_vein")) {',
    '        } else if (p.equals("sculk") || p.equals("sculk_vein")\n'
    '                || p.equals("sculk_catalyst") || p.equals("sculk_sensor")\n'
    '                || p.equals("sculk_shrieker")) {'
)

print('Dynamic modded-block discovery priority and specification longcuts patched.')


# Dynamic block + longcut regression checks (2026-12-01)
registry_src = (root / 'main/java/com/corrosion/registry/ModRegistry.java').read_text(encoding='utf-8')
mod_entry_src = (root / 'main/java/com/corrosion/CorrosionMod.java').read_text(encoding='utf-8')
model_hook_src = (root / 'main/java/com/corrosion/client/RustedModelHooks.java').read_text(encoding='utf-8')
baked_model_src = (root / 'main/java/com/corrosion/client/model/RustedBakedModel.java').read_text(encoding='utf-8')
compat_src = (root / 'main/java/com/corrosion/compat/CompatHooks.java').read_text(encoding='utf-8')
corrosion_src = (root / 'main/java/com/corrosion/corrosion/Corrosion.java').read_text(encoding='utf-8')
assert 'EventPriority.LOWEST' in mod_entry_src, 'dynamic block scan must run after ordinary mod registrations'
assert 'candidateSources::add' in registry_src and 'dynamicId = "rusted_"' in registry_src, 'modded block variant discovery/registration missing'
assert 'RUSTED_BY_SOURCE.put(source, rusted)' in registry_src, 'dynamic rusted source mapping missing'
assert 'ModelEvent.ModifyBakingResult' in model_hook_src and 'new RustedBakedModel' in model_hook_src, 'dynamic source-model wrapping missing'
assert 'maximumSourceAlpha' in baked_model_src and 'UvToPosition' in baked_model_src, 'dynamic rust overlay texture/model generation missing'
assert 'new RustedEntityBlock' in (root / 'main/java/com/corrosion/block/RustedBlock.java').read_text(encoding='utf-8'), 'modded block-entity wrapper missing'
assert 'sourceEntityBlock.newBlockEntity' in (root / 'main/java/com/corrosion/block/RustedEntityBlock.java').read_text(encoding='utf-8'), 'modded block-entity factory delegation missing'
assert 'path.contains("biomass")' in compat_src and 'path.startsWith("mat_")' in compat_src, 'infection biomass/mat compatibility scan incomplete'
assert 'if (isDecayBlock(state))' in corrosion_src and 'ModRegistry.DECAYED_MASS' in corrosion_src, 'infection biomass must decay directly into decayed mass'
assert 'p.equals("grass_block")' in corrosion_src and 'next = Blocks.DIRT' in corrosion_src, 'grass -> rusted dirt longcut missing'
assert 'p.equals("moss_block")' in corrosion_src and 'next = Blocks.GRAVEL' in corrosion_src, 'moss -> rusted gravel longcut missing'
assert 'p.endsWith("_concrete")' in corrosion_src and 'next = Blocks.CLAY' in corrosion_src, 'concrete -> rusted clay longcut missing'
assert 'p.equals("soul_sand")' in corrosion_src and 'infectArea(level, pos, SOUL_SAND_INFECTION_RADIUS' in corrosion_src, 'soul sand radius infection -> sand longcut missing'
assert all(token in corrosion_src for token in ('SCULK_CATALYST', 'SCULK_SENSOR', 'SCULK_SHRIEKER', 'Blocks.BONE_BLOCK', 'Blocks.SOUL_SAND')), 'sculk family -> bone/soul sand longcut incomplete'
print('Dynamic modded-block model and conversion longcut regression checks passed.')
