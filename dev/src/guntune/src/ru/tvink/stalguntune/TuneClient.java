package ru.tvink.stalguntune;

import com.mojang.blaze3d.platform.InputConstants;
import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.item.IGun;
import com.tacz.guns.client.resource.index.ClientGunIndex;
import com.tacz.guns.resource.modifier.AttachmentPropertyManager;
import com.tacz.guns.resource.pojo.data.gun.GunData;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;


import java.util.HashMap;
import java.util.Map;

public class TuneClient {
    static final KeyMapping KEY = new KeyMapping("Настройка оружия (творческий)", InputConstants.Type.KEYSYM, 75, "Оружие Зоны");
    static final Map<String, float[]> TUNED = new HashMap<>(), ORIG = new HashMap<>();
    static int tick;

    static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterKeyMappingsEvent e) -> e.register(KEY));
        MinecraftForge.EVENT_BUS.addListener(TuneClient::onTick);
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.client.event.ClientPlayerNetworkEvent.LoggingOut e) -> { TUNED.clear(); ORIG.clear(); });
    }

    static GunData client(String gun) {
        return TimelessAPI.getClientGunIndex(new ResourceLocation(gun)).map(ClientGunIndex::getGunData).orElse(null);
    }

    static void sync(String gun, float[] v, float[] orig) {
        TUNED.put(gun, v); ORIG.put(gun, orig);
        for (GunData d : StalGunTune.all(gun, client(gun))) if (!Values.same(Values.read(d), v)) Values.apply(d, v);
        refresh();
        if (Minecraft.getInstance().screen instanceof TuneScreen t && t.gun.equals(gun)) t.load();
    }

    static void refresh() {
        var p = Minecraft.getInstance().player;
        if (p != null && IGun.getIGunOrNull(p.getMainHandItem()) != null) AttachmentPropertyManager.postChangeEvent(p, p.getMainHandItem());
    }

    static void onTick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null) return;
        if (++tick % 100 == 0) {                 // TACZ мог перечитать паки — вернуть настроенное
            boolean ch = false;
            for (var en : TUNED.entrySet()) {
                for (GunData d : StalGunTune.all(en.getKey(), client(en.getKey())))
                    if (!Values.same(Values.read(d), en.getValue())) { Values.apply(d, en.getValue()); ch = true; }
            }
            if (ch) refresh();
        }
        while (KEY.consumeClick()) {
            if (mc.screen != null) continue;
            IGun g = IGun.getIGunOrNull(mc.player.getMainHandItem());
            if (g == null) { mc.player.displayClientMessage(Component.literal("Возьми пушку в руку"), true); continue; }
            if (!mc.player.isCreative()) { mc.player.displayClientMessage(Component.literal("Настройка оружия — только в творческом режиме"), true); continue; }
            var c = mc.getConnection();
            if (c == null || !StalGunTune.CH.isRemotePresent(c.getConnection())) {
                mc.player.displayClientMessage(Component.literal("На сервере нет мода «Настройка оружия Зоны»"), true); continue;
            }
            mc.setScreen(new TuneScreen(g.getGunId(mc.player.getMainHandItem()).toString(), mc.player.getMainHandItem().getHoverName()));
        }
    }
}
