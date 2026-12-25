package ru.tvink.staldecor.client;

import com.mojang.blaze3d.vertex.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.gui.screens.Screen;
import net.minecraft.client.renderer.*;
import net.minecraft.client.resources.model.ModelResourceLocation;
import net.minecraft.core.BlockPos;
import net.minecraft.world.phys.*;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.javafmlmod.FMLJavaModLoadingContext;
import ru.tvink.staldecor.*;

/** Клиент: модель клеток, призрак вещи в руке, поворот колесом, рамка вокруг всей вещи. */
public final class DecorClient {
    private DecorClient() {} private static int yaw, oy; private static boolean fine;
    public static void init() {
        FMLJavaModLoadingContext.get().getModEventBus().addListener((ModelEvent.ModifyBakingResult e) -> { DecorModel.clear(); RoadModel.wrap(e.getModels()); e.getModels().replaceAll((k, m) -> k instanceof ModelResourceLocation r && r.getNamespace().equals(StalDecor.ID) && r.getPath().equals("decor") && !r.getVariant().equals("inventory") ? new DecorModel(m) : m); });
        MinecraftForge.EVENT_BUS.addListener(DecorClient::wheel); MinecraftForge.EVENT_BUS.addListener(DecorClient::outline); MinecraftForge.EVENT_BUS.addListener(DecorClient::ghost); FineClient.init();
        MinecraftForge.EVENT_BUS.addListener((net.minecraftforge.event.TickEvent.ClientTickEvent e) -> { var p = Minecraft.getInstance().player; if (e.phase == net.minecraftforge.event.TickEvent.Phase.END && p != null && held() != null && p.isShiftKeyDown() != fine) { fine = p.isShiftKeyDown(); send(); } });
    }
    private static void send() { StalDecor.NET.sendToServer(new StalDecor.Turn(yaw, oy, fine)); }
    private static DecorItem held() { var p = Minecraft.getInstance().player; return p != null && p.getAbilities().instabuild && p.getMainHandItem().getItem() instanceof DecorItem d && !FineClient.on(d) ? d : null; }
    private static void wheel(InputEvent.MouseScrollingEvent e) { if (held() == null || Minecraft.getInstance().screen != null) return; int d = e.getScrollDelta() > 0 ? 1 : -1; if (Screen.hasShiftDown()) yaw = Math.floorMod(yaw + d * (Screen.hasAltDown() ? 1 : 3), 72); else if (Screen.hasControlDown()) oy = Math.max(-15, Math.min(15, oy + d)); else return; send(); e.setCanceled(true); }
    private static void outline(RenderHighlightEvent.Block e) {
        var mc = Minecraft.getInstance(); if (mc.level == null || !(mc.level.getBlockEntity(e.getTarget().getBlockPos()) instanceof DecorBE d)) return; e.setCanceled(true); if (mc.player == null || !mc.player.getAbilities().instabuild || StalDecor.ALL.get(d.key.id()) == null) return; Vec3 c = e.getCamera().getPosition(); LevelRenderer.renderLineBox(e.getPoseStack(), e.getMultiBufferSource().getBuffer(RenderType.lines()), d.bounds().inflate(.01).move(-c.x, -c.y, -c.z), .85f, .65f, .25f, .7f);
    }
    private static void ghost(RenderLevelStageEvent e) {
        DecorItem it = held(); var mc = Minecraft.getInstance(); if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS || it == null || !(mc.hitResult instanceof BlockHitResult h) || h.getType() == HitResult.Type.MISS || mc.level == null || mc.player == null) return;
        BlockPos p = DecorItem.at(mc.level, h); Geo.Key k = DecorItem.key(it.t.id(), mc.player.getYRot(), p, h.getLocation(), new int[]{yaw, oy, fine ? 1 : 0}); var q = DecorModel.quads(k); int bad = 0; for (long c : Geo.form(k).cells) if (Geo.cy(c) >= 0 && !mc.level.getBlockState(p.offset(Geo.cx(c), Geo.cy(c), Geo.cz(c))).canBeReplaced()) bad++; float r = bad > 0 ? 1 : .75f, g = bad > 0 ? .75f : 1; PoseStack s = e.getPoseStack(); Vec3 c = e.getCamera().getPosition(); s.pushPose(); s.translate(p.getX() - c.x, p.getY() - c.y, p.getZ() - c.z); var buf = mc.renderBuffers().bufferSource(); VertexConsumer v = buf.getBuffer(RenderType.translucent());
        for (var x : q.entrySet()) { s.pushPose(); s.translate(Geo.cx(x.getKey()), Geo.cy(x.getKey()), Geo.cz(x.getKey())); for (var b : x.getValue()) v.putBulkData(s.last(), b, new float[]{1, 1, 1, 1}, r, g, .75f, .7f, new int[]{0xF000F0, 0xF000F0, 0xF000F0, 0xF000F0}, net.minecraft.client.renderer.texture.OverlayTexture.NO_OVERLAY, true); s.popPose(); } s.popPose(); buf.endBatch(RenderType.translucent());
    }
}
