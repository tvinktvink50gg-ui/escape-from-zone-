package ru.tvink.stallean.client;

import com.mojang.blaze3d.platform.InputConstants;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.client.event.RegisterKeyMappingsEvent;
import net.minecraftforge.client.event.ViewportEvent;
import net.minecraftforge.client.settings.KeyConflictContext;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import net.minecraftforge.fml.util.ObfuscationReflectionHelper;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stallean.Lean;
import ru.tvink.stallean.Leaner;
import ru.tvink.stallean.Net;

import java.lang.reflect.Field;

/**
 * Клавиши: держать Q — влево, E — вправо (меняются в управлении).
 * На этих же клавишах по умолчанию «выбросить» и «инвентарь», поэтому: коротко нажал и отпустил — как раньше, держишь — выглядываешь.
 * С пушкой в руках Q её не выбрасывает (выбросить — из инвентаря).
 */
public final class Keys {
    private Keys() {}
    static final int TAP = 4;                                                     // тиков: короче — обычное нажатие
    static final KeyMapping LEFT = key("left", 81), RIGHT = key("right", 69);
    static KeyMapping key(String n, int k) { return new KeyMapping("key.stallean." + n, KeyConflictContext.IN_GAME, InputConstants.Type.KEYSYM, k, "key.categories.stallean"); }
    static final Field CLICKS = ObfuscationReflectionHelper.findField(KeyMapping.class, "f_90818_");
    static int heldL, heldR, sent;
    static Field armsLean;

    public static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterKeyMappingsEvent e) -> { e.register(LEFT); e.register(RIGHT); });
        MinecraftForge.EVENT_BUS.addListener(EventPriority.HIGHEST, Keys::tick);
        MinecraftForge.EVENT_BUS.addListener(Keys::angles);
        MinecraftForge.EVENT_BUS.addListener(Keys::frame);
        MinecraftForge.EVENT_BUS.addListener(Keys::rise);
    }

    /** встаёт с земли (секунду): шаг еле-еле, ни бега, ни прыжка */
    static int up;
    static void rise(net.minecraftforge.client.event.MovementInputUpdateEvent e) {
        var p = e.getEntity(); if (p.getPose() == net.minecraft.world.entity.Pose.SWIMMING && !p.isInWater() && p.isAlive()) { up = 19; return; } if (up <= 0) return;
        if (--up < 0 || p.isInWater() || p.isPassenger() || p.isSpectator() || p.getAbilities().flying) { up = 0; return; }
        float k = up > 11 ? .12f : .12f + .55f * (11 - up) / 11f; var i = e.getInput(); i.forwardImpulse *= k; i.leftImpulse *= k; i.jumping = false; p.setSprinting(false);
    }

    static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        Minecraft mc = Minecraft.getInstance();
        LocalPlayer p = mc.player;
        if (p == null || mc.getConnection() == null || !Net.CH.isRemotePresent(mc.getConnection().getConnection())) return;   // на сервере мода нет — клавиши как обычно
        heldL = side(LEFT, mc.options.keyDrop, heldL, gun(p.getMainHandItem()));
        heldR = side(RIGHT, mc.options.keyInventory, heldR, false);
        int w = heldL == heldR ? 0 : lean(heldL, LEFT, mc.options.keyDrop, gun(p.getMainHandItem())) ? -1 : lean(heldR, RIGHT, mc.options.keyInventory, false) ? 1 : 0;
        if (mc.screen != null) w = 0;
        ((Leaner) p).stallean$want(w);
        if (w != sent) { sent = w; Net.CH.sendToServer(new Net.Want(w)); }
    }
    /** сколько тиков держат; нажатия чужой клавиши на той же кнопке придерживаем и отдаём, если отпустили быстро */
    static int side(KeyMapping k, KeyMapping other, int held, boolean mute) {
        boolean same = k.getKey().equals(other.getKey()) && other.getKeyConflictContext().conflicts(k.getKeyConflictContext());
        if (k.isDown()) {
            if (same) clicks(other, 0);
            return held + 1;
        }
        if (same && Minecraft.getInstance().screen == null) {
            boolean tapped = held > 0 && held <= TAP;
            if (held > 0 || mute) clicks(other, tapped && !mute ? 1 : 0);          // нажал и отпустил между тиками — held = 0, нажатие уже там
        }
        return 0;
    }
    static boolean lean(int held, KeyMapping k, KeyMapping other, boolean now) { return held > (now || !k.getKey().equals(other.getKey()) ? 0 : 2); }
    static void clicks(KeyMapping k, int n) { try { CLICKS.setInt(k, n); } catch (IllegalAccessException ignored) {} }
    static boolean gun(ItemStack st) {
        ResourceLocation id = st.isEmpty() ? null : ForgeRegistries.ITEMS.getKey(st.getItem());
        return id != null && id.getNamespace().equals("tacz") && id.getPath().contains("gun");
    }

    public static void sync(int id, int side) {
        Minecraft mc = Minecraft.getInstance();
        Entity e = mc.level == null ? null : mc.level.getEntity(id);
        if (e instanceof Leaner l && e != mc.player) l.stallean$want(side);
    }

    static void angles(ViewportEvent.ComputeCameraAngles e) {
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || e.getCamera().isDetached() || e.getCamera().getEntity() != mc.player) return;
        float v = Lean.value(mc.player, (float) e.getPartialTick());
        if (v != 0) e.setRoll(e.getRoll() + v * Lean.ROLL);
    }
    /** рукам (stalarms) — тоже */
    static void frame(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return;
        var p = Minecraft.getInstance().player;
        if (armsLean == null && !armsMissing) {
            if (!ModList.get().isLoaded("stalarms")) return;
            try { armsLean = Class.forName("ru.tvink.stalarms.Motion").getField("leanIn"); } catch (Throwable t) { armsMissing = true; }
        }
        if (armsMissing || armsLean == null) return;
        try { armsLean.setFloat(null, p == null ? 0 : Lean.value(p, Minecraft.getInstance().getFrameTime())); } catch (IllegalAccessException ignored) {}
    }
    static boolean armsMissing;
}
