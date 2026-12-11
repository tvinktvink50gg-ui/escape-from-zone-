package ru.tvink.stalmil;

import net.minecraft.core.registries.Registries;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.CreativeModeTab;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import net.minecraftforge.fml.DistExecutor;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.registries.DeferredRegister;
import net.minecraftforge.registries.ForgeRegistries;
import net.minecraftforge.registries.RegistryObject;

import java.util.ArrayList;
import java.util.List;

/** Военные костюмы Зоны: цельные 3D-модели, тело игрока внутри костюма скрыто. */
@Mod("stalmil")
public class StalMil {
    static final DeferredRegister<Item> ITEMS = DeferredRegister.create(ForgeRegistries.ITEMS, "stalmil");
    static final DeferredRegister<CreativeModeTab> TABS = DeferredRegister.create(Registries.CREATIVE_MODE_TAB, "stalmil");
    static final List<RegistryObject<Item>> ALL = new ArrayList<>();

    static RegistryObject<Item> suit(String id, MilSuit.Cls c) {
        RegistryObject<Item> r = ITEMS.register(id, () -> new MilSuit(id, c));
        ALL.add(r); return r;
    }

    static {   // список костюмов: stalmil/suits.txt (копия assets/stalmil/suits.txt вне assets: сервер получает большие jar без assets/)
        var in0 = StalMil.class.getResourceAsStream("/stalmil/suits.txt");
        if (in0 == null) in0 = StalMil.class.getResourceAsStream("/assets/stalmil/suits.txt");
        try (var in = in0;
             var r = new java.io.BufferedReader(new java.io.InputStreamReader(in, java.nio.charset.StandardCharsets.UTF_8))) {
            for (String line; (line = r.readLine()) != null; ) {
                String[] a = line.trim().split("\\s+");
                if (a.length >= 2 && !a[0].startsWith("#")) suit(a[0], MilSuit.Cls.valueOf(a[1].toUpperCase()));
            }
        } catch (Exception e) { throw new RuntimeException("stalmil: suits.txt", e); }
    }

    static final RegistryObject<CreativeModeTab> TAB = TABS.register("suits", () -> builder()
            .title(Component.translatable("itemGroup.stalmil"))
            .icon(() -> new ItemStack(ALL.get(Math.min(3, ALL.size() - 1)).get()))
            .displayItems((p, out) -> { for (RegistryObject<Item> r : ALL) out.accept(r.get()); })
            .build());

    static CreativeModeTab.Builder builder() {   // builder() добавляет Forge — в ванильных классах её нет
        try { return (CreativeModeTab.Builder) CreativeModeTab.class.getMethod("builder").invoke(null); }
        catch (Exception e) { return CreativeModeTab.builder(CreativeModeTab.Row.TOP, 0); }
    }

    public StalMil() {
        IEventBus bus = FMLJavaModLoadingContext.get().getModEventBus();
        ITEMS.register(bus); TABS.register(bus);
        // Слушатели подключаем после загрузки всех модов: stalzone вешает свой pre тоже на LOWEST,
        // а при равном приоритете Forge вызывает в порядке регистрации — наш должен идти последним.
        bus.addListener((net.minecraftforge.fml.event.lifecycle.FMLLoadCompleteEvent e) ->
                DistExecutor.unsafeRunWhenOn(Dist.CLIENT, () -> () -> {
                    MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.LOWEST, MilClient::pre);
                    MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.LOWEST, MilClient::post);
                    MinecraftForge.EVENT_BUS.addListener(net.minecraftforge.eventbus.api.EventPriority.LOW, MilClient::arm);
                }));
    }
}
