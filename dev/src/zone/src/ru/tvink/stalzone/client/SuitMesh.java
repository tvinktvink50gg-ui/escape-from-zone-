package ru.tvink.stalzone.client;

import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.blaze3d.vertex.VertexConsumer;
import net.minecraft.client.Minecraft;
import net.minecraft.client.model.geom.ModelPart;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.Resource;
import org.joml.Matrix3f;
import org.joml.Matrix4f;
import ru.tvink.stalzone.StalZone;

import java.io.BufferedInputStream;
import java.io.DataInputStream;
import java.io.InputStream;
import java.util.ArrayList;
import java.util.List;
import java.util.Optional;

/** Скруглённая модель костюма: треугольники (как вырожденные квады) по костям модели игрока. */
public final class SuitMesh {

    record Chunk(int bone, int kind, float[] v) {}

    final List<Chunk> chunks = new ArrayList<>();
    ResourceLocation tex;

    static SuitMesh load(String id) {
        ResourceLocation rl = new ResourceLocation(StalZone.MODID, "meshes/" + id + ".bin");
        try {
            Optional<Resource> res = Minecraft.getInstance().getResourceManager().getResource(rl);
            if (res.isEmpty()) return null;
            try (InputStream in = res.get().open(); DataInputStream d = new DataInputStream(new BufferedInputStream(in, 1 << 16))) {
                if (d.readInt() != 0x53544D32) return null;
                SuitMesh m = new SuitMesh();
                m.tex = new ResourceLocation(StalZone.MODID, "textures/suit/" + id + ".png");
                int n = d.readInt();
                for (int i = 0; i < n; i++) {
                    int bone = d.readByte(), kind = d.readByte(), cnt = d.readInt();
                    float[] v = new float[cnt * 8];
                    for (int k = 0; k < cnt * 8; k++) v[k] = d.readFloat();
                    m.chunks.add(new Chunk(bone, kind, v));
                }
                return m;
            }
        } catch (Exception e) {
            StalZone.LOG.error("Не удалось загрузить модель костюма " + id, e);
            return null;
        }
    }

    void render(PoseStack ps, MultiBufferSource buf, int light, int overlay, ModelPart[] parts) {
        render(ps, buf, light, overlay, parts, tex, null);
    }

    /** tex — текстура (для тела — скин сущности); outer[bone] — видим ли внешний слой скина у кости. */
    void render(PoseStack ps, MultiBufferSource buf, int light, int overlay, ModelPart[] parts, ResourceLocation tex, boolean[] outer) {
        render(ps, buf, light, overlay, parts, tex, outer, -1);
    }

    /** onlyBone ≥ 0 — только внутренний слой этой кости (голова со скином под головным убором). */
    void render(PoseStack ps, MultiBufferSource buf, int light, int overlay, ModelPart[] parts, ResourceLocation tex, boolean[] outer, int onlyBone) {
        for (Chunk ch : chunks) {
            if (onlyBone >= 0 && (ch.bone != onlyBone || ch.kind == 3)) continue;
            if (ch.kind == 3 && outer != null && !outer[ch.bone]) continue;
            ps.pushPose();
            parts[ch.bone].translateAndRotate(ps);
            Matrix4f mat = ps.last().pose();
            Matrix3f nm = ps.last().normal();
            VertexConsumer vc = buf.getBuffer(ch.kind == 2 ? RenderType.entityTranslucentEmissive(tex)
                    : ch.kind == 3 ? RenderType.entityTranslucent(tex) : RenderType.entityCutoutNoCull(tex));
            int l = ch.kind == 1 || ch.kind == 2 ? 0xF000F0 : light;
            float[] v = ch.v;
            for (int o = 0; o < v.length; o += 8) {
                vc.vertex(mat, v[o], v[o + 1], v[o + 2]).color(255, 255, 255, 255)
                        .uv(v[o + 6], v[o + 7]).overlayCoords(overlay).uv2(l)
                        .normal(nm, v[o + 3], v[o + 4], v[o + 5]).endVertex();
            }
            ps.popPose();
        }
    }
}
