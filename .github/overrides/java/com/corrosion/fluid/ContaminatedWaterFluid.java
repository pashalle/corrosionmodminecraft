package com.corrosion.fluid;

import com.corrosion.block.ContaminatedWaterBlock;
import com.corrosion.registry.ModRegistry;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.Items;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.material.Fluid;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.WaterFluid;

/**
 * Contaminated water uses vanilla water's flow/height algorithm, but explicitly
 * pairs its own registered source and flowing fluids. WaterFluid's default
 * isSame() is hard-coded to vanilla Fluids.WATER/FLOWING_WATER, so it must not
 * be inherited unchanged here.
 */
public abstract class ContaminatedWaterFluid extends WaterFluid {
    @Override
    public Fluid getFlowing() {
        return ModRegistry.CONTAMINATED_WATER_FLOWING_FLUID.get();
    }

    @Override
    public Fluid getSource() {
        return ModRegistry.CONTAMINATED_WATER_FLUID.get();
    }

    /** Treat the registered source and flowing variants as one fluid family. */
    @Override
    public boolean isSame(Fluid fluid) {
        return fluid == getSource() || fluid == getFlowing();
    }

    /**
     * Match vanilla water's replacement rules, while preventing our own
     * untagged contaminated source/flowing variants from replacing each other
     * when the flow algorithm checks a downward destination.
     */
    @Override
    public boolean canBeReplacedWith(FluidState state, BlockGetter getter, BlockPos pos,
                                    Fluid fluid, Direction direction) {
        return direction == Direction.DOWN && !fluid.is(FluidTags.WATER) && !isSame(fluid);
    }

    @Override
    public Item getBucket() {
        // Scooping contaminated water deliberately gives a normal water bucket.
        return Items.WATER_BUCKET;
    }

    @Override
    protected boolean canConvertToSource(Level level) {
        // Do not create infinite contaminated-water sources from a 2x2 pool.
        return false;
    }

    @Override
    protected void beforeDestroyingBlock(LevelAccessor level, BlockPos pos, BlockState state) {
        // Flow replaces the block as part of the infection; do not emit vanilla
        // water-destruction drops from blocks that are being coated by the fluid.
    }

    @Override
    public int getSlopeFindDistance(LevelReader level) {
        return 4;
    }

    @Override
    public int getDropOff(LevelReader level) {
        return 1;
    }

    @Override
    public int getTickDelay(LevelReader level) {
        return 5;
    }

    @Override
    protected float getExplosionResistance() {
        return 100.0F;
    }

    @Override
    public net.neoforged.neoforge.fluids.FluidType getFluidType() {
        return ModRegistry.CONTAMINATED_FLUID_TYPE.get();
    }

    /** Both source and flowing water keep infecting what they touch. */
    @Override
    protected boolean isRandomlyTicking() {
        return true;
    }

    @Override
    protected void randomTick(Level level, BlockPos pos, FluidState state, RandomSource random) {
        ContaminatedWaterBlock.contaminate(level, pos, random);
    }

    @Override
    public void animateTick(Level level, BlockPos pos, FluidState state, RandomSource random) {
        if (random.nextInt(10) == 0) {
            level.addParticle(ModRegistry.RUST_PARTICLE.get(),
                    pos.getX() + random.nextDouble(), pos.getY() + 0.9D,
                    pos.getZ() + random.nextDouble(), 0.0D, 0.02D, 0.0D);
        }
    }

    @Override
    public BlockState createLegacyBlock(FluidState state) {
        // Preserve vanilla's 0..15 liquid-block level encoding while returning
        // the matching source/flowing block registered by Corrosion.
        return legacyBlock().setValue(LiquidBlock.LEVEL, getLegacyLevel(state));
    }

    protected BlockState legacyBlock() {
        return ModRegistry.CONTAMINATED_WATER.get().defaultBlockState();
    }

    /** The still, full source variant. */
    public static class Source extends ContaminatedWaterFluid {
        @Override
        public boolean isSource(FluidState state) {
            return true;
        }

        @Override
        public int getAmount(FluidState state) {
            return 8;
        }
    }

    /** The partial flowing variant, with vanilla's eight-level state property. */
    public static class Flowing extends ContaminatedWaterFluid {
        @Override
        public boolean isSource(FluidState state) {
            return false;
        }

        @Override
        protected void createFluidStateDefinition(StateDefinition.Builder<Fluid, FluidState> builder) {
            super.createFluidStateDefinition(builder);
            builder.add(BlockStateProperties.LEVEL_FLOWING);
        }

        @Override
        public int getAmount(FluidState state) {
            return state.getValue(BlockStateProperties.LEVEL_FLOWING);
        }

        @Override
        protected BlockState legacyBlock() {
            return ModRegistry.CONTAMINATED_WATER_FLOWING.get().defaultBlockState();
        }
    }
}
