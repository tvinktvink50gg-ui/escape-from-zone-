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
    static final Map<BlockPos, Lock> ALL = new HashMap<>(); static int turn = -1, max = 32; static long at;
    static final ResourceLocation PAD = new ResourceLocation(LootMod.ID, "box/lock_pad"), READER = new ResourceLocation(LootMod.ID, "box/lock_reader");
    static void on(CompoundTag t) { ALL.clear(); for (Tag q : t.getList("l", 10)) { CompoundTag c = (CompoundTag) q; BlockPos p = BlockPos.of(c.getLong("p")); ALL.put(p, new Lock(p, c.getString("n"), c.getString("k"), c.getString("i"), c.getString("t"), c.getBoolean("o"))); } }
    static void turn(CompoundTag t) { turn = t.getInt("t"); max = Math.max(1, t.getInt("m")); at = System.currentTimeMillis(); }
    public static boolean blocked(BlockPos p) { Lock l = ALL.get(p); return l != null && !l.open; }
    static boolean tool() { var p = Minecraft.getInstance().player; return p != null && p.isCreative() && p.getMainHandItem().is(LootMod.LOCKS.get()); }
    @SubscribeEvent public static void out(ClientPlayerNetworkEvent.LoggingOut e) { ALL.clear(); turn = -1; }

    @SubscribeEvent public static void draw(RenderLevelStageEvent e) {
        if (ALL.isEmpty() || e.getStage() != RenderLevelStageEvent.Stage.AFTER_BLOCK_ENTITIES) return; var mc = Minecraft.getInstance(); if (mc.level == null) return; boolean tool = tool(); Vec3 c = e.getCamera().getPosition(); PoseStack ps = e.getPoseStack(); var bs = mc.renderBuffers().bufferSource();
        for (Lock l : ALL.values()) {
            double d = l.p.distToCenterSqr(c); if (d > (tool ? 96 * 96 : 40 * 40) || !mc.level.isLoaded(l.p)) continue; BlockState s = mc.level.getBlockState(l.p); ps.pushPose(); ps.translate(l.p.getX() - c.x, l.p.getY() - c.y, l.p.getZ() - c.z);
            if (!l.open && d < 40 * 40) hang(mc, ps, bs, l, s); if (tool) { AABB b = new AABB(0, 0, 0, 1, s.getBlock() instanceof DoorBlock ? 2 : 1, 1).inflate(.03); LevelRenderer.renderLineBox(ps, bs.getBuffer(RenderType.lines()), b, l.open ? .4f : 1, l.open ? 1 : .72f, .28f, 1); double q = Math.sqrt(d); ps.translate(.5, 2.35, .5); ps.mulPose(e.getCamera().rotation()); float k = (float) (.018 * Math.max(.4, q / 7)); ps.scale(-k, -k, k); int y = 0; for (String t : new String[]{l.name, "🔑 " + (l.key.isEmpty() ? "ключа нет" : l.key)}) { Component m = Component.literal(t.replace("🔑 ", "ключ: ")).withStyle(LooseRenderer.BOLD); mc.font.drawInBatch(m, -mc.font.width(m) / 2f, y, y == 0 ? 0xFFF2C866 : l.key.isEmpty() ? 0xFFE0705A : 0xFFE4E1D6, false, ps.last().pose(), bs, Font.DisplayMode.SEE_THROUGH, 0xA00B0D0E, 15728880); y += 10; } }
            ps.popPose();
        }
        bs.endBatch();
    }
    static void hang(Minecraft mc, PoseStack ps, MultiBufferSource bs, Lock l, BlockState s) {
        boolean card = l.kind.equals("card"); var m = mc.getModelManager().getModel(card ? READER : PAD); var vc = bs.getBuffer(Sheets.cutoutBlockSheet()); float yaw, side = .5f, y = card ? 1.15f : 1.02f, z = .5f; boolean two = false; Direction f = null;
        if (s.getBlock() instanceof DoorBlock) { if (s.getValue(DoorBlock.OPEN)) return; f = s.getValue(DoorBlock.FACING); boolean left = s.getValue(DoorBlock.HINGE) == DoorHingeSide.LEFT; side = left ? .84f : .16f; two = true; if (Rooms.twinOf(mc.level, l.p) != null) side = left ? .97f : .03f; } else if (s.hasProperty(HorizontalDirectionalBlock.FACING)) { f = s.getValue(HorizontalDirectionalBlock.FACING); y = .62f; } else { f = Direction.SOUTH; y = .6f; two = true; }
        // дверь: полотно у задней грани (со стороны, противоположной FACING), 3/16 толщиной
        for (int k = 0; k < (two ? 2 : 1); k++) { ps.pushPose(); ps.translate(.5, 0, .5); if (s.getBlock() instanceof DoorBlock) { ps.mulPose(Axis.YP.rotationDegrees(-f.toYRot())); float x = .5f - side; ps.translate(x, y, k == 0 ? -.5 + .1875 : -.5); if (k == 1) ps.mulPose(Axis.YP.rotationDegrees(180)); } else { ps.mulPose(Axis.YP.rotationDegrees(-f.toYRot() + 180 * k)); double zz = .5; if (s.getBlock() instanceof LootBox) { var sh = s.getShape(mc.level, l.p).bounds(); zz = switch (f) { case NORTH -> .5 - sh.minZ; case SOUTH -> sh.maxZ - .5; case WEST -> .5 - sh.minX; default -> sh.maxX - .5; }; y = (float) Math.min(1.1, sh.maxY * .6); } ps.translate(card ? .3 : 0, y, zz + .005); }
            ps.scale(1.5f, 1.5f, 1.5f); int light = LevelRenderer.getLightColor(mc.level, l.p.relative(k == 0 ? f : f.getOpposite())); mc.getBlockRenderer().getModelRenderer().renderModel(ps.last(), vc, null, m, 1, 1, 1, light, OverlayTexture.NO_OVERLAY, ModelData.EMPTY, null); ps.popPose(); }
    }

    static int have(String id) { var p = Minecraft.getInstance().player; int n = 0; var g = ru.stalker.stalinv.Extra.grids(p); for (var q : List.of(g.bag(), g.pouch())) for (int i = 0; i < q.size(); i++) if (KeyItem.id(q.get(i)).equals(id)) n += Math.max(1, q.get(i).getTag().getInt("u")); for (int i = 0; i < 9; i++) if (KeyItem.id(p.getInventory().getItem(i)).equals(id)) n += Math.max(1, p.getInventory().getItem(i).getTag().getInt("u")); return n; }
    static void hud(ForgeGui gui, GuiGraphics g, float pt, int W, int H) {
        var mc = Minecraft.getInstance(); if (mc.player == null || mc.screen != null || mc.options.hideGui) return; Font f = mc.font;
        if (tool()) { var s = mc.player.getMainHandItem(); String[] l = {"Набор слесаря", "Ключ: " + (LockTool.key(s).isEmpty() ? "новый" : s.getTag().getString("name")), "ПКМ по двери или ящику — закрыть", "ПКМ в воздух — все комнаты и ключи", "Shift+колесо — сменить ключ", "ЛКМ — снять замок"}; int y = H / 2 - 38; g.fill(8, y, 196, y + 78, 0xC0101415); g.fill(8, y, 10, y + 78, 0xFFD2A94E); for (int i = 0; i < l.length; i++) g.drawString(f, Component.literal(l[i]).withStyle(i < 2 ? LooseRenderer.BOLD : LooseRenderer.UI), 17, y + 5 + i * 12, i < 2 ? 0xFFE4E1D6 : 0xFF8B8F88, false); return; }
        if (turn >= 0 && System.currentTimeMillis() - at < 600) { float k = Math.min(1, (turn + (System.currentTimeMillis() - at) / 50f) / max); int w = 120, x = W / 2 - w / 2, y = H / 2 + 18; Component t = Component.literal("Открываю замок").withStyle(LooseRenderer.UI); g.fill(x - 6, y - 4, x + w + 6, y + 20, 0xC0101415); g.drawString(f, t, W / 2 - f.width(t) / 2, y, 0xFFE4E1D6, false); g.fill(x, y + 12, x + w, y + 15, 0xFF2B3133); g.fill(x, y + 12, x + (int) (w * k), y + 15, 0xFFD2A94E); return; }
        if (ALL.isEmpty() || !(mc.hitResult instanceof BlockHitResult h) || h.getType() != HitResult.Type.BLOCK) return; Lock l = ALL.get(Rooms.canonOf(mc.level, h.getBlockPos())); if (l == null || l.open) return; int n = l.id.isEmpty() ? 0 : have(l.id); Component a = Component.literal("Заперто").withStyle(LooseRenderer.BOLD), b = Component.literal(l.key.isEmpty() ? "Ключа к этому замку нет" : n > 0 ? "ПКМ — открыть: " + l.key : "Нужен: " + l.key).withStyle(LooseRenderer.UI); int w = Math.max(f.width(a), f.width(b)) + 14, x = W / 2 - w / 2, y = H / 2 + 14; g.fill(x, y, x + w, y + 27, 0xB0101415); g.fill(x, y, x + 2, y + 27, n > 0 ? 0xFF7DBE6A : 0xFFCF5A43); g.drawString(f, a, W / 2 - f.width(a) / 2 + 1, y + 4, 0xFFE4E1D6, false); g.drawString(f, b, W / 2 - f.width(b) / 2 + 1, y + 15, n > 0 ? 0xFFA6E08F : 0xFF8B8F88, false);
    }
}
