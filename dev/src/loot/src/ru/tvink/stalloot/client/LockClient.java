package ru.tvink.stalloot.client;

import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import java.util.*;
import net.minecraft.client.*;
import net.minecraft.client.gui.*;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.texture.OverlayTexture;
import net.minecraft.core.*;
import net.minecraft.nbt.*;
import net.minecraft.network.chat.*;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.block.state.properties.*;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.client.gui.overlay.ForgeGui;
import net.minecraftforge.client.model.data.ModelData;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import ru.tvink.stalloot.*;

/** Замки на дверях: навесной замок или считыватель, подсказка, какой нужен ключ, ход открывания */
public final class LockClient {
    record Lock(BlockPos p, String name, String key, String id, String kind, boolean open) { }
    static final Map<BlockPos, Lock> ALL = new HashMap<>();
    static final ResourceLocation BODY = new ResourceLocation(LootMod.ID, "box/lock_body"), ARC = new ResourceLocation(LootMod.ID, "box/lock_arc"), HASP = new ResourceLocation(LootMod.ID, "box/lock_hasp"), READER = new ResourceLocation(LootMod.ID, "box/lock_reader");
    static void on(CompoundTag t) { ALL.clear(); for (Tag q : t.getList("l", 10)) { CompoundTag c = (CompoundTag) q; BlockPos p = BlockPos.of(c.getLong("p")); ALL.put(p, new Lock(p, c.getString("n"), c.getString("k"), c.getString("i"), c.getString("t"), c.getBoolean("o"))); } }
    public static boolean blocked(BlockPos p) { Lock l = ALL.get(p); return l != null && !l.open; }
    static boolean tool() { var p = Minecraft.getInstance().player; return p != null && p.isCreative() && p.getMainHandItem().is(LootMod.LOCKS.get()); }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { ALL.clear(); }

    @SubscribeEvent public static void draw(RenderLevelStageEvent e) {
        if (ALL.isEmpty() || e.getStage() != RenderLevelStageEvent.Stage.AFTER_BLOCK_ENTITIES) return; var mc = Minecraft.getInstance(); if (mc.level == null) return; boolean tool = tool(); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); var bs = mc.renderBuffers().bufferSource();
        for (Lock l : ALL.values()) {
            double d = l.p.distToCenterSqr(c); if (d > (tool ? 96 * 96 : 40 * 40) || !mc.level.isLoaded(l.p)) continue; BlockState s = mc.level.getBlockState(l.p); ps.pushPose(); ps.translate(l.p.getX() - c.x, l.p.getY() - c.y, l.p.getZ() - c.z);
            if (!l.open && d < 40 * 40) hang(mc, ps, bs, l, s); if (tool) { AABB b = new AABB(0, 0, 0, 1, s.getBlock() instanceof DoorBlock ? 2 : 1, 1).inflate(.03); LevelRenderer.renderLineBox(ps, bs.getBuffer(RenderType.lines()), b, l.open ? .4f : 1, l.open ? 1 : .72f, .28f, 1); double q = Math.sqrt(d); ps.translate(.5, 2.35, .5); ps.mulPose(e.getCamera().rotation()); float k = (float) (.018 * Math.max(.4, q / 7)); ps.scale(-k, -k, k); int y = 0; for (String t : new String[]{l.name, "🔑 " + (l.key.isEmpty() ? "ключа нет" : l.key)}) { Component m = Component.literal(t.replace("🔑 ", "ключ: ")).withStyle(LooseRenderer.BOLD); mc.font.drawInBatch(m, -mc.font.width(m) / 2f, y, y == 0 ? 0xFFF2C866 : l.key.isEmpty() ? 0xFFE0705A : 0xFFE4E1D6, false, ps.last().pose(), bs, Font.DisplayMode.SEE_THROUGH, 0xA00B0D0E, 15728880); y += 10; } }
            ps.popPose();
        }
        bs.endBatch();
    }
    /** середина замка на поверхности двери (внутри блока), лицом по +z; k — сторона двери, null — с этой стороны замка нет */
    static org.joml.Matrix4f mat(net.minecraft.world.level.Level w, Lock l, BlockState s, int k) {
        boolean card = l.kind.equals("card"); org.joml.Matrix4f m = new org.joml.Matrix4f().translate(.5f, 0, .5f);
        if (s.getBlock() instanceof DoorBlock) { if (s.getValue(DoorBlock.OPEN)) return null; Direction f = s.getValue(DoorBlock.FACING); boolean left = s.getValue(DoorBlock.HINGE) == DoorHingeSide.LEFT; float side = left ? .84f : .16f; if (Rooms.twinOf(w, l.p) != null) side = left ? .97f : .03f; m.rotateY((float) Math.toRadians(-f.toYRot())).translate(.5f - side, card ? 1.15f : 1.02f, k == 0 ? -.3125f : -.5f); if (k == 1) m.rotateY((float) Math.PI); return m; }   // полотно у задней грани, 3/16 толщиной
        Direction f = s.hasProperty(HorizontalDirectionalBlock.FACING) ? s.getValue(HorizontalDirectionalBlock.FACING) : null; if (f != null && k == 1) return null; if (f == null) f = Direction.SOUTH; m.rotateY((float) Math.toRadians(-f.toYRot() + 180 * k)); float y = .62f; double z = .5; if (s.getBlock() instanceof LootBox) { var sh = s.getShape(w, l.p).bounds(); z = switch (f) { case NORTH -> .5 - sh.minZ; case SOUTH -> sh.maxZ - .5; case WEST -> .5 - sh.minX; default -> sh.maxX - .5; }; y = (float) Math.min(1.1, sh.maxY * .6); } return m.translate(card ? .3f : 0, y, (float) z + .005f);
    }
    static float s(float a, float b, float x) { return Reach.s(a, b, x); }
    static void hang(Minecraft mc, PoseStack ps, MultiBufferSource bs, Lock l, BlockState s) {
        boolean card = l.kind.equals("card"); var vc = bs.getBuffer(Sheets.cutoutBlockSheet()); float q = Reach.opening(l.p, mc.getFrameTime());
        for (int k = 0; k < 2; k++) { var M = mat(mc.level, l, s, k); if (M == null) continue; var n = M.transformDirection(0, 0, 1, new org.joml.Vector3f()); int light = LevelRenderer.getLightColor(mc.level, l.p.relative(Direction.getNearest(n.x, n.y, n.z))); ps.pushPose(); ps.mulPoseMatrix(M); ps.last().normal().mul(new org.joml.Matrix3f(M)); ps.scale(1.5f, 1.5f, 1.5f);
            if (card) { one(mc, ps, vc, READER, light); ps.popPose(); continue; } one(mc, ps, vc, HASP, light); float up = s(.74f, .79f, q), turn = s(.8f, .9f, q), fall = Math.max(0, (q - .88f) / .12f); ps.translate(0, -.45f * fall * fall, .05f * fall); ps.translate(0, .02f, .016f); ps.mulPose(Axis.ZP.rotationDegrees(-12 * up - 40 * fall)); ps.translate(0, -.02f, -.016f); one(mc, ps, vc, BODY, light); ps.translate(-.026, .014 * up, .016); ps.mulPose(Axis.YP.rotationDegrees(75 * turn)); ps.translate(.026, 0, -.016); one(mc, ps, vc, ARC, light); ps.popPose(); }
    }
    static void one(Minecraft mc, PoseStack ps, VertexConsumer vc, ResourceLocation m, int light) { mc.getBlockRenderer().getModelRenderer().renderModel(ps.last(), vc, null, mc.getModelManager().getModel(m), 1, 1, 1, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, null); }

    static int have(String id) { var p = Minecraft.getInstance().player; int n = 0; var g = ru.stalker.stalinv.Extra.grids(p); for (var q : List.of(g.bag(), g.pouch())) for (int i = 0; i < q.size(); i++) if (KeyItem.id(q.get(i)).equals(id)) n += Math.max(1, q.get(i).getTag().getInt("u")); for (int i = 0; i < 9; i++) if (KeyItem.id(p.getInventory().getItem(i)).equals(id)) n += Math.max(1, p.getInventory().getItem(i).getTag().getInt("u")); return n; }
    static void hud(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        var mc = Minecraft.getInstance(); if (mc.player == null || mc.screen != null || mc.options.hideGui) return; Font f = mc.font;
        if (tool()) { var s = mc.player.getMainHandItem(); String[] l = {"Набор слесаря", "Ключ: " + (LockTool.key(s).isEmpty() ? "новый" : s.getTag().getString("name")), "ПКМ по двери или ящику — закрыть", "ПКМ в воздух — все комнаты и ключи", "Shift+колесо — сменить ключ", "ЛКМ — снять замок"}; int y = H / 2 - 38; g.fill(8, y, 196, y + 78, 0xC0101415); g.fill(8, y, 10, y + 78, 0xFFD2A94E); for (int i = 0; i < l.length; i++) g.drawString(f, Component.literal(l[i]).withStyle(i < 2 ? LooseRenderer.BOLD : LooseRenderer.UI), 17, y + 5 + i * 12, i < 2 ? 0xFFE4E1D6 : 0xFF8B8F88, false); return; }
        if (Reach.mine() != null) return;
        if (ALL.isEmpty() || !(mc.hitResult instanceof BlockHitResult h) || h.getType() != HitResult.Type.BLOCK) return; Lock l = ALL.get(Rooms.canonOf(mc.level, h.getBlockPos())); if (l == null || l.open) return; int n = l.id.isEmpty() ? 0 : have(l.id); Component a = Component.literal("Заперто").withStyle(LooseRenderer.BOLD), b = Component.literal(l.key.isEmpty() ? "Ключа к этому замку нет" : n > 0 ? "ПКМ — открыть: " + l.key : "Нужен: " + l.key).withStyle(LooseRenderer.UI); int w = Math.max(f.width(a), f.width(b)) + 14, x = W / 2 - w / 2, y = H / 2 + 14; g.fill(x, y, x + w, y + 27, 0xB0101415); g.fill(x, y, x + 2, y + 27, n > 0 ? 0xFF7DBE6A : 0xFFCF5A43); g.drawString(f, a, W / 2 - f.width(a) / 2 + 1, y + 4, 0xFFE4E1D6, false); g.drawString(f, b, W / 2 - f.width(b) / 2 + 1, y + 15, n > 0 ? 0xFFA6E08F : 0xFF8B8F88, false);
    }
}
