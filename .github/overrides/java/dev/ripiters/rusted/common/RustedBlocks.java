package dev.ripiters.rusted.common;

import com.corrosion.iron.IronWeathering;
import com.corrosion.registry.ModRegistry;
import dev.ripiters.rusted.config.Config;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;

import java.util.HashMap;
import java.util.Map;
import java.util.Optional;
import java.util.function.Supplier;

/**
 * Rusted's original block API backed by Corrosion's staged block registry.
 * All stage blocks and BlockItems are registered by IronWeathering and the
 * Corrosion registry event, not by a competing mod namespace.
 */
public final class RustedBlocks {
    public static final Map<Block, Block> RUSTING_MAP = new HashMap<>();
    public static final Map<Block, Block> UNWAXING_MAP = new HashMap<>();
    public static final Map<Block, Block> WAXING_MAP = new HashMap<>();

    public static final Supplier<Block> EXPOSED_IRON_BLOCK = () -> IronWeathering.EXPOSED_IRON_BLOCK;
    public static final Supplier<Block> WEATHERED_IRON_BLOCK = () -> IronWeathering.WEATHERED_IRON_BLOCK;
    public static final Supplier<Block> RUSTED_IRON_BLOCK = () -> ModRegistry.RUSTED_BY_SOURCE.get(Blocks.IRON_BLOCK);
    public static final Supplier<Block> WAXED_IRON_BLOCK = () -> IronWeathering.WAXED_IRON_BLOCK;
    public static final Supplier<Block> WAXED_EXPOSED_IRON_BLOCK = () -> IronWeathering.WAXED_EXPOSED_IRON_BLOCK;
    public static final Supplier<Block> WAXED_WEATHERED_IRON_BLOCK = () -> IronWeathering.WAXED_WEATHERED_IRON_BLOCK;
    public static final Supplier<Block> WAXED_RUSTED_IRON_BLOCK = () -> IronWeathering.WAXED_RUSTED_IRON_BLOCK;

    public static final Supplier<Block> CUT_IRON_BLOCK = () -> IronWeathering.CUT_IRON_BLOCK;
    public static final Supplier<Block> EXPOSED_CUT_IRON_BLOCK = () -> IronWeathering.EXPOSED_CUT_IRON_BLOCK;
    public static final Supplier<Block> WEATHERED_CUT_IRON_BLOCK = () -> IronWeathering.WEATHERED_CUT_IRON_BLOCK;
    public static final Supplier<Block> RUSTED_CUT_IRON_BLOCK = () -> ModRegistry.RUSTED_BY_SOURCE.get(IronWeathering.CUT_IRON_BLOCK);
    public static final Supplier<Block> WAXED_CUT_IRON_BLOCK = () -> IronWeathering.WAXED_CUT_IRON_BLOCK;
    public static final Supplier<Block> WAXED_EXPOSED_CUT_IRON_BLOCK = () -> IronWeathering.WAXED_EXPOSED_CUT_IRON_BLOCK;
    public static final Supplier<Block> WAXED_WEATHERED_CUT_IRON_BLOCK = () -> IronWeathering.WAXED_WEATHERED_CUT_IRON_BLOCK;
    public static final Supplier<Block> WAXED_RUSTED_CUT_IRON_BLOCK = () -> IronWeathering.WAXED_RUSTED_CUT_IRON_BLOCK;

    public static final Supplier<Block> CUT_IRON_STAIRS = () -> IronWeathering.CUT_IRON_STAIRS;
    public static final Supplier<Block> EXPOSED_CUT_IRON_STAIRS = () -> IronWeathering.EXPOSED_CUT_IRON_STAIRS;
    public static final Supplier<Block> WEATHERED_CUT_IRON_STAIRS = () -> IronWeathering.WEATHERED_CUT_IRON_STAIRS;
    public static final Supplier<Block> RUSTED_CUT_IRON_STAIRS = () -> ModRegistry.RUSTED_BY_SOURCE.get(IronWeathering.CUT_IRON_STAIRS);
    public static final Supplier<Block> WAXED_CUT_IRON_STAIRS = () -> IronWeathering.WAXED_CUT_IRON_STAIRS;
    public static final Supplier<Block> WAXED_EXPOSED_CUT_IRON_STAIRS = () -> IronWeathering.WAXED_EXPOSED_CUT_IRON_STAIRS;
    public static final Supplier<Block> WAXED_WEATHERED_CUT_IRON_STAIRS = () -> IronWeathering.WAXED_WEATHERED_CUT_IRON_STAIRS;
    public static final Supplier<Block> WAXED_RUSTED_CUT_IRON_STAIRS = () -> IronWeathering.WAXED_RUSTED_CUT_IRON_STAIRS;

    public static final Supplier<Block> CUT_IRON_SLAB = () -> IronWeathering.CUT_IRON_SLAB;
    public static final Supplier<Block> EXPOSED_CUT_IRON_SLAB = () -> IronWeathering.EXPOSED_CUT_IRON_SLAB;
    public static final Supplier<Block> WEATHERED_CUT_IRON_SLAB = () -> IronWeathering.WEATHERED_CUT_IRON_SLAB;
    public static final Supplier<Block> RUSTED_CUT_IRON_SLAB = () -> ModRegistry.RUSTED_BY_SOURCE.get(IronWeathering.CUT_IRON_SLAB);
    public static final Supplier<Block> WAXED_CUT_IRON_SLAB = () -> IronWeathering.WAXED_CUT_IRON_SLAB;
    public static final Supplier<Block> WAXED_EXPOSED_CUT_IRON_SLAB = () -> IronWeathering.WAXED_EXPOSED_CUT_IRON_SLAB;
    public static final Supplier<Block> WAXED_WEATHERED_CUT_IRON_SLAB = () -> IronWeathering.WAXED_WEATHERED_CUT_IRON_SLAB;
    public static final Supplier<Block> WAXED_RUSTED_CUT_IRON_SLAB = () -> IronWeathering.WAXED_RUSTED_CUT_IRON_SLAB;

    public static final Supplier<Block> WAXED_INDUSTRIAL_IRON_BLOCK = () -> IronWeathering.WAXED_INDUSTRIAL_IRON_BLOCK;
    public static final Supplier<Block> WAXED_WEATHERED_INDUSTRIAL_IRON_BLOCK = () -> IronWeathering.WAXED_WEATHERED_INDUSTRIAL_IRON_BLOCK;
    public static final Supplier<Block> WAXED_INDUSTRIAL_IRON_WINDOW = () -> IronWeathering.WAXED_INDUSTRIAL_IRON_WINDOW;
    public static final Supplier<Block> WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW = () -> IronWeathering.WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW;
    public static final Supplier<Block> WAXED_INDUSTRIAL_IRON_WINDOW_PANE = () -> IronWeathering.WAXED_INDUSTRIAL_IRON_WINDOW_PANE;
    public static final Supplier<Block> WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW_PANE = () -> IronWeathering.WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW_PANE;

    private RustedBlocks() {
    }

    /** Called after every source and Corrosion rusted wrapper has been registered. */
    public static void setupMaps() {
        RUSTING_MAP.clear();
        UNWAXING_MAP.clear();
        WAXING_MAP.clear();

        addWeathering(Blocks.IRON_BLOCK, EXPOSED_IRON_BLOCK.get(), WEATHERED_IRON_BLOCK.get(), RUSTED_IRON_BLOCK.get());
        addWaxing(Blocks.IRON_BLOCK, EXPOSED_IRON_BLOCK.get(), WEATHERED_IRON_BLOCK.get(), RUSTED_IRON_BLOCK.get(),
                WAXED_IRON_BLOCK.get(), WAXED_EXPOSED_IRON_BLOCK.get(), WAXED_WEATHERED_IRON_BLOCK.get(), WAXED_RUSTED_IRON_BLOCK.get());

        addWeathering(CUT_IRON_BLOCK.get(), EXPOSED_CUT_IRON_BLOCK.get(), WEATHERED_CUT_IRON_BLOCK.get(), RUSTED_CUT_IRON_BLOCK.get());
        addWaxing(CUT_IRON_BLOCK.get(), EXPOSED_CUT_IRON_BLOCK.get(), WEATHERED_CUT_IRON_BLOCK.get(), RUSTED_CUT_IRON_BLOCK.get(),
                WAXED_CUT_IRON_BLOCK.get(), WAXED_EXPOSED_CUT_IRON_BLOCK.get(), WAXED_WEATHERED_CUT_IRON_BLOCK.get(), WAXED_RUSTED_CUT_IRON_BLOCK.get());

        addWeathering(CUT_IRON_STAIRS.get(), EXPOSED_CUT_IRON_STAIRS.get(), WEATHERED_CUT_IRON_STAIRS.get(), RUSTED_CUT_IRON_STAIRS.get());
        addWaxing(CUT_IRON_STAIRS.get(), EXPOSED_CUT_IRON_STAIRS.get(), WEATHERED_CUT_IRON_STAIRS.get(), RUSTED_CUT_IRON_STAIRS.get(),
                WAXED_CUT_IRON_STAIRS.get(), WAXED_EXPOSED_CUT_IRON_STAIRS.get(), WAXED_WEATHERED_CUT_IRON_STAIRS.get(), WAXED_RUSTED_CUT_IRON_STAIRS.get());

        addWeathering(CUT_IRON_SLAB.get(), EXPOSED_CUT_IRON_SLAB.get(), WEATHERED_CUT_IRON_SLAB.get(), RUSTED_CUT_IRON_SLAB.get());
        addWaxing(CUT_IRON_SLAB.get(), EXPOSED_CUT_IRON_SLAB.get(), WEATHERED_CUT_IRON_SLAB.get(), RUSTED_CUT_IRON_SLAB.get(),
                WAXED_CUT_IRON_SLAB.get(), WAXED_EXPOSED_CUT_IRON_SLAB.get(), WAXED_WEATHERED_CUT_IRON_SLAB.get(), WAXED_RUSTED_CUT_IRON_SLAB.get());

        if (Config.isCreateCompatEnabled()) {
            setupCreateCompatMaps();
        }
    }

    private static void setupCreateCompatMaps() {
        Block industrialBlock = getBlock("create", "industrial_iron_block");
        Block weatheredBlock = getBlock("create", "weathered_iron_block");
        Block industrialWindow = getBlock("create", "industrial_iron_window");
        Block weatheredWindow = getBlock("create", "weathered_iron_window");
        Block industrialPane = getBlock("create", "industrial_iron_window_pane");
        Block weatheredPane = getBlock("create", "weathered_iron_window_pane");

        if (industrialBlock != Blocks.AIR && weatheredBlock != Blocks.AIR) {
            RUSTING_MAP.put(industrialBlock, weatheredBlock);
            UNWAXING_MAP.put(weatheredBlock, industrialBlock);
            addWaxPair(industrialBlock, WAXED_INDUSTRIAL_IRON_BLOCK.get());
            addWaxPair(weatheredBlock, WAXED_WEATHERED_INDUSTRIAL_IRON_BLOCK.get());
        }
        if (industrialWindow != Blocks.AIR && weatheredWindow != Blocks.AIR) {
            RUSTING_MAP.put(industrialWindow, weatheredWindow);
            UNWAXING_MAP.put(weatheredWindow, industrialWindow);
            addWaxPair(industrialWindow, WAXED_INDUSTRIAL_IRON_WINDOW.get());
            addWaxPair(weatheredWindow, WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW.get());
        }
        if (industrialPane != Blocks.AIR && weatheredPane != Blocks.AIR) {
            RUSTING_MAP.put(industrialPane, weatheredPane);
            UNWAXING_MAP.put(weatheredPane, industrialPane);
            addWaxPair(industrialPane, WAXED_INDUSTRIAL_IRON_WINDOW_PANE.get());
            addWaxPair(weatheredPane, WAXED_WEATHERED_INDUSTRIAL_IRON_WINDOW_PANE.get());
        }
    }

    private static void addWeathering(Block clean, Block exposed, Block weathered, Block rusted) {
        if (clean == null || exposed == null || weathered == null || rusted == null) return;
        RUSTING_MAP.put(clean, exposed);
        RUSTING_MAP.put(exposed, weathered);
        RUSTING_MAP.put(weathered, rusted);
        UNWAXING_MAP.put(exposed, clean);
        UNWAXING_MAP.put(weathered, exposed);
        UNWAXING_MAP.put(rusted, weathered);
    }

    private static void addWaxing(
            Block clean, Block exposed, Block weathered, Block rusted,
            Block waxedClean, Block waxedExposed, Block waxedWeathered, Block waxedRusted) {
        addWaxPair(clean, waxedClean);
        addWaxPair(exposed, waxedExposed);
        addWaxPair(weathered, waxedWeathered);
        addWaxPair(rusted, waxedRusted);
    }

    private static void addWaxPair(Block source, Block waxed) {
        if (source == null || waxed == null) return;
        WAXING_MAP.put(source, waxed);
        UNWAXING_MAP.put(waxed, source);
    }

    public static Block getBlock(String namespace, String path) {
        return BuiltInRegistries.BLOCK.get(ResourceLocation.fromNamespaceAndPath(namespace, path));
    }

    public static Optional<Block> getNextRustState(Block block) {
        return Optional.ofNullable(RUSTING_MAP.get(block));
    }

    public static Optional<Block> getUnwaxedState(Block block) {
        return Optional.ofNullable(UNWAXING_MAP.get(block));
    }

    public static Optional<Block> getWaxedState(Block block) {
        return Optional.ofNullable(WAXING_MAP.get(block));
    }
}
