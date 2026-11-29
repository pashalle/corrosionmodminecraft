package com.corrosion.block;

import com.corrosion.corrosion.Corrosion;
import com.mojang.serialization.MapCodec;
import com.mojang.serialization.codecs.RecordCodecBuilder;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A rust-infected wrapper that keeps the source block's physical shape. */
public class RustedBlock extends SpreadingBlock {
    public static final MapCodec<RustedBlock> CODEC = RecordCodecBuilder.mapCodec(instance ->
            instance.group(ResourceLocation.CODEC.fieldOf("source")
                    .forGetter(block -> BuiltInRegistries.BLOCK.getKey(block.source)))
                    .apply(instance, RustedBlock::fromCodec));

    private final Block source;

    private static RustedBlock fromCodec(ResourceLocation id) {
        Block source = vanillaOrNull(id);
        BlockBehaviour.Properties properties = BlockBehaviour.Properties.ofFullCopy(source)
                .randomTicks()
                .noLootTable()
                .lightLevel(state -> source == Blocks.CRYING_OBSIDIAN ? 10 : 0);
        return new RustedBlock(source, properties);
    }

    private static Block vanillaOrNull(ResourceLocation id) {
        Block block = BuiltInRegistries.BLOCK.get(id);
        return block == null ? Blocks.STONE : block;
    }

    public RustedBlock(Block source, BlockBehaviour.Properties properties) {
        super(properties);
        this.source = source;
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    public Block getSource() {
        return this.source;
    }

    /**
     * Keep ray selection, collision, light occlusion and support geometry aligned
     * with the source block's default state. The copied properties additionally
     * retain flags such as no-collision, replaceability, hardness and sound.
     */
    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return source.defaultBlockState().getShape(level, pos, context);
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return source.defaultBlockState().getCollisionShape(level, pos, context);
    }

    @Override
    protected VoxelShape getOcclusionShape(BlockState state, BlockGetter level, BlockPos pos) {
        return source.defaultBlockState().getOcclusionShape(level, pos);
    }

    @Override
    protected VoxelShape getBlockSupportShape(BlockState state, BlockGetter level, BlockPos pos) {
        return source.defaultBlockState().getBlockSupportShape(level, pos);
    }

    @Override
    protected VoxelShape getInteractionShape(BlockState state, BlockGetter level, BlockPos pos) {
        return source.defaultBlockState().getInteractionShape(level, pos);
    }

    @Override
    protected boolean skipRendering(BlockState state, BlockState neighbor, Direction direction) {
        return neighbor.getBlock() instanceof RustedBlock
                || !neighbor.isAir() && !neighbor.canOcclude()
                || super.skipRendering(state, neighbor, direction);
    }

    /** Metal rust rates: slowly in dry air, within a few ticks in rain, almost immediately near water. */
    @Override
    protected void randomTick(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (Corrosion.isMetal(this.source)) {
            if (Corrosion.touchesWater(level, pos)) {
                level.scheduleTick(pos, this, 3);
                return;
            }
            if (level.isRainingAt(pos.above())) {
                level.scheduleTick(pos, this, 5);
                return;
            }
        }
        super.randomTick(state, level, pos, random);
    }

    @Override
    protected void afterSpread(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        float decay = Corrosion.RUSTED_DECAY_CHANCE;
        if (Corrosion.isMetal(this.source)) {
            if (level.isRainingAt(pos.above())) {
                decay *= 8.0F;
            } else if (Corrosion.touchesWater(level, pos)) {
                decay *= 16.0F;
            } else {
                decay *= 2.0F;
            }
        }
        if (random.nextFloat() < decay) {
            Corrosion.decayRusted(level, pos, this.source);
        } else {
            level.scheduleTick(pos, this, Corrosion.spreadDelay(level, pos, false));
        }
    }
}
