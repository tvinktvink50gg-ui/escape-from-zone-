package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.*;
import java.util.*;
import java.util.concurrent.ConcurrentHashMap;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.block.model.BakedQuad;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.client.resources.model.*;
import net.minecraft.core.*;
import net.minecraft.core.particles.*;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.BlockAndTintGetter;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.model.BakedModelWrapper;
import net.minecraftforge.client.model.data.*;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.*;
import org.joml.*;
import java.lang.Math;

/** Двери поворачиваются на петлях, а не перескакивают. Пока дверь идёт, её блок в мире пуст (HID), а полотно рисуем сами; освещение граней — как у блоков, чтобы не было видно подмены. Дверь, открытую ключом, толкают рукой: она идёт медленно и тяжело. */
public final class Swing {
    static final class S { BlockPos p; BlockState low, up; double born; float from, to; boolean slow, metal; int max; boolean shown; float dust; }
    static final Map<BlockPos, S> ALL = new HashMap<>(); static final Set<BlockPos> HID = ConcurrentHashMap.newKeySet();
    static final ModelProperty<Boolean> HIDE = new ModelProperty<>();

    // ------------------------------------------------------------------ когда: блок двери сменил «открыто»
    public static void change(ClientLevel w, BlockPos p, BlockState a, BlockState b) {
        if (!(a.getBlock() instanceof DoorBlock) || a.getBlock() != b.getBlock() || a.getValue(DoorBlock.OPEN) == b.getValue(DoorBlock.OPEN) || a.getValue(DoorBlock.FACING) != b.getValue(DoorBlock.FACING) || a.getValue(DoorBlock.HINGE) != b.getValue(DoorBlock.HINGE)) return;
        var mc = Minecraft.getInstance(); if (mc.level != w || mc.player == null || mc.player.distanceToSqr(Vec3.atCenterOf(p)) > 48 * 48) return; BlockPos q = a.getValue(DoorBlock.HALF) == DoubleBlockHalf.UPPER ? p.below() : p.immutable(); boolean open = b.getValue(DoorBlock.OPEN); S o = ALL.get(q); if (o != null && (o.to > 0) == open) { HID.add(p.immutable()); return; }
        BlockState d = w.getBlockState(q); if (!d.is(b.getBlock())) return; S s = new S(); s.p = q; s.low = b.setValue(DoorBlock.OPEN, false).setValue(DoorBlock.HALF, DoubleBlockHalf.LOWER); s.up = s.low.setValue(DoorBlock.HALF, DoubleBlockHalf.UPPER); s.born = Reach.now(0); s.from = o != null ? angle(o, Reach.now(mc.getFrameTime())) : open ? 0 : 90; s.to = open ? 90 : 0; var st = b.getSoundType(); s.metal = st == SoundType.METAL || st == SoundType.NETHERITE_BLOCK; s.slow = open && Reach.pushing(ru.tvink.stalloot.Rooms.canonOf(w, q)); s.max = s.slow ? 32 : s.metal ? 11 : 9; ALL.put(q, s); HID.add(q); HID.add(q.above());
    }
    static float e(float x) { x = Math.max(0, Math.min(1, x)); return x * x * x * (x * (x * 6 - 15) + 10); }
    static float angle(S s, double now) {
        float t = (float) (now - s.born); if (t >= s.max) return s.to; if (t <= 0) return s.from;
        if (s.slow) { float a = 4.5f * Reach.s(0, 3, t) - 1.2f * Reach.s(3, 6, t), r = (t - 5) / 21f; a += 86.7f * e(r); if (t > 26) a = 90 - 2.4f * (float) Math.sin((t - 26) / 6 * Math.PI) * (1 - (t - 26) / 6); return a; }      // подалась, замерла, пошла, стукнула и отыграла
        float x = t / s.max; return s.to > s.from ? s.from + (s.to - s.from) * (1 - (float) Math.pow(1 - x, 2.4)) : s.from + (s.to - s.from) * (float) Math.pow(x, 1.7);
    }
    /** угол двери сейчас: идёт — по ходу, стоит — 0 или 90 */
    static float angle(BlockPos p, BlockState s, float pt) { S q = ALL.get(p); return q != null ? angle(q, Reach.now(pt)) : s.getValue(DoorBlock.OPEN) ? 90 : 0; }
    /** закрытое полотно → повёрнутое на угол a вокруг петли; координаты блока */
    static Matrix4f leaf(BlockState s, float a) { boolean l = s.getValue(DoorBlock.HINGE) == DoorHingeSide.LEFT; float y = (float) Math.toRadians(-s.getValue(DoorBlock.FACING).toYRot()), px = l ? .40625f : -.40625f, pz = -.40625f; return new Matrix4f().translate(.5f, 0, .5f).rotateY(y).translate(px, 0, pz).rotateY((float) Math.toRadians(l ? a : -a)).translate(-px, 0, -pz).rotateY(-y).translate(-.5f, 0, -.5f); }

    // ------------------------------------------------------------------ отрисовка
    @SubscribeEvent(priority = EventPriority.HIGH) public static void draw(RenderLevelStageEvent e) {
        if (ALL.isEmpty() || e.getStage() != RenderLevelStageEvent.Stage.AFTER_BLOCK_ENTITIES) return; var mc = Minecraft.getInstance(); ClientLevel w = mc.level; if (w == null) return; double now = Reach.now(e.getPartialTick()); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); var bs = mc.renderBuffers().bufferSource(); VertexConsumer vc = bs.getBuffer(RenderType.cutout());
        for (S s : ALL.values()) { float a = angle(s, now); Matrix4f M = leaf(s.low, a); ps.pushPose(); ps.translate(s.p.getX() - c.x, s.p.getY() - c.y, s.p.getZ() - c.z); Matrix4f P = new Matrix4f(ps.last().pose()).mul(M); for (int k = 0; k < 2; k++) half(w, vc, new Matrix4f(P).translate(0, k, 0), new Matrix3f(M), k == 0 ? s.low : s.up, s.p.above(k)); ps.popPose(); }
        bs.endBatch(RenderType.cutout());
    }
    static void half(ClientLevel w, VertexConsumer vc, Matrix4f P, Matrix3f R, BlockState s, BlockPos p) {
        BakedModel m = Minecraft.getInstance().getBlockRenderer().getBlockModel(s); Direction f = s.getValue(DoorBlock.FACING); int light = Math.max(LevelRenderer.getLightColor(w, p), max(LevelRenderer.getLightColor(w, p.relative(f)), LevelRenderer.getLightColor(w, p.relative(f.getOpposite())))); RandomSource r = RandomSource.create(42); PoseStack q = new PoseStack(); q.mulPoseMatrix(P); q.last().normal().set(R); Vector3f n = new Vector3f();
        for (int i = 0; i < 7; i++) for (BakedQuad b : m.getQuads(s, i < 6 ? Direction.from3DDataValue(i) : null, r, ModelData.EMPTY, null)) { Direction d = b.getDirection(); R.transform(d.getStepX(), d.getStepY(), d.getStepZ(), n); float h = b.isShade() ? n.x * n.x * .6f + n.z * n.z * .8f + n.y * n.y * (n.y > 0 ? 1 : .5f) : 1; vc.putBulkData(q.last(), b, h, h, h, light, OverlayTexture.NO_OVERLAY); }
    }
    static int max(int a, int b) { return Math.max(a & 0xFFFF, b & 0xFFFF) | Math.max(a >>> 16, b >>> 16) << 16; }

    @SubscribeEvent public static void tick(TickEvent.ClientTickEvent e) {
        if (e.phase != TickEvent.Phase.END || ALL.isEmpty()) { return; } var mc = Minecraft.getInstance(); ClientLevel w = mc.level; if (w == null) { clear(); return; } double now = Reach.now(0);
        for (var it = ALL.values().iterator(); it.hasNext(); ) {
            S s = it.next(); double t = now - s.born; BlockState b = w.getBlockState(s.p); boolean gone = !(b.getBlock() instanceof DoorBlock);
            if (s.slow && t < 7) dust(w, s); if (s.slow && s.metal && t == 26 || t > 400) { }
            if (!s.shown && (t >= s.max || gone)) { s.shown = true; for (int k = 0; k < 2; k++) { BlockPos p = s.p.above(k); HID.remove(p); BlockState q = w.getBlockState(p); mc.levelRenderer.blockChanged(w, p, q, q, 8); } }
            if (t > s.max + 5 || gone) it.remove();                          // ещё чуть-чуть рисуем поверх: участок мира пересобирается не сразу
        }
    }
    /** пыль с притолоки и из щели */
    static void dust(ClientLevel w, S s) { var r = w.random; Direction f = s.low.getValue(DoorBlock.FACING), d = f.getClockWise(); for (int i = 0; i < 3; i++) { double x = r.nextDouble() - .5, up = i < 2 ? 1.98 : r.nextDouble() * 1.9; Vec3 v = Vec3.atBottomCenterOf(s.p).add(d.getStepX() * x - f.getStepX() * .38, up, d.getStepZ() * x - f.getStepZ() * .38); w.addParticle(new DustParticleOptions(new Vector3f(.42f, .39f, .34f), .35f + r.nextFloat() * .35f), v.x, v.y, v.z, 0, -.02, 0); } }
    static void clear() { ALL.clear(); HID.clear(); }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { clear(); }
    @SubscribeEvent public static void world(net.minecraftforge.event.level.LevelEvent.Unload e) { if (e.getLevel().isClientSide()) clear(); }

    // ------------------------------------------------------------------ модель двери, которая умеет пропасть
    public static BakedModel wrap(BlockState s, BakedModel m) { return HID.isEmpty() || !(s.getBlock() instanceof DoorBlock) || m instanceof Model ? m : new Model(m); }      // через ShaperMixin: с ModernFix подмена в ModifyBakingResult не срабатывает
    static final class Model extends BakedModelWrapper<BakedModel> {
        Model(BakedModel m) { super(m); }
        @Override public ModelData getModelData(BlockAndTintGetter w, BlockPos p, BlockState s, ModelData d) { return !HID.isEmpty() && HID.contains(p) ? ModelData.builder().with(HIDE, true).build() : super.getModelData(w, p, s, d); }
        @Override public List<BakedQuad> getQuads(BlockState s, Direction f, RandomSource r, ModelData d, RenderType t) { return d.has(HIDE) ? List.of() : super.getQuads(s, f, r, d, t); }
    }
}
