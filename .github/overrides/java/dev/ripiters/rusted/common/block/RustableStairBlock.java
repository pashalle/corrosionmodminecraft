package dev.ripiters.rusted.common.block;

import dev.ripiters.rusted.common.RustHelper;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.StairBlock;
import net.minecraft.world.level.block.state.BlockState;

/** 1.2.2 stair/slab parity fix: cut-iron stairs participate in stage ticking. */
public final class RustableStairBlock extends StairBlock {
    public RustableStairBlock(BlockState baseState, Properties properties) {
        super(baseState, properties);
    }

    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        RustHelper.tryRust(state, level, pos, random);
    }
}
