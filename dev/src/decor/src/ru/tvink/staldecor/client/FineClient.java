package ru.tvink.staldecor.client;

import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.Direction;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import ru.tvink.staldecor.*;

import java.util.*;

/** Точная установка: призрак в прицеле, прилипание к стене и потолку, поворот, сдвиг стрелками, закрепление. */
public final class FineClient {
    private FineClient() {}
    /** что рисовать призраком: грани вещи с поворотом yaw (шаги по 2,5°), начало — в нуле */
    public interface Ghost { Iterable<BakedQuad> quads(ItemStack s, int yaw, int kind); }
    public static final Map<Class<? extends Item>, Ghost> GHOSTS = new HashMap<>();
    public static final KeyMapping MODE = new KeyMapping("Точно или по сетке", 86, "Декор Зоны"), LOCK = new KeyMapping("Закрепить призрак", 66, "Декор Зоны");
    private static final Map<Item, Boolean> ON = new HashMap<>(); private static int turn, dx, dy, dz, kind; private static boolean down; private static Fine.Put lock; private static Item last;

    static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((RegisterKeyMappingsEvent e) -> { e.register(MODE); e.register(LOCK); });
        var b = MinecraftForge.EVENT_BUS; b.addListener(FineClient::click); b.addListener(FineClient::wheel); b.addListener(FineClient::key); b.addListener(FineClient::ghost); b.addListener(FineClient::tick);
        GHOSTS.put(DecorItem.class, (s, yaw, k) -> { List<BakedQuad> o = new ArrayList<>(); for (var x : DecorModel.quads(new Geo.Key(((DecorItem) s.getItem()).t.id(), Math.floorMod(Math.round(yaw / 2f), 72), -8, 0, -8, DecorItem.bend(s))).entrySet()) for (BakedQuad q : x.getValue()) o.add(DecorModel.move(q, Geo.cx(x.getKey()), Geo.cy(x.getKey()), Geo.cz(x.getKey()))); return o; });
    }
    /** вещь в руке: своя или взятая перестановщиком */
    private record Hand(ItemStack s, Fine f, Fine.Took took) {}
    private static Hand hand() { var p = Minecraft.getInstance().player; if (p == null || !p.getAbilities().instabuild) return null; ItemStack h = p.getMainHandItem(); Fine.Took t = Mover.held(h); ItemStack s = t == null ? h : t.stack(); return s.getItem() instanceof Fine f ? new Hand(s, f, t) : null; }
    public static boolean on(Item i) { return i instanceof Fine f && ON.getOrDefault(i, !f.grid()); }
    private static boolean on(Hand h) { return h != null && (h.took != null || on(h.s.getItem())); }

    /** место вещи: в прицел, у стены — спиной к ней, под потолком — вплотную снизу */
    private static Fine.Put aim(Hand h) {
        var mc = Minecraft.getInstance(); if (lock != null) return new Fine.Put(lock.x() + dx, lock.y() + dy, lock.z() + dz, Math.floorMod(lock.yaw() + turn, Fine.TURN), kind(h));
        if (!(mc.hitResult instanceof BlockHitResult r) || r.getType() == HitResult.Type.MISS || mc.player == null) return null; Vec3 v = r.getLocation(); Direction d = r.getDirection(); float[] b = h.f.box(h.s); double x = v.x * 16, y = v.y * 16, z = v.z * 16; int yaw;
        if (d.getAxis().isHorizontal()) { yaw = Math.floorMod(Math.round((180 - d.getOpposite().toYRot()) / 2.5f), Fine.TURN) + turn; x -= d.getStepX() * b[2]; z -= d.getStepZ() * b[2]; y = h.f.hangs() ? y - (b[1] + b[4]) / 2 : Math.floor(v.y) * 16; }
        else { yaw = (h.took != null ? h.took.yaw() : Math.round((180 - mc.player.getYRot()) / 15) * 6) + turn; if (d == Direction.DOWN) y -= b[4]; }
        return new Fine.Put((int) Math.round(x) + dx, (int) Math.round(y) + dy, (int) Math.round(z) + dz, Math.floorMod(yaw, Fine.TURN), kind(h));
    }
    private static int kind(Hand h) { return Math.floorMod((h.took != null ? h.took.kind() : 0) + kind, h.f.kinds()); }

    private static void click(InputEvent.InteractionKeyMappingTriggered e) {
        var mc = Minecraft.getInstance(); if (mc.player == null || !mc.player.getAbilities().instabuild) return; Hand h = hand(); boolean mover = mc.player.getMainHandItem().getItem() instanceof Mover; BlockHitResult r = mc.hitResult instanceof BlockHitResult q && q.getType() != HitResult.Type.MISS ? q : null;
        if (e.isUseItem() && e.getHand() == net.minecraft.world.InteractionHand.MAIN_HAND) {
            if (on(h)) { e.setCanceled(true); Fine.Put p = aim(h); if (p == null || down) { e.setSwingHand(false); return; } down = true; StalDecor.NET.sendToServer(p); if (h.took != null) reset(); else if (lock != null) { lock = null; dx = dy = dz = 0; } }
            else if (mover) { e.setCanceled(true); if (r == null || down) { e.setSwingHand(false); return; } down = true; reset(); StalDecor.NET.sendToServer(new Fine.Take(r.getBlockPos(), r.getLocation(), 0)); }
        } else if (e.isAttack() && mover) { e.setCanceled(true); if (down) { e.setSwingHand(false); return; } down = true; if (h != null) { StalDecor.NET.sendToServer(new Fine.Take(mc.player.blockPosition(), Vec3.ZERO, 2)); reset(); } else if (r != null) StalDecor.NET.sendToServer(new Fine.Take(r.getBlockPos(), r.getLocation(), 1)); }
    }
    private static void reset() { turn = dx = dy = dz = 0; kind = 0; lock = null; }
    private static void tick(TickEvent.ClientTickEvent e) {
        var mc = Minecraft.getInstance(); if (e.phase != TickEvent.Phase.END || mc.player == null) return; if (!mc.options.keyUse.isDown() && !mc.options.keyAttack.isDown()) down = false;
        Hand h = hand(); Item i = h == null ? null : h.s.getItem(); if (i != last) { last = i; dx = dy = dz = 0; kind = 0; lock = null; }
        while (MODE.consumeClick()) if (h != null && h.took == null) { ON.put(i, !on(i)); lock = null; mc.player.displayClientMessage(Component.literal(on(i) ? "Декор: точно в прицел" : "Декор: по сетке"), true); }
        while (LOCK.consumeClick()) if (on(h)) { if (lock != null) { lock = null; dx = dy = dz = 0; mc.player.displayClientMessage(Component.literal("Призрак снова ходит за прицелом"), true); } else { lock = aim(h); if (lock != null) { turn = dx = dy = dz = 0; mc.player.displayClientMessage(Component.literal("Закреплено: двигай стрелками, ПКМ — поставить, B — отпустить"), true); } } }
    }
    private static void say(Hand h) { Fine.Put p = aim(h); if (p == null) return; float a = p.yaw() * 2.5f; String s = "Поворот " + (a % 1 == 0 ? String.valueOf((int) a) : String.valueOf(a)) + "° · сдвиг " + dx + ", " + dz + " · высота " + (dy > 0 ? "+" : "") + dy + (h.f.kinds() > 1 ? " · вид " + (kind(h) + 1) + " из " + h.f.kinds() : "") + (lock != null ? " · закреплено" : ""); Minecraft.getInstance().player.displayClientMessage(Component.literal(s), true); }
    private static void wheel(InputEvent.MouseScrollingEvent e) {
        Hand h = hand(); if (!on(h) || Minecraft.getInstance().screen != null) return; int d = e.getScrollDelta() > 0 ? 1 : -1; if (Screen.hasShiftDown()) turn = Math.floorMod(turn + d * (Screen.hasAltDown() ? 2 : 6), Fine.TURN); else if (Screen.hasControlDown()) dy += d; else if (Screen.hasAltDown() && h.f.kinds() > 1) kind += d; else return; say(h); e.setCanceled(true);
    }
    /** стрелки — относительно взгляда */
    private static void key(InputEvent.Key e) {
        if (e.getAction() == 0 || Minecraft.getInstance().screen != null) return; int k = e.getKey(); if (k < 262 || k > 268) return; Hand h = hand(); if (!on(h)) return; int n = Screen.hasShiftDown() ? 4 : 1; Direction f = Minecraft.getInstance().player.getDirection(), m = null;
        switch (k) { case 265 -> m = f; case 264 -> m = f.getOpposite(); case 262 -> m = f.getClockWise(); case 263 -> m = f.getCounterClockWise(); case 266 -> dy += n; case 267 -> dy -= n; case 268 -> { turn = dx = dy = dz = 0; } default -> {} } if (m != null) { dx += m.getStepX() * n; dz += m.getStepZ() * n; } say(h);
    }
    private static void ghost(RenderLevelStageEvent e) {
        if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) return; Hand h = hand(); if (!on(h)) return; Fine.Put p = aim(h); Ghost g = GHOSTS.get(h.s.getItem().getClass()); if (p == null || g == null) return; var mc = Minecraft.getInstance(); PoseStack s = e.getPoseStack(); Vec3 c = e.getCamera().getPosition(); s.pushPose(); s.translate(p.x() / 16. - c.x, p.y() / 16. - c.y, p.z() / 16. - c.z);
        var buf = mc.renderBuffers().bufferSource(); VertexConsumer v = buf.getBuffer(RenderType.translucent()); float r = lock != null ? 1 : .8f, gr = 1, bl = lock != null ? .7f : .8f; int[] lt = {0xF000F0, 0xF000F0, 0xF000F0, 0xF000F0}; float[] w = {1, 1, 1, 1}; for (BakedQuad q : g.quads(h.s, p.yaw(), p.kind())) v.putBulkData(s.last(), q, w, r, gr, bl, .72f, lt, OverlayTexture.NO_OVERLAY, true);
        buf.endBatch(RenderType.translucent()); if (lock != null) { VertexConsumer ln = buf.getBuffer(RenderType.lines()); for (int a = 0; a < 3; a++) { double n = .6; LevelRenderer.renderLineBox(s, ln, new AABB(a == 0 ? -n : 0, a == 1 ? -n : 0, a == 2 ? -n : 0, a == 0 ? n : 0, a == 1 ? n : 0, a == 2 ? n : 0), a == 0 ? 1 : .3f, a == 1 ? 1 : .3f, a == 2 ? 1 : .3f, 1); } buf.endBatch(RenderType.lines()); } s.popPose();
    }
}
