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
