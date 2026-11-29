package dev.ripiters.rusted.config;

import java.util.function.Supplier;

/**
 * Adapter from Rusted's original config API to Corrosion's single common /
 * startup configuration specs.
 */
public final class Config {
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
        return dev.ripiters.rusted.Rusted.Mods.isCreateLoaded()
                && com.corrosion.Config.createCompatEnabled();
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
