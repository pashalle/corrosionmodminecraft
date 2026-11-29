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



# 7) Source-verified cross-mod compatibility regression checks.
# The source archive already contains the soft integrations below. Keep these
# strict checks here so future source refreshes cannot silently regress them.
def require_source(relative_path: str, *needles: str) -> str:
    source = (root / relative_path).read_text(encoding="utf-8")
    for needle in needles:
        if needle not in source:
            raise SystemExit(f"{relative_path}: missing compatibility contract {needle!r}")
    return source

compat = require_source(
    "main/java/com/corrosion/compat/CompatHooks.java",
    '"alexscaves:acid"',
    '"alexscaves:acid_flowing"',
    '"alexscaves:unrefined_waste"',
    '"desert:desert_sand"',
    '"desert:orange_sand"',
    "autoCorrosiveFluids",
    "autoSandBlocks",
)
if "nuclear_waste" in compat or 'path.contains("sand")' in compat:
    raise SystemExit("CompatHooks still contains guessed waste-fluid or broad sand-name matching")

corrosion = require_source(
    "main/java/com/corrosion/corrosion/Corrosion.java",
    'ResourceLocation.fromNamespaceAndPath("desert", "other_mods_uninfectable")',
    'ResourceLocation.fromNamespaceAndPath("alexscaves", "rock_candies")',
    'rl.getPath() + "_flowing"',
    "state.is(DESERTIFICATION_OTHER_MODS_UNINFECTABLE)",
    "state.is(ALEXSCAVES_ROCK_CANDIES)",
    "reloadSandWhitelist",
)
infect_start = corrosion.index("public static boolean infect(ServerLevel level, BlockPos pos)")
desert_guard = corrosion.index("state.is(DESERTIFICATION_OTHER_MODS_UNINFECTABLE)", infect_start)
sand_conversion = corrosion.index("if (isSandBlock(state))", infect_start)
if desert_guard > sand_conversion:
    raise SystemExit("Desertification's other_mods_uninfectable tag is checked too late")

events = require_source(
    "main/java/com/corrosion/corrosion/EngineEvents.java",
    "Corrosion.isCorrosiveFluid(state.getFluidState())",
    "Corrosion.isCorrosiveBlock(state)",
    "SundropRainbowCompat.tick(event.getServer(), tick)",
)
rainbow = require_source(
    "main/java/com/corrosion/compat/SundropRainbowCompat.java",
    '"alexscaves", "sundrop"',
    "SUNDROP_POI",
    "SPECKLE_COUNT",
    "spawnBrownRainbowSpeckles",
)
config = require_source(
    "main/java/com/corrosion/Config.java",
    '"desert:desert_sand"',
    '"desert:orange_sand"',
)
print("Source-verified Alex's Caves and Desertification compatibility checks passed.")
