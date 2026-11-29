package dev.ripiters.rusted;

import net.neoforged.fml.ModList;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

/**
 * Compatibility facade for the MIT-licensed Rusted code ported into Corrosion.
 * This is deliberately not a second @Mod entry point: Corrosion owns the single
 * mod container, registry namespace, and runtime lifecycle.
 */
public final class Rusted {
    public static final String MOD_ID = "corrosion";
    public static final String NAME = "Rusted integration";
    public static final Logger LOGGER = LoggerFactory.getLogger("Corrosion/Rusted");

    private Rusted() {
    }

    public static boolean isModLoaded(String modId) {
        return ModList.get().isLoaded(modId);
    }

    public static final class Mods {
        public static final String MODID_JEI = "jei";
        public static final String MODID_REI = "roughlyenoughitems";
        public static final String MODID_EMI = "emi";
        public static final String MODID_CREATE = "create";

        private Mods() {
        }

        public static boolean isJEILoaded() {
            return !(isModLoaded(MODID_EMI) || isModLoaded(MODID_REI)) && isModLoaded(MODID_JEI);
        }

        public static boolean isEMILoaded() {
            return isModLoaded(MODID_EMI);
        }

        public static boolean isCreateLoaded() {
            return isModLoaded(MODID_CREATE);
        }
    }
}
