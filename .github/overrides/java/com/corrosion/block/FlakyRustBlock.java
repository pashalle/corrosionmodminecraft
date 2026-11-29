package com.corrosion.block;

import com.corrosion.corrosion.Corrosion;
import com.corrosion.registry.ModRegistry;
import com.mojang.serialization.MapCodec;
import java.util.Map;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.tags.FluidTags;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.LevelAccessor;
import net.minecraft.world.level.LevelReader;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.PipeBlock;
import net.minecraft.world.level.block.SimpleWaterloggedBlock;
import net.minecraft.world.level.block.state.BlockBehaviour;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.StateDefinition;
import net.minecraft.world.level.block.state.properties.BlockStateProperties;
import net.minecraft.world.level.block.state.properties.BooleanProperty;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.level.material.Fluids;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

/** A waterloggable, lichen-like rust coating with independently supported faces. */
public class FlakyRustBlock extends SpreadingBlock implements SimpleWaterloggedBlock {
    public static final MapCodec<FlakyRustBlock> CODEC = simpleCodec(FlakyRustBlock::new);

    public static final BooleanProperty DOWN = PipeBlock.DOWN;
    public static final BooleanProperty UP = PipeBlock.UP;
    public static final BooleanProperty NORTH = PipeBlock.NORTH;
    public static final BooleanProperty EAST = PipeBlock.EAST;
    public static final BooleanProperty SOUTH = PipeBlock.SOUTH;
    public static final BooleanProperty WEST = PipeBlock.WEST;
    public static final BooleanProperty WATERLOGGED = BlockStateProperties.WATERLOGGED;

    private static final Map<Direction, BooleanProperty> FACE_PROPS = Map.of(
            Direction.DOWN, DOWN,
            Direction.UP, UP,
            Direction.NORTH, NORTH,
            Direction.EAST, EAST,
            Direction.SOUTH, SOUTH,
            Direction.WEST, WEST
    );

    private static final Map<Direction, VoxelShape> SHAPES = Map.of(
            Direction.DOWN, Block.box(0, 0, 0, 16, 1, 16),
            Direction.UP, Block.box(0, 15, 0, 16, 16, 16),
            Direction.NORTH, Block.box(0, 0, 0, 16, 16, 1),
            Direction.SOUTH, Block.box(0, 0, 15, 16, 16, 16),
            Direction.WEST, Block.box(0, 0, 0, 1, 16, 16),
            Direction.EAST, Block.box(15, 0, 0, 16, 16, 16)
    );

    public FlakyRustBlock(BlockBehaviour.Properties properties) {
        super(properties);
        BlockState state = this.stateDefinition.any()
                .setValue(DOWN, false)
                .setValue(UP, false)
                .setValue(NORTH, false)
                .setValue(EAST, false)
                .setValue(SOUTH, false)
                .setValue(WEST, false)
                .setValue(WATERLOGGED, false);
        this.registerDefaultState(state);
    }

    @Override
    protected MapCodec<? extends Block> codec() {
        return CODEC;
    }

    @Override
    protected void createBlockStateDefinition(StateDefinition.Builder<Block, BlockState> builder) {
        builder.add(DOWN, UP, NORTH, EAST, SOUTH, WEST, WATERLOGGED);
    }

    public static BooleanProperty faceProperty(Direction face) {
        return FACE_PROPS.get(face);
    }

    @Override
    public BlockState getStateForPlacement(BlockPlaceContext context) {
        boolean inWater = context.getLevel().getFluidState(context.getClickedPos()).is(FluidTags.WATER);
        return this.defaultBlockState()
                .setValue(FACE_PROPS.get(context.getClickedFace()), true)
                .setValue(WATERLOGGED, inWater);
    }

    @Override
    protected VoxelShape getShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        VoxelShape shape = Shapes.empty();
        for (Direction direction : Direction.values()) {
            if (state.getValue(FACE_PROPS.get(direction))) {
                shape = Shapes.or(shape, SHAPES.get(direction));
            }
        }
        return shape;
    }

    @Override
    protected VoxelShape getCollisionShape(BlockState state, BlockGetter level, BlockPos pos, CollisionContext context) {
        return Shapes.empty();
    }

    @Override
    protected BlockState updateShape(BlockState state, Direction direction, BlockState neighborState,
                                     LevelAccessor level, BlockPos pos, BlockPos neighborPos) {
        if (state.getValue(WATERLOGGED)) {
            level.scheduleTick(pos, Fluids.WATER, Fluids.WATER.getTickDelay(level));
        }

        BooleanProperty face = FACE_PROPS.get(direction);
        if (state.getValue(face) && !canAttachTo(level, direction, neighborPos, neighborState)) {
            BlockState updated = state.setValue(face, false);
            return hasAnyFace(updated) ? updated : Blocks.AIR.defaultBlockState();
        }
        return state;
    }

    @Override
    protected boolean canSurvive(BlockState state, LevelReader level, BlockPos pos) {
        boolean hasFace = false;
        for (Direction direction : Direction.values()) {
            if (!state.getValue(FACE_PROPS.get(direction))) {
                continue;
            }
            hasFace = true;
            BlockPos supportPos = pos.relative(direction);
            BlockState supportState = level.getBlockState(supportPos);
            if (!canAttachTo(level, direction, supportPos, supportState)) {
                return false;
            }
        }
        return hasFace;
    }

    private static boolean canAttachTo(BlockGetter level, Direction direction, BlockPos supportPos,
                                       BlockState supportState) {
        Direction supportFace = direction.getOpposite();
        return Block.isFaceFull(supportState.getBlockSupportShape(level, supportPos), supportFace)
                || Block.isFaceFull(supportState.getCollisionShape(level, supportPos), supportFace);
    }

    private static boolean hasAnyFace(BlockState state) {
        for (BooleanProperty property : FACE_PROPS.values()) {
            if (state.getValue(property)) {
                return true;
            }
        }
        return false;
    }

    @Override
    protected FluidState getFluidState(BlockState state) {
        return state.getValue(WATERLOGGED)
                ? Fluids.WATER.getSource(false)
                : Fluids.EMPTY.defaultFluidState();
    }

    @Override
    protected boolean isWaterlogged(BlockState state) {
        return state.getValue(WATERLOGGED);
    }

    @Override
    protected void afterSpread(BlockState state, ServerLevel level, BlockPos pos, RandomSource random) {
        if (level.isRainingAt(pos.above()) && random.nextFloat() < Corrosion.FLAKY_TO_RUST_CHANCE) {
            level.setBlock(pos, ModRegistry.RUST_BLOCK.get().defaultBlockState(), 3);
        } else {
            level.scheduleTick(pos, this, Corrosion.spreadDelay(level, pos, this.isWaterlogged(state)));
        }
    }
}
