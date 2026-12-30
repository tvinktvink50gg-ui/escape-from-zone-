package ru.tvink.staledit.client;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.*;
import java.io.ByteArrayOutputStream;
import java.util.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.*;
import net.minecraft.core.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import org.joml.Matrix4f;
import ru.tvink.staledit.*;

/** Редактор у игрока: что выбрано, мышь, клавиши, призрак и рамки */
public final class Ed {
    enum Tool { HOUSE, LAND, DECOR, LOCKS, LOOT, RAID, BLOCK, NONE }
    static boolean on, fill = true, ground; static int undo, redo; static CompoundTag menu = new CompoundTag();
    // выделение и перенос
    static BlockPos a, b, ca, cb; static BitSet foot; static int count; static Ghost ghost; static boolean moving, frozen; static int rot, dx, dy, dz; static BlockPos stop; private static final ByteArrayOutputStream PART = new ByteArrayOutputStream(); private static List<int[]> edge = List.of();
    // земля и стройка
    static final String[] LAND = {"Поднять / опустить", "Сгладить", "Выровнять", "Покрасить"}, BUILD = {"Залить коробку", "Стены по краю", "Заменить такие же"}; static int land, radius = 5, build; static BlockState mat = Blocks.GRASS_BLOCK.defaultBlockState(); static BlockPos corner; static boolean cut; private static boolean down, stroke; private static int beat, sink; private static BlockPos still; private static float sy, sp;
    static float speed = .08f;
    static Minecraft mc() { return Minecraft.getInstance(); }
    static CompoundTag tag() { return new CompoundTag(); }
    static CompoundTag at(BlockPos p) { CompoundTag t = tag(); t.putLong("p", p.asLong()); return t; }

    static Tool tool() {
        if (mc().player == null) return Tool.NONE; ItemStack s = mc().player.getMainHandItem(); if (s.isEmpty()) return Tool.NONE; if (s.is(StalEdit.HOUSE.get())) return Tool.HOUSE; if (s.is(StalEdit.LAND.get())) return Tool.LAND;
        return switch (BuiltInRegistries.ITEM.getKey(s.getItem()).toString()) { case "stalloot:locks" -> Tool.LOCKS; case "stalloot:placer" -> Tool.LOOT; case "stalraid:tablet" -> Tool.RAID; case "staldecor:mover" -> Tool.DECOR; default -> Mods.fine(s) ? Tool.DECOR : s.getItem() instanceof BlockItem ? Tool.BLOCK : Tool.NONE; };
    }
    static void slot(int i) { mc().player.getInventory().selected = i; }

    // ------------------------------------------------------------------ с сервера
    public static void on(String k, CompoundTag t) {
        switch (k) {
            case "mode" -> { boolean n = t.getBoolean("on"); if (n) { reset(); on = StalEdit.self = true; slot(0); fly(); mc().setScreen(null); } else { on = StalEdit.self = false; reset(); mc().player.getAbilities().setFlyingSpeed(.05f); mc().player.noPhysics = false; if (t.contains("sel")) slot(Math.max(0, Math.min(8, t.getInt("sel")))); if (mc().screen instanceof Menu) mc().setScreen(null); } }
            case "sel" -> { if (!t.contains("a")) { a = b = null; foot = null; edge = List.of(); if (!moving || ghost == null) drop(false); return; } a = BlockPos.of(t.getLong("a")); b = BlockPos.of(t.getLong("b")); foot = t.contains("f") ? BitSet.valueOf(t.getLongArray("f")) : null; count = t.getInt("n"); ca = cb = null; edges(); }
            case "clip" -> { if (t.getInt("i") == 0) PART.reset(); PART.writeBytes(t.getByteArray("b")); if (t.getInt("i") < t.getInt("n") - 1) return; try { Clip c = Clip.unpack(PART.toByteArray()); if (ghost != null) ghost.close(); ghost = new Ghost(c); moving = t.getBoolean("move"); rot = dx = dy = dz = 0; frozen = false; stop = null; slot(0); } catch (Exception e) { StalEdit.LOG.error("[редактор] призрак", e); } PART.reset(); }
            case "free" -> { drop(false); Mods.raid(); }
            case "hist" -> { undo = t.getInt("u"); redo = t.getInt("r"); Mods.raid(); }
            case "menu" -> { menu = t; undo = t.getInt("u"); redo = t.getInt("r"); }
            default -> { }
        }
    }
    static void reset() { a = b = ca = cb = corner = null; foot = null; edge = List.of(); drop(false); undo = redo = 0; stroke = false; }
    static void drop(boolean tell) { if (ghost != null) { ghost.close(); ghost = null; if (tell) Net.send("drop", tag()); } moving = frozen = false; stop = null; }
    static void fly() { mc().player.getAbilities().setFlyingSpeed(speed); }

    // ------------------------------------------------------------------ прицел
    static boolean source(BlockPos p) { return moving && a != null && p.getX() >= a.getX() && p.getX() <= b.getX() && p.getY() >= a.getY() && p.getY() <= b.getY() && p.getZ() >= a.getZ() && p.getZ() <= b.getZ() && in(p.getX(), p.getZ()); }
    static boolean in(int x, int z) { return foot == null || foot.get((z - a.getZ()) * (b.getX() - a.getX() + 1) + x - a.getX()); }
    /** луч до 220 блоков; free — сквозь траву, листву и сам переносимый дом */
    static BlockHitResult ray(boolean free) {
        var mc = mc(); if (mc.player == null || mc.level == null) return null; Vec3 e = mc.gameRenderer.getMainCamera().getPosition(), v = mc.player.getViewVector(1), z = e.add(v.scale(220)); return BlockGetter.traverseBlocks(e, z, mc.level, (l, p) -> { BlockState s = l.getBlockState(p); if (s.isAir() || free && (Kind.soft(s) || source(p))) return null; return l.clipWithInteractionOverride(e, z, p, s.getShape(l, p), s); }, l -> null);
    }
    /** угол повёрнутого призрака */
    static BlockPos origin() {
        Clip c = ghost.c; if (!frozen) { BlockHitResult r = ray(true); Vec3 q = mc().gameRenderer.getMainCamera().getPosition().add(mc().player.getViewVector(1).scale(30)); stop = r == null ? BlockPos.containing(q) : r.getBlockPos().relative(r.getDirection()); } return new BlockPos(stop.getX() - c.rx(rot) / 2 + dx, stop.getY() - c.by + dy, stop.getZ() - c.rz(rot) / 2 + dz);
    }

    // ------------------------------------------------------------------ мышь
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void click(InputEvent.InteractionKeyMappingTriggered e) {
        if (!on) return; Tool t = tool(); boolean alt = Screen.hasAltDown(), use = e.isUseItem(), hit = e.isAttack(); if (use && e.getHand() != net.minecraft.world.InteractionHand.MAIN_HAND) return;
        if (e.isPickBlock()) { BlockHitResult r = ray(false); if (r == null) return; if (t == Tool.LAND) { BlockState s = mc().level.getBlockState(r.getBlockPos()); if (Kind.ground(s) || s.isCollisionShapeFullBlock(mc().level, r.getBlockPos())) { mat = s; land = 3; } stop(e); } else if (t == Tool.LOCKS) { lock(r, "take"); stop(e); } return; }
        switch (t) {
            case HOUSE -> { stop(e); if (down) return; down = true; if (hit) { if (ghost != null) { drop(true); say("§7Отпущено"); return; } BlockHitResult r = ray(false); if (r == null) return; if (alt) { ca = r.getBlockPos(); box(); } else { CompoundTag n = at(r.getBlockPos()); n.putBoolean("add", Screen.hasControlDown()); Net.send("pick", n); } } else { if (ghost != null) { put(); return; } if (alt) { BlockHitResult r = ray(false); if (r != null) { cb = r.getBlockPos(); box(); } } else if (a == null) say("§eСначала ЛКМ по дому"); else grab(false); } }
            case LAND -> stop(e);
            case LOCKS -> { stop(e); if (down) return; down = true; BlockHitResult r = ray(false); if (r == null) { if (use) Net.send("rooms", tag()); return; } lock(r, hit ? "un" : alt ? "open" : "set"); }
            case BLOCK -> { if (corner != null || alt) { stop(e); if (down) return; down = true; BlockHitResult r = ray(false); if (r == null) return; if (corner != null && cut != hit) { corner = null; return; } BlockPos p = use && build != 2 && !mc().level.getBlockState(r.getBlockPos()).canBeReplaced() ? r.getBlockPos().relative(r.getDirection()) : r.getBlockPos(); if (use && build == 2) { send(p, p, 2, r); return; } if (corner == null) { corner = p; cut = hit; } else { send(corner, p, hit ? 3 : build, r); corner = null; } } }
            default -> { }
        }
    }
    private static void stop(InputEvent.InteractionKeyMappingTriggered e) { e.setCanceled(true); e.setSwingHand(false); }
    static void lock(BlockHitResult r, String how) { CompoundTag n = at(r.getBlockPos()); n.putString("how", how); Net.send("lock", n); }
    static void send(BlockPos p, BlockPos q, int m, BlockHitResult r) { CompoundTag n = at(p); n.putLong("q", q.asLong()); n.putInt("m", m); n.putString("f", r.getDirection().getName()); Net.send("fill", n); }
    static void box() { if (ca == null && cb == null) return; CompoundTag n = tag(); n.putLong("a", (ca == null ? cb : ca).asLong()); n.putLong("b", (cb == null ? ca : cb).asLong()); BlockPos x = ca, y = cb; Net.send("box", n); ca = x; cb = y; }
    static void grab(boolean copy) { if (a == null || ghost != null) return; CompoundTag n = tag(); n.putBoolean("copy", copy); n.putBoolean("ground", ground); Net.send("grab", n); say(copy ? "§aКопия: ПКМ — поставить" : "§aВзято: ПКМ — поставить, ЛКМ — отпустить"); }
    static void del() { if (a == null || ghost != null) return; CompoundTag n = tag(); n.putBoolean("ground", ground); Net.send("del", n); }
    static void put() { BlockPos o = origin(); CompoundTag n = tag(); n.putLong("p", o.asLong()); n.putInt("k", rot); n.putBoolean("fill", fill); Net.send("place", n); }
    static void say(String s) { if (mc().player != null) mc().player.displayClientMessage(net.minecraft.network.chat.Component.literal(s), true); }

    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void wheel(InputEvent.MouseScrollingEvent e) {
        if (!on || mc().screen != null) return; Tool t = tool(); int d = e.getScrollDelta() > 0 ? 1 : -1; boolean c = Screen.hasControlDown(), alt = Screen.hasAltDown(); if (Screen.hasShiftDown()) sink = 14; CompoundTag n = tag();
        if (t == Tool.HOUSE && ghost != null) { if (c) dy += d; else rot = rot + (d > 0 ? 1 : 3) & 3; }
        else if (t == Tool.HOUSE && c && a != null) face(d);
        else if (t == Tool.LAND && c) radius = Math.max(0, Math.min(24, radius + d)); else if (t == Tool.LAND && alt) land = Math.floorMod(land - d, 4);
        else if ((t == Tool.LOCKS || t == Tool.LOOT) && alt) { n.putInt("d", d > 0 ? -1 : 1); Net.send("cyc", n); }
        else if (t == Tool.RAID && alt) Mods.tablet(d > 0 ? -1 : 1);
        else if (t == Tool.BLOCK && alt) build = Math.floorMod(build - d, 3);
        else return; e.setCanceled(true);
    }
    /** подвинуть грань коробки, в которую смотришь */
    static void face(int d) {
        Vec3 e = mc().gameRenderer.getMainCamera().getPosition(), v = mc().player.getViewVector(1); AABB q = new AABB(a, b.offset(1, 1, 1)); Direction f; boolean in = q.contains(e); if (in) f = Direction.getNearest(v.x, v.y, v.z); else { BlockHitResult r = AABB.clip(List.of(q), e, e.add(v.scale(300)), BlockPos.ZERO); if (r == null) return; f = r.getDirection(); }
        BlockPos x = a, y = b; if (f.getAxisDirection() == Direction.AxisDirection.POSITIVE) y = y.relative(f, d); else x = x.relative(f, d); if (x.getX() > y.getX() || x.getY() > y.getY() || x.getZ() > y.getZ()) return; CompoundTag n = tag(); n.putLong("a", x.asLong()); n.putLong("b", y.asLong()); Net.send("box", n);
    }

    // ------------------------------------------------------------------ клавиши
    @SubscribeEvent public static void key(InputEvent.Key e) {
        if (!on || e.getAction() == 0 || mc().screen != null || mc().player == null) return; int k = e.getKey(); boolean first = e.getAction() == 1, c = Screen.hasControlDown(), done = true; Tool t = tool(); int n = Screen.hasShiftDown() ? 5 : 1; Direction f = mc().player.getDirection(), m = null;
        if (c && k == 90) { CompoundTag q = tag(); q.putBoolean("re", Screen.hasShiftDown()); Net.send("undo", q); } else if (c && k == 89) { CompoundTag q = tag(); q.putBoolean("re", true); Net.send("undo", q); }
        else if (t == Tool.HOUSE && ghost != null && k >= 262 && k <= 268) { switch (k) { case 265 -> m = f; case 264 -> m = f.getOpposite(); case 262 -> m = f.getClockWise(); case 263 -> m = f.getCounterClockWise(); case 266 -> dy += n; case 267 -> dy -= n; default -> dx = dy = dz = rot = 0; } if (m != null) { dx += m.getStepX() * n; dz += m.getStepZ() * n; } }
        else if (!first) return;
        else if (t == Tool.HOUSE && ghost != null && k == 66) { if (frozen) { frozen = false; dx = dz = 0; } else { origin(); frozen = true; } say(frozen ? "§aЗакреплено: двигай стрелками, ПКМ — поставить" : "§7Дом снова ходит за прицелом"); }
        else if (t == Tool.HOUSE && ghost != null && k == 82) rot = rot + 1 & 3;
        else if (t == Tool.HOUSE && !c && k == 67) grab(true); else if (t == Tool.HOUSE && k == 261) del(); else if (t == Tool.HOUSE && k == 88) { drop(true); Net.send("none", tag()); }
        else if (t == Tool.BLOCK && k == 88 && corner != null) corner = null;
        else done = false;
        if (done) for (KeyMapping q : mc().options.keyMappings) if (q.matches(k, e.getScanCode())) while (q.consumeClick());
    }

    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        var mc = mc(); if (e.phase != TickEvent.Phase.END) return; while (ClientInit.KEY.consumeClick()) { if (mc.player == null) continue; if (!on) Net.send("enter", tag()); else if (mc.screen == null) mc.setScreen(new Menu()); } if (!on || mc.player == null) { if (mc.player == null && on) { on = StalEdit.self = false; reset(); } return; }
        if (sink > 0) sink--; fly(); boolean L = mc.options.keyAttack.isDown(), R = mc.options.keyUse.isDown(); if (!L && !R) down = false; Tool t = tool(); if (t != Tool.BLOCK) corner = null; if (t != Tool.HOUSE && ghost != null && mc.screen == null) drop(true); String id = Mods.placing(); if (id != null) { CompoundTag n = tag(); n.putString("id", id); Net.send("cat", n); }
        boolean w = t == Tool.LAND && mc.screen == null && (L || R); if (w && beat++ % 3 == 0) { BlockHitResult r = ray(true); boolean same = land == 0 && still != null && Math.abs(mc.player.getYRot() - sy) + Math.abs(mc.player.getXRot() - sp) < .5f; if (r != null || same) { BlockPos c = same ? still : r.getBlockPos(); if (!same) { still = c; sy = mc.player.getYRot(); sp = mc.player.getXRot(); } CompoundTag n = at(c); n.putInt("m", land); n.putInt("r", radius); n.putInt("d", L ? -1 : 1); if (land == 3) n.putInt("s", Block.getId(mat)); Net.send("land", n); stroke = true; } } if (!w) { beat = 0; still = null; if (stroke) { stroke = false; Net.send("land_end", tag()); } }
    }
    /** Shift + колесо — у декора поворот; чтобы при этом не проседать вниз */
    @SubscribeEvent public static void move(MovementInputUpdateEvent e) { if (on && sink > 0 && e.getInput().shiftKeyDown) { Vec3 v = e.getEntity().getDeltaMovement(); e.getEntity().setDeltaMovement(v.x, speed * 3, v.z); } }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { on = StalEdit.self = false; reset(); }
    @SubscribeEvent public static void hand(RenderHandEvent e) { if (on && tool() != Tool.BLOCK) e.setCanceled(true); }

    // ------------------------------------------------------------------ в мире
    /** граница пятна дома в плане */
    static void edges() { List<int[]> o = new ArrayList<>(); if (foot != null) { int w = b.getX() - a.getX() + 1, l = b.getZ() - a.getZ() + 1; for (int z = 0; z < l; z++) for (int x = 0; x < w; x++) { if (!foot.get(z * w + x)) continue; int X = a.getX() + x, Z = a.getZ() + z; if (x == 0 || !foot.get(z * w + x - 1)) o.add(new int[]{X, Z, X, Z + 1}); if (x == w - 1 || !foot.get(z * w + x + 1)) o.add(new int[]{X + 1, Z, X + 1, Z + 1}); if (z == 0 || !foot.get((z - 1) * w + x)) o.add(new int[]{X, Z, X + 1, Z}); if (z == l - 1 || !foot.get((z + 1) * w + x)) o.add(new int[]{X, Z + 1, X + 1, Z + 1}); } } edge = o; }
    @SubscribeEvent public static void world(RenderLevelStageEvent e) {
        if (!on || e.getStage() != RenderLevelStageEvent.Stage.AFTER_PARTICLES) return; var mc = mc(); Tool t = tool(); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); BlockPos o = t == Tool.HOUSE && ghost != null ? origin() : null; if (o != null) ghost.draw(ps, e.getProjectionMatrix(), o.getX() - c.x, o.getY() - c.y, o.getZ() - c.z, rot);
        ps.pushPose(); ps.translate(-c.x, -c.y, -c.z); Matrix4f m = ps.last().pose(); RenderSystem.enableBlend(); RenderSystem.defaultBlendFunc(); RenderSystem.disableCull(); RenderSystem.depthMask(false); RenderSystem.setShader(GameRenderer::getPositionColorShader); BufferBuilder q = Tesselator.getInstance().getBuilder(); q.begin(VertexFormat.Mode.QUADS, DefaultVertexFormat.POSITION_COLOR);
        if (t == Tool.HOUSE && a != null) { int col = moving && ghost != null ? 0xCF5A43 : 0x7DBE6A; double y0 = a.getY(), y1 = b.getY() + 1; if (foot != null) for (int[] s : edge) wall(q, m, s[0], s[1], s[2], s[3], y0 - .02, y1, col, .16f, .02f); else { wall(q, m, a.getX(), a.getZ(), b.getX() + 1, a.getZ(), y0, y1, col, .13f, .03f); wall(q, m, a.getX(), b.getZ() + 1, b.getX() + 1, b.getZ() + 1, y0, y1, col, .13f, .03f); wall(q, m, a.getX(), a.getZ(), a.getX(), b.getZ() + 1, y0, y1, col, .13f, .03f); wall(q, m, b.getX() + 1, a.getZ(), b.getX() + 1, b.getZ() + 1, y0, y1, col, .13f, .03f); } }
        List<AABB> boxes = new ArrayList<>(); List<Integer> cols = new ArrayList<>();
        if (t == Tool.HOUSE && a != null) { boxes.add(new AABB(a, b.offset(1, 1, 1))); cols.add(moving && ghost != null ? 0xCF5A43 : 0x7DBE6A); }
        if (o != null) { Clip k = ghost.c; boxes.add(new AABB(o, o.offset(k.rx(rot), k.sy, k.rz(rot)))); cols.add(frozen ? 0xD9A441 : 0x9FD98A); double y = o.getY() + k.by; wall(q, m, o.getX(), o.getZ(), o.getX() + k.rx(rot), o.getZ(), y, y + .06, 0xD9A441, .9f, .9f); wall(q, m, o.getX(), o.getZ() + k.rz(rot), o.getX() + k.rx(rot), o.getZ() + k.rz(rot), y, y + .06, 0xD9A441, .9f, .9f); wall(q, m, o.getX(), o.getZ(), o.getX(), o.getZ() + k.rz(rot), y, y + .06, 0xD9A441, .9f, .9f); wall(q, m, o.getX() + k.rx(rot), o.getZ(), o.getX() + k.rx(rot), o.getZ() + k.rz(rot), y, y + .06, 0xD9A441, .9f, .9f); }
        BlockHitResult r = t == Tool.LAND || t == Tool.BLOCK || t == Tool.HOUSE && ghost == null || t == Tool.LOCKS ? ray(t == Tool.LAND) : null;
        if (r != null && t == Tool.LAND) ring(q, m, r.getBlockPos(), radius + .5, land == 3 ? 0x6FA8C9 : land == 1 ? 0xE4E1D6 : land == 2 ? 0xD9A441 : 0x7DBE6A);
        if (r != null && t == Tool.HOUSE) { boxes.add(new AABB(r.getBlockPos()).inflate(.01)); cols.add(0xE4E1D6); }
        if (r != null && t == Tool.BLOCK && (corner != null || Screen.hasAltDown())) { boolean x = corner != null ? cut : false; BlockPos p = x || build == 2 || mc.level.getBlockState(r.getBlockPos()).canBeReplaced() ? r.getBlockPos() : r.getBlockPos().relative(r.getDirection()), s = corner == null ? p : corner; boxes.add(new AABB(s).minmax(new AABB(p)).inflate(.02)); cols.add(x ? 0xCF5A43 : 0x7DBE6A); }
        Tesselator.getInstance().end(); RenderSystem.depthMask(true); RenderSystem.enableCull(); RenderSystem.disableBlend(); var bs = mc.renderBuffers().bufferSource(); for (int i = 0; i < boxes.size(); i++) { int k = cols.get(i); LevelRenderer.renderLineBox(ps, bs.getBuffer(RenderType.lines()), boxes.get(i), (k >> 16 & 255) / 255f, (k >> 8 & 255) / 255f, (k & 255) / 255f, 1); } bs.endBatch(RenderType.lines()); ps.popPose();
    }
    static void wall(BufferBuilder q, Matrix4f m, double x0, double z0, double x1, double z1, double y0, double y1, int c, float lo, float hi) { v(q, m, x0, y0, z0, c, lo); v(q, m, x1, y0, z1, c, lo); v(q, m, x1, y1, z1, c, hi); v(q, m, x0, y1, z0, c, hi); }
    static void v(BufferBuilder q, Matrix4f m, double x, double y, double z, int c, float a) { q.vertex(m, (float) x, (float) y, (float) z).color(c >> 16 & 255, c >> 8 & 255, c & 255, (int) (a * 255)).endVertex(); }
    /** кольцо кисти лежит на рельефе */
    static void ring(BufferBuilder q, Matrix4f m, BlockPos c, double r, int col) {
        int n = Math.max(24, (int) (r * 8)); double[] h = new double[n + 1]; for (int i = 0; i <= n; i++) { double u = i * Math.PI * 2 / n; h[i] = top(c, c.getX() + .5 + Math.cos(u) * r, c.getZ() + .5 + Math.sin(u) * r); }
        for (int i = 0; i < n; i++) { double u = i * Math.PI * 2 / n, w = (i + 1) * Math.PI * 2 / n, x0 = c.getX() + .5 + Math.cos(u) * r, z0 = c.getZ() + .5 + Math.sin(u) * r, x1 = c.getX() + .5 + Math.cos(w) * r, z1 = c.getZ() + .5 + Math.sin(w) * r; v(q, m, x0, h[i] + .05, z0, col, .95f); v(q, m, x1, h[i + 1] + .05, z1, col, .95f); v(q, m, x1, h[i + 1] + .8, z1, col, .1f); v(q, m, x0, h[i] + .8, z0, col, .1f); }
    }
    static double top(BlockPos c, double x, double z) { BlockPos.MutableBlockPos p = BlockPos.containing(x, c.getY() + 12, z).mutable(); for (int i = 0; i < 28; i++, p.move(0, -1, 0)) if (Kind.ground(mc().level.getBlockState(p))) return p.getY() + 1; return c.getY() + 1; }
}
