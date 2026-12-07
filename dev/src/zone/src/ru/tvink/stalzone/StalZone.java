package ru.tvink.stalzone;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.BlockItem;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.Block;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.loading.FMLPaths;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;

import java.util.EnumMap;
import java.util.Map;

/** «Мир Зоны»: заброшенные деревни, НИИ, логичная расстановка аномалий и невидимые очаги заражения. */
@Mod(StalZone.MODID)
public class StalZone {
    public static final String MODID = "stalzone";
    public static final Logger LOG = LoggerFactory.getLogger("stalzone");

    public static final DeferredRegister<Block> BLOCKS = DeferredRegister.create(ForgeRegistries.BLOCKS, MODID);
    public static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, MODID);
    public static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, MODID);

    public static final Map<Contam, RegistryObject<ContamBlock>> CONTAM = new EnumMap<>(Contam.class);
    public static final Map<Contam, RegistryObject<Item>> CONTAM_ITEMS = new EnumMap<>(Contam.class);

    static {
        for (Contam c : Contam.values()) {
            RegistryObject<ContamBlock> b = BLOCKS.register("contam_" + c.id, () -> new ContamBlock(c));
            CONTAM.put(c, b);
            CONTAM_ITEMS.put(c, ITEMS.register("contam_" + c.id, () -> new ContamItem(b.get(), new Item.Properties())));
        }
    }

    public static final RegistryObject<CreativeModeTab> TAB = TABS.register("zone", () -> CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0)
            .title(Component.literal("Мир Зоны"))
            .icon(() -> new ItemStack(CONTAM_ITEMS.get(Contam.RAD).get()))
            .displayItems((p, out) -> { for (Contam c : Contam.values()) out.accept(CONTAM_ITEMS.get(c).get()); })
            .build());

    public StalZone() {
        IEventBus mod = FMLJavaModLoadingContext.get().getModEventBus();
        BLOCKS.register(mod); ITEMS.register(mod); TABS.register(mod);
        ZoneConfig.init(FMLPaths.CONFIGDIR.get().resolve("stalzone.properties").toFile());
        MinecraftForge.EVENT_BUS.addListener(Dose::tick);
        MinecraftForge.EVENT_BUS.addListener(ZoneGen::chunkLoad);
        MinecraftForge.EVENT_BUS.addListener(ZoneGen::serverTick);
        MinecraftForge.EVENT_BUS.addListener(ZoneGen::aboutToStart);
        MinecraftForge.EVENT_BUS.addListener(ZoneGen::stopped);
        MinecraftForge.EVENT_BUS.addListener(ZoneCommand::register);
        if (net.minecraftforge.fml.loading.FMLEnvironment.dist == net.minecraftforge.api.distmarker.Dist.CLIENT) {
            ru.tvink.stalzone.client.SuitMeshClient.init(mod);
            ru.tvink.stalzone.client.WindClient.init();
        }
    }

    public static boolean isContamItem(ItemStack s) { return s.getItem() instanceof ContamItem; }
}
