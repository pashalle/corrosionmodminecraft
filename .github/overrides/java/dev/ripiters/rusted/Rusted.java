package dev.ripiters.rusted;

import net.minecraft.client.Minecraft;
import net.neoforged.fml.ModList;
import net.neoforged.fml.loading.FMLEnvironment;
import net.neoforged.fml.loading.FMLLoader;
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
        ModList modList = ModList.get();
        if (modList != null) {
            return modList.isLoaded(modId);
        }
        return FMLLoader.getLoadingModList().getModFileById(modId) != null;
    }

    public static boolean isClientThread() {
        return isClientSide() && Minecraft.getInstance().isSameThread();
    }

    public static boolean isClientSide() {
        return FMLEnvironment.dist.isClient();
    }

    public static final String MODID_JEI = "jei";
    public static final String MODID_REI = "roughlyenoughitems";
    public static final String MODID_EMI = "emi";
    public static final String MODID_CREATE = "create";

    public static class Mods {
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
