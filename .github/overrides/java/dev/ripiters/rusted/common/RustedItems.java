package dev.ripiters.rusted.common;

import com.corrosion.iron.IronWeathering;
import net.minecraft.world.item.Item;

import java.util.function.Supplier;

/** Rust Powder is registered by the shared Corrosion item registry. */
public final class RustedItems {
    public static final Supplier<Item> RUST_POWDER = () -> IronWeathering.RUST_POWDER;

    private RustedItems() {
    }
}
