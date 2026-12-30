package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.*;
import java.util.*;
import net.minecraft.client.*;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.player.*;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.entity.player.PlayerRenderer;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.*;
import net.minecraft.core.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import org.joml.*;
import java.lang.Math;
import ru.tvink.stalloot.*;
import ru.tvink.stalloot.gate.*;

/** Рука с ключом, картой или к кнопке: у себя — от первого лица, у других — поза руки и ключ в ней. Всё в координатах мира, чтобы ключ попадал в скважину */
public final class Reach {
    static final class R { int id, max; String kind, item; BlockPos p; double born; Vec3 tip, n; boolean lock, push, fell; int side; float seen; float t(double now) { return (float) ((now - born) / max); } }
    static final Map<Integer, R> ALL = new HashMap<>();
    static double now(float pt) { var l = Minecraft.getInstance().level; return l == null ? 0 : l.getGameTime() + pt; }
    static void on(CompoundTag t) {
        var mc = Minecraft.getInstance(); int id = t.getInt("e"); if (t.getString("k").isEmpty()) { ALL.remove(id); return; } if (mc.level == null || !(mc.level.getEntity(id) instanceof Player e)) return; R r = new R(); r.id = id; r.kind = t.getString("k"); r.item = t.getString("i"); r.p = BlockPos.of(t.getLong("p")); r.max = Math.max(1, t.getInt("t")); r.born = now(0); BlockState s = mc.level.getBlockState(r.p);
        if (s.getBlock() instanceof PanelBlock) { Direction f = s.getValue(HorizontalDirectionalBlock.FACING), d = f.getCounterClockWise(); double x = r.kind.equals("button") ? 0 : r.kind.equals("card") ? -.033 : .074, y = r.kind.equals("button") ? -.01 : -.134, z = r.kind.equals("button") ? .162 : .098; r.n = Vec3.atLowerCornerOf(f.getNormal()); r.tip = Vec3.atBottomCenterOf(r.p).add(0, .55 + y, 0).add(r.n.scale(z - .5)).add(Vec3.atLowerCornerOf(d.getNormal()).scale(x)); if (r.kind.equals("button") && mc.level.getBlockEntity(r.p) instanceof PanelBE b) b.pressed = mc.level.getGameTime() + 6; }
        else if (r.kind.equals("push")) { if (!(s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock)) return; r.push = true; double best = -9; for (int k = 0; k < 2; k++) { Vector3f n = LockClient.grip(mc.level, r.p, s, k, 0).transformDirection(0, 0, 1, new Vector3f()); double d = new Vec3(n.x, n.y, n.z).dot(e.position().subtract(Vec3.atCenterOf(r.p))); if (d > best) { best = d; r.side = k; r.n = new Vec3(n.x, n.y, n.z); } } r.tip = grip(r, 0); if (r.tip == null) return; }
        else { LockClient.Lock l = LockClient.ALL.get(r.p); if (l == null) return; r.lock = true; Vec3 c = Vec3.atCenterOf(r.p); for (int k = 0; k < 2; k++) { Matrix4f m = LockClient.mat(mc.level, l, s, k); if (m == null) continue; Vector3f n = m.transformDirection(0, 0, 1, new Vector3f()), a = r.kind.equals("card") ? m.transformPosition(.095f, .02f, .045f, new Vector3f()) : m.transformPosition(0, -.048f, .0585f, new Vector3f()); Vec3 q = new Vec3(n.x, n.y, n.z); if (r.n == null || q.dot(e.position().subtract(c)) > r.n.dot(e.position().subtract(c))) { r.n = q; r.tip = new Vec3(a.x + r.p.getX(), a.y + r.p.getY(), a.z + r.p.getZ()); } } if (r.tip == null) return; }
        ALL.put(id, r);
    }
    // ---- толкнуть дверь: рука ложится на ручку, жмёт, ведёт полотно и отпускает. Времена — в тиках от начала; сервер отпирает блок на 13-м (Rooms.PUSH)
    static boolean pushing(BlockPos p) { for (R r : ALL.values()) if (r.push && r.p.equals(p)) return true; return false; }
    static R at(BlockPos p) { for (R r : ALL.values()) if (r.p.equals(p)) return r; return null; }
    static float tick(R r, float pt) { return (float) (now(pt) - r.born); }
    /** нажата ли ручка 0…1 */
    static float press(BlockPos p, float pt) { R r = at(p); if (r == null || !r.push) return 0; float t = tick(r, pt); return s(8, 12, t) * (1 - s(19, 23, t)); }
    /** где рука держит ручку: середина рычага, в мире */
    static Vec3 grip(R r, float pt) { var w = Minecraft.getInstance().level; BlockState s = w.getBlockState(r.p); if (!(s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock)) return r.tip; boolean left = s.getValue(net.minecraft.world.level.block.DoorBlock.HINGE) == net.minecraft.world.level.block.state.properties.DoorHingeSide.LEFT ^ r.side == 1; float a = (float) Math.toRadians(38 * press(r.p, pt)), x = .075f; Vector3f v = LockClient.grip(w, r.p, s, r.side, pt).transformPosition((left ? 1 : -1) * x * (float) Math.cos(a), -x * (float) Math.sin(a), .055f, new Vector3f()); return new Vec3(v.x + r.p.getX(), v.y + r.p.getY(), v.z + r.p.getZ()); }
    static float door(R r, float pt) { var s = Minecraft.getInstance().level.getBlockState(r.p); return s.getBlock() instanceof net.minecraft.world.level.block.DoorBlock ? Swing.angle(r.p, s, pt) : 90; }
    static float hold(R r, float pt) { float t = tick(r, pt), a = door(r, pt), f = 1 - s(r.side == 1 ? 58 : 34, r.side == 1 ? 84 : 62, a); return s(0, 8, t) * f * (1 - s(36, 44, t)); }
    /** ход открывания замка 0…1, −1 — никто не открывает */
    static float opening(BlockPos p, float pt) { for (R r : ALL.values()) if (r.lock && r.p.equals(p)) return Mth.clamp(r.t(now(pt)), 0, 1); return -1; }
    static float s(float x) { x = Mth.clamp(x, 0, 1); return x * x * (3 - 2 * x); } static float s(float a, float b, float x) { return s((x - a) / (b - a)); }

    /** near: 0 — рука у пояса, 1 — у замка; out — отступ острия от скважины, м; roll — поворот ключа; dy — ход карты сверху вниз */
    static float near(R r, float q) { return r.kind.equals("button") ? s(0, .36f, q) * (1 - s(.62f, 1, q)) : s(0, .2f, q) * (1 - s(.88f, 1, q)); }
    static float out(R r, float q) { if (r.kind.equals("button")) return .10f * (1 - s(.22f, .42f, q)) - .02f * s(.42f, .5f, q) + .1f * s(.58f, .8f, q); if (r.kind.equals("card") && r.lock) return .012f; return .15f - .185f * s(.2f, .32f, q) + .2f * s(.82f, .92f, q); }
    static float roll(R r, float q) { return r.kind.equals("key") ? 90 * s(.4f, .5f, q) + 90 * s(.56f, .66f, q) : 0; }
    static float dy(R r, float q) { return r.kind.equals("card") && r.lock ? .13f - .26f * s(.3f, .52f, q) : 0; }
    static Vec3 rest(Player p, float pt, boolean fp) { Vec3 f = Vec3.directionFromRotation(0, fp ? p.getViewYRot(pt) : Mth.rotLerp(pt, p.yBodyRotO, p.yBodyRot)), d = new Vec3(-f.z, 0, f.x); return fp ? p.getEyePosition(pt).add(d.scale(.34)).add(f.scale(.3)).add(0, -.62, 0) : p.getPosition(pt).add(d.scale(.32)).add(f.scale(.22)).add(0, .8, 0); }
    static Vec3 tip(R r, Player p, float pt, boolean fp) { if (r.push) return rest(p, pt, fp).lerp(grip(r, pt), hold(r, pt)); float q = r.t(now(pt)); return rest(p, pt, fp).lerp(r.tip.add(r.n.scale(out(r, q))).add(0, dy(r, q), 0), near(r, q)); }
    static float len(R r) { var i = LootMod.LOOT.get(r.item); return i == null ? .18f : Math.max(i.get().dim[0], i.get().dim[2]) * 1.9f; }
    /** где кончик руки */
    static Vec3 hand(R r, Player p, float pt, boolean fp) { Vec3 t = tip(r, p, pt, fp); return r.push ? t.add(r.n.scale(.02)) : r.kind.equals("button") ? t.add(r.n.scale(.02)) : r.kind.equals("card") && r.lock ? t.add(r.n.scale(.07)) : t.add(r.n.scale(len(r) * .62 + .075)).add(0, -.012, 0); }

    @SubscribeEvent public static void draw(RenderLevelStageEvent e) {
        if (ALL.isEmpty() || e.getStage() != RenderLevelStageEvent.Stage.AFTER_BLOCK_ENTITIES) return; var mc = Minecraft.getInstance(); if (mc.level == null) return; float pt = e.getPartialTick(); double now = now(pt); ALL.values().removeIf(r -> r.t(now) > 1 || !(mc.level.getEntity(r.id) instanceof Player)); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); var bs = mc.renderBuffers().bufferSource();
        for (R r : ALL.values()) { Player p = (Player) mc.level.getEntity(r.id); boolean fp = p == mc.player && mc.options.getCameraType().isFirstPerson(); int light = LevelRenderer.getLightColor(mc.level, BlockPos.containing(p.getEyePosition(pt))); ps.pushPose(); ps.translate(-c.x, -c.y, -c.z); if (!r.item.isEmpty()) key(ps, bs, r, tip(r, p, pt, fp), r.t(now), light); if (fp) arm(ps, bs, light, (AbstractClientPlayer) p, r, hand(r, p, pt, true), roll(r, r.t(now)) * .45f, pt); ps.popPose(); } bs.endBatch();
    }
    static void key(PoseStack ps, MultiBufferSource bs, R r, Vec3 t, float q, int light) {
        BakedModel m = Minecraft.getInstance().getModelManager().getModel(new ModelResourceLocation(new ResourceLocation(LootMod.ID, r.item), "inventory")); float L = len(r); Vector3f x, y; Vector3f n = r.n.toVector3f(); if (r.kind.equals("card") && r.lock) { x = new Vector3f(0, 1, 0); y = new Vector3f(n).cross(0, 1, 0); } else { x = new Vector3f(n).negate(); y = r.kind.equals("card") ? new Vector3f(0, 1, 0) : new Vector3f(n).cross(0, 1, 0); y.rotateAxis((float) Math.toRadians(-roll(r, q)), x.x, x.y, x.z); }
        Vector3f z = new Vector3f(x).cross(y); Matrix4f M = new Matrix4f(x.x * L, x.y * L, x.z * L, 0, y.x * L, y.y * L, y.z * L, 0, z.x * L, z.y * L, z.z * L, 0, (float) t.x, (float) t.y, (float) t.z, 1); ps.pushPose(); ps.mulPoseMatrix(M); ps.last().normal().mul(new Matrix3f(x, y, z)); if (r.kind.equals("card") && r.lock) ps.translate(-.5, -.5, -.5); else ps.translate(-1, -.5, -.5);
        Minecraft.getInstance().getBlockRenderer().getModelRenderer().renderModel(ps.last(), bs.getBuffer(Sheets.cutoutBlockSheet()), null, m, 1, 1, 1, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, null); ps.popPose();
    }
    /** рука персонажа (или рукав костюма) от плеча к ключу */
    static void arm(PoseStack ps, MultiBufferSource bs, int light, AbstractClientPlayer p, R r, Vec3 T, float roll, float pt) {
        Vec3 f = Vec3.directionFromRotation(0, p.getViewYRot(pt)), d = new Vec3(-f.z, 0, f.x), S = p.getEyePosition(pt).add(d.scale(.36)).add(f.scale(-.12)).add(0, r.push ? -.62 : -.5, 0); Vector3f y = T.subtract(S).toVector3f().normalize(), x = new Vector3f(y).cross(0, 1, 0).normalize().negate(); x.rotateAxis((float) Math.toRadians(-roll - 20), y.x, y.y, y.z); Vector3f z = new Vector3f(x).cross(y); float k = .82f, h = Mth.clamp(((float) T.distanceTo(S) + .14f) / .75f, k, 1.7f);      // тянется от самого плеча: иначе в кадре виден срез рукава
        ps.pushPose(); ps.mulPoseMatrix(new Matrix4f(x.x * k, x.y * k, x.z * k, 0, y.x * h, y.y * h, y.z * h, 0, z.x * k, z.y * k, z.z * k, 0, (float) T.x, (float) T.y, (float) T.z, 1)); ps.last().normal().mul(new Matrix3f(x, y, z)); ps.mulPose(com.mojang.math.Axis.ZP.rotation(-.1f)); ps.translate(6 / 16f, -12.4 / 16f, 0);
        var pr = (PlayerRenderer) Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(p); if (!MinecraftForge.EVENT_BUS.post(new RenderArmEvent(ps, bs, light, p, HumanoidArm.RIGHT))) pr.renderRightHand(ps, bs, light, p); ps.popPose();
    }

    // ------------------------------------------------------------------ руки прячем, позу задаём
    static R mine() { var p = Minecraft.getInstance().player; return p == null ? null : ALL.get(p.getId()); }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void hands(RenderHandEvent e) { if (mine() != null) e.setCanceled(true); }
    @SubscribeEvent public static void outline(RenderHighlightEvent.Block e) { if (mine() != null) e.setCanceled(true); }
    static HumanoidModel.ArmPose POSE; static float part;
    static HumanoidModel.ArmPose pose() {
        if (POSE == null) try { net.minecraftforge.client.IArmPoseTransformer t = (m, ent, arm) -> { R r = ALL.get(ent.getId()); if (r == null || arm != HumanoidArm.RIGHT || !(ent instanceof Player p)) return; float a = (float) Math.toRadians(Mth.rotLerp(part, p.yBodyRotO, p.yBodyRot)); Vec3 f = new Vec3(-Math.sin(a), 0, Math.cos(a)), d = new Vec3(-f.z, 0, f.x), S = p.getPosition(part).add(d.scale(.3)).add(0, p.isCrouching() ? 1.1 : 1.32, 0), v = hand(r, p, part, false).subtract(S).normalize(); double mx = -v.dot(d), my = -v.y, mz = -v.dot(f); ModelPart q = m.rightArm; float k = Math.min(1, (r.push ? hold(r, part) : near(r, r.t(now(part)))) * 1.5f); q.xRot = Mth.lerp(k, q.xRot, (float) -Math.acos(Mth.clamp(my, -1, 1))); q.yRot = Mth.lerp(k, q.yRot, (float) Math.atan2(-mx, -mz)); q.zRot = Mth.lerp(k, q.zRot, 0); };
            POSE = (HumanoidModel.ArmPose) HumanoidModel.ArmPose.class.getMethod("create", String.class, boolean.class, net.minecraftforge.client.IArmPoseTransformer.class).invoke(null, "STALLOOT_REACH", true, t); } catch (Exception e) { POSE = HumanoidModel.ArmPose.EMPTY; } return POSE;
    }
    static final Map<Integer, ItemStack> HELD = new HashMap<>();
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void pre(RenderPlayerEvent.Pre e) { Player p = e.getEntity(); if (!ALL.containsKey(p.getId())) return; part = e.getPartialTick(); var v = p.getInventory(); HELD.put(p.getId(), v.items.get(v.selected)); v.items.set(v.selected, ItemStack.EMPTY); e.getRenderer().getModel().rightArmPose = pose(); }
    @SubscribeEvent(priority = EventPriority.LOWEST) public static void set(RenderPlayerEvent.Pre e) { if (ALL.containsKey(e.getEntity().getId())) e.getRenderer().getModel().rightArmPose = pose(); }
    @SubscribeEvent(priority = EventPriority.HIGHEST) public static void post(RenderPlayerEvent.Post e) { ItemStack s = HELD.remove(e.getEntity().getId()); if (s != null) { var v = e.getEntity().getInventory(); v.items.set(v.selected, s); } }

    // ------------------------------------------------------------------ сам подходит к замку и смотрит на него
    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END) return; R r = mine(); LocalPlayer p = Minecraft.getInstance().player; if (r == null || Minecraft.getInstance().isPaused()) return;
        if (r.push) { float t = tick(r, 0), v = r.side == 1 ? .055f * s(15, 20, t) * (1 - s(30, 37, t)) : -.05f * s(12, 15, t) * (1 - s(21, 26, t)); if (v != 0) p.move(MoverType.SELF, r.n.scale(-v)); if (t < 34) p.setDeltaMovement(0, p.getDeltaMovement().y, 0); return; }      // шаг за дверью или назад, чтобы не задела
        float q = r.t(now(0)); if (q > (r.kind.equals("button") ? .3 : .17)) return; Vec3 F = r.n.scale(-1), d = new Vec3(-F.z, 0, F.x), to = r.tip.add(r.n.scale(.8)).add(d.scale(-.2)), m = new Vec3(to.x - p.getX(), 0, to.z - p.getZ()); if (r.kind.equals("button") && m.length() < .5 || m.length() > 3) return; p.move(MoverType.SELF, m.scale(.38)); p.setDeltaMovement(0, p.getDeltaMovement().y, 0);
    }
    @SubscribeEvent public static void input(MovementInputUpdateEvent e) { R r = mine(); if (r == null || (r.push ? tick(r, 0) > 30 : r.t(now(0)) > .22)) return; var i = e.getInput(); i.forwardImpulse = i.leftImpulse = 0; i.jumping = false; i.up = i.down = i.left = i.right = false; }
    static long last;
    @SubscribeEvent public static void look(TickEvent.RenderTickEvent e) {
        if (e.phase != TickEvent.Phase.START) return; long n = System.nanoTime(); float dt = Math.min(.1f, (n - last) / 1e9f); last = n; R r = mine(); LocalPlayer p = Minecraft.getInstance().player; if (r == null || (r.push ? tick(r, e.renderTickTime) > 22 : r.t(now(e.renderTickTime)) > .86)) return; if (r.push) r.tip = grip(r, e.renderTickTime).add(0, .26 + .24 * s(12, 22, tick(r, e.renderTickTime)), 0); Vec3 v = r.tip.subtract(p.getEyePosition(e.renderTickTime)); float yaw = (float) Math.toDegrees(Math.atan2(-v.x, v.z)), pit = (float) -Math.toDegrees(Math.atan2(v.y, Math.hypot(v.x, v.z))) - 4, k = 1 - (float) Math.exp(-dt * 7); float a = Mth.wrapDegrees(yaw - p.getYRot()) * k, b = (pit - p.getXRot()) * k; p.setYRot(p.getYRot() + a); p.yRotO += a; p.setXRot(p.getXRot() + b); p.xRotO += b;
    }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { ALL.clear(); }

    // ------------------------------------------------------------------ шлюз в руке: где встанет; подсказка у пульта
    @SubscribeEvent public static void ghost(RenderLevelStageEvent e) {
        var mc = Minecraft.getInstance(); if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_BLOCK_ENTITIES || mc.player == null || !mc.player.isCreative() || !(mc.player.getMainHandItem().getItem() instanceof GateItem g) || !(mc.hitResult instanceof BlockHitResult h) || h.getType() != HitResult.Type.BLOCK) return; Direction f = GateItem.face(mc.player, h.getDirection()); BlockPos c = GateItem.base(mc.level, h.getBlockPos(), h.getDirection()); var bad = GateItem.blocked(mc.level, c, f, g.kind); Vec3 q = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); ps.pushPose(); ps.translate(-q.x, -q.y, -q.z); var bs = mc.renderBuffers().bufferSource(); var l = bs.getBuffer(RenderType.lines()); int w = g.kind.w / 2; float r = bad.isEmpty() ? .4f : 1, gr = bad.isEmpty() ? 1 : .7f;
        LevelRenderer.renderLineBox(ps, l, new AABB(Gates.at(c, f, -w - 1, 0)).minmax(new AABB(Gates.at(c, f, w + 1, g.kind.h))), r, gr, .3f, 1); LevelRenderer.renderLineBox(ps, l, new AABB(Gates.at(c, f, -w, 0)).minmax(new AABB(Gates.at(c, f, w, g.kind.h - 1))), r, gr, .3f, .6f); Vec3 m = Vec3.atBottomCenterOf(c).add(0, .1, 0); LevelRenderer.renderLineBox(ps, l, new AABB(m, m.add(Vec3.atLowerCornerOf(f.getNormal()).scale(1.6))).inflate(.05), .4f, .8f, 1, 1); for (int i = 0; i < bad.size() && i < 90; i++) LevelRenderer.renderLineBox(ps, l, new AABB(bad.get(i)).inflate(.01), 1, .25f, .2f, .8f); bs.endBatch(); ps.popPose();
    }
    static void hud(net.minecraftforge.client.gui.overlay.ForgeGui gui, net.minecraft.client.gui.GuiGraphics g, float pt, int W, int H) {
        var mc = Minecraft.getInstance(); if (mc.player == null || mc.screen != null || mc.options.hideGui || mine() != null || !(mc.hitResult instanceof BlockHitResult h) || h.getType() != HitResult.Type.BLOCK || !(mc.level.getBlockEntity(h.getBlockPos()) instanceof PanelBE e)) return; GateBE t = e.gate(); String a = t == null ? "Пульт не подключён" : t.name, b = t == null ? "Shift+ПКМ — выбрать шлюз (творческий режим)" : t.moving() ? t.dir > 0 ? "открывается…" : "закрывается…" : t.open() ? "ПКМ — закрыть" : t.key.isEmpty() || mc.player.isCreative() ? "ПКМ — открыть" : LockClient.have(t.key) > 0 ? "ПКМ — открыть своим ключом" : "Заперт: нужен ключ"; boolean no = t == null || b.startsWith("Заперт"); var f = mc.font; var A = net.minecraft.network.chat.Component.literal(a).withStyle(LooseRenderer.BOLD); var B = net.minecraft.network.chat.Component.literal(b).withStyle(LooseRenderer.UI); int w = Math.max(f.width(A), f.width(B)) + 14, x = W / 2 - w / 2, y = H / 2 + 14; g.fill(x, y, x + w, y + 27, 0xB0101415); g.fill(x, y, x + 2, y + 27, no ? 0xFFCF5A43 : 0xFF7DBE6A); g.drawString(f, A, W / 2 - f.width(A) / 2 + 1, y + 4, 0xFFE4E1D6, false); g.drawString(f, B, W / 2 - f.width(B) / 2 + 1, y + 15, no ? 0xFFF0A08C : 0xFFA6E08F, false);
    }
}
