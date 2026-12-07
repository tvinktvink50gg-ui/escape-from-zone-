package ru.tvink.stalsuits;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.List;

@Mod("stalsuits")
public class StalSuits {
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalsuits");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalsuits");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();

    static {
        try (BufferedReader r = new BufferedReader(new InputStreamReader(StalSuits.class.getResourceAsStream("/assets/stalsuits/suits.txt"), StandardCharsets.UTF_8))) {
            String l;
            while ((l = r.readLine()) != null) {
                String[] p = l.trim().split(" ");
                if (p.length < 2) continue;
                String id = p[0]; SuitItem.Cls c = SuitItem.Cls.valueOf(p[1].toUpperCase());
                String fl = p.length > 2 ? p[2] : ""; ALL.add(ITEMS.register(id, () -> new SuitItem(id, c, fl)));
            }
        } catch (Exception e) { throw new RuntimeException(e); }
    }

    static final RegistryObject<CreativeModeTab> TAB = TABS.register("main", () -> CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0)
            .title(Component.translatable("itemGroup.stalsuits"))
            .icon(() -> new ItemStack(ALL.get(0).get()))
            .displayItems((pa, out) -> { for (RegistryObject<Item> i : ALL) out.accept(i.get()); })
            .build());

    public StalSuits() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ITEMS.register(bus); TABS.register(bus);
    }
}
