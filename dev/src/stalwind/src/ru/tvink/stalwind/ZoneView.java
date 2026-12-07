package ru.tvink.stalwind;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.LevelRenderer;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.client.event.RenderLevelStageEvent;

/** Пока в руке маркер погоды — видны рамки всех зон (снег белый, дождь синий, без осадков жёлтый) и сами маркеры. */
public final class ZoneView {
    private ZoneView() {}

    static void frame(RenderLevelStageEvent e) {
        if (e.getStage() != RenderLevelStageEvent.Stage.AFTER_TRANSLUCENT_BLOCKS) return;
        Minecraft mc = Minecraft.getInstance();
        if (mc.player == null || !Marker.ITEM.isPresent()) return;
        if (!mc.player.getMainHandItem().is(Marker.ITEM.get()) && !mc.player.getOffhandItem().is(Marker.ITEM.get())) return;
        Vec3 c = e.getCamera().getPosition();
        PoseStack ps = e.getPoseStack();
        MultiBufferSource.BufferSource buf = mc.renderBuffers().bufferSource();
        VertexConsumer vc = buf.getBuffer(RenderType.lines());
        double y0 = c.y - 12, y1 = c.y + 40;
        for (Zones.Z z : Zones.all()) {
            if (c.x < z.x0() - 600 || c.x > z.x1() + 600 || c.z < z.z0() - 600 || c.z > z.z1() + 600) continue;
            float r = z.type() == Zones.RAIN ? 0.3f : z.type() == Zones.NONE ? 1f : 1f, g = z.type() == Zones.RAIN ? 0.55f : z.type() == Zones.NONE ? 0.85f : 1f,
                    b = z.type() == Zones.RAIN ? 1f : z.type() == Zones.NONE ? 0.2f : 1f;
            LevelRenderer.renderLineBox(ps, vc, z.x0() - c.x, y0 - c.y, z.z0() - c.z, z.x1() + 1 - c.x, y1 - c.y, z.z1() + 1 - c.z, r, g, b, 0.9f);
            if (z.name().startsWith("marker_")) {
                String[] p = z.name().split("_");
                try {
                    double mx = Integer.parseInt(p[1]) - c.x, my = Integer.parseInt(p[2]) - c.y, mz = Integer.parseInt(p[3]) - c.z;
                    LevelRenderer.renderLineBox(ps, vc, mx + 0.2, my + 0.2, mz + 0.2, mx + 0.8, my + 0.8, mz + 0.8, r, g, b, 1f);
                    LevelRenderer.renderLineBox(ps, vc, mx + 0.5, my - 200, mz + 0.5, mx + 0.5, my + 200, mz + 0.5, r, g, b, 0.6f);
                } catch (Exception ignored) {}
            }
        }
        buf.endBatch(RenderType.lines());
    }
}
