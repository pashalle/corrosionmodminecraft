package dev.ripiters.rusted.config;

import dev.ripiters.rusted.Rusted;
import dev.ripiters.rusted.common.RustedBlocks;
import net.neoforged.bus.api.SubscribeEvent;
import net.neoforged.fml.common.EventBusSubscriber;
import net.neoforged.fml.event.config.ModConfigEvent;
import net.neoforged.neoforge.common.ModConfigSpec;

import java.util.function.Supplier;

/**
 * Adapter from Rusted's original config API to Corrosion's single common /
 * startup configuration specs. Corrosion remains the sole owner of both specs.
 */
@EventBusSubscriber(modid = Rusted.MOD_ID)
public final class Config {
    public static final ModConfigSpec COMMON_SPEC = com.corrosion.Config.SPEC;
    public static final ModConfigSpec STARTUP_SPEC = com.corrosion.Config.STARTUP_SPEC;

    public static final Value<Boolean> ENABLE_RUSTING =
            new Value<>(com.corrosion.Config::ironWeatheringEnabled);
    public static final Value<Boolean> VANILLA_IRON_RUSTS =
            new Value<>(com.corrosion.Config::vanillaIronWeatheringEnabled);
    public static final Value<Double> NORMAL_RUST_CHANCE =
            new Value<>(com.corrosion.Config::ironNormalChance);
    public static final Value<Double> WET_RUST_CHANCE =
            new Value<>(com.corrosion.Config::ironWetChance);
    public static final Value<Boolean> RAIN_ACCELERATION =
            new Value<>(com.corrosion.Config::ironRainAcceleration);
    public static final Value<Boolean> WATER_ACCELERATION =
            new Value<>(com.corrosion.Config::ironWaterAcceleration);
    public static final Value<Boolean> ENABLE_PARTICLES =
            new Value<>(com.corrosion.Config::ironScrapingParticles);

    private Config() {
    }

    public static boolean isCreateCompatEnabled() {
        return Rusted.Mods.isCreateLoaded() && com.corrosion.Config.createCompatEnabled();
    }

    /** Rebuild stage maps when common/startup configuration is loaded or reloaded. */
    @SubscribeEvent
    public static void onConfigLoad(ModConfigEvent event) {
        if (event.getConfig().getSpec() == COMMON_SPEC
                || event.getConfig().getSpec() == STARTUP_SPEC) {
            RustedBlocks.setupMaps();
        }
    }

    public static final class Value<T> {
        private final Supplier<T> getter;

        private Value(Supplier<T> getter) {
            this.getter = getter;
        }

        public T get() {
            return getter.get();
        }
    }
}
