package dev.ripiters.rusted.common;

import com.corrosion.registry.ModRegistry;
import net.minecraft.core.particles.SimpleParticleType;

import java.util.function.Supplier;

/** Rusted particle IDs are registered in Corrosion's single particle registry. */
public final class RustedParticles {
    public static final Supplier<SimpleParticleType> RUST_SCRAPE = () -> ModRegistry.RUST_SCRAPE.get();
    public static final Supplier<SimpleParticleType> CREATE_WEATHERED_SCRAPE =
            () -> ModRegistry.CREATE_WEATHERED_SCRAPE.get();

    private RustedParticles() {
    }
}
