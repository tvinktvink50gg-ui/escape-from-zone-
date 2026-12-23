package ru.tvink.stalloot.client;

import com.google.gson.*;
import com.mojang.blaze3d.vertex.*;
import com.mojang.math.Axis;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.blockentity.*;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.util.Mth;
import net.minecraft.world.level.block.HorizontalDirectionalBlock;
import net.minecraftforge.client.model.data.ModelData;
import ru.tvink.stalloot.*;

/** Ящик по частям: дверцы, ящики, куртки. Описание движений — в stalloot_boxes.json (делает boxes.py) */
public class LootBoxRenderer implements BlockEntityRenderer<LootBoxBE> {
    record Mv(int ax, float deg, float x, float y, float z) { static Mv of(JsonObject p, String k) { if (!p.has(k)) return null; JsonObject o = p.getAsJsonObject(k); JsonArray m = o.has("move") ? o.getAsJsonArray("move") : null; return new Mv(o.has("axis") ? "xyz".indexOf(o.get("axis").getAsString()) : 0, o.has("deg") ? o.get("deg").getAsFloat() : 0, m == null ? 0 : m.get(0).getAsFloat(), m == null ? 0 : m.get(1).getAsFloat(), m == null ? 0 : m.get(2).getAsFloat()); } }
    static class Part { ResourceLocation model; float px, py, pz, a0 = 0, a1 = 1, sway, phase, squash = 1; Mv open, empty; int show; boolean pop, out; }       // show: 0 всегда, 1 полный, 2 пустой
    static final Map<String, List<Part>> ALL = new HashMap<>();
    public LootBoxRenderer(BlockEntityRendererProvider.Context c) { }
    static List<Part> parts(String id) {
        return ALL.computeIfAbsent(id, k -> {
            List<Part> l = new ArrayList<>(); Map<String, JsonObject> m = new HashMap<>(); JsonArray a = LootMod.BOXES.get(id).getAsJsonArray("parts"); for (JsonElement e : a) m.put(e.getAsJsonObject().get("name").getAsString(), e.getAsJsonObject());
            for (JsonElement e : a) { JsonObject o = e.getAsJsonObject(), s = o.has("like") ? m.get(o.get("like").getAsString()) : o; Part p = new Part(); p.model = new ResourceLocation(LootMod.ID, "box/" + id + "_" + o.get("name").getAsString()); if (s.has("pivot")) { JsonArray v = s.getAsJsonArray("pivot"); p.px = v.get(0).getAsFloat(); p.py = v.get(1).getAsFloat(); p.pz = v.get(2).getAsFloat(); } p.open = Mv.of(s, "open"); p.empty = Mv.of(s, "empty"); if (s.has("at")) { p.a0 = s.getAsJsonArray("at").get(0).getAsFloat(); p.a1 = s.getAsJsonArray("at").get(1).getAsFloat(); } p.sway = s.has("sway") ? s.get("sway").getAsFloat() : 0; p.phase = s.has("phase") ? s.get("phase").getAsFloat() : id.hashCode() % 7; p.squash = s.has("squash") ? s.get("squash").getAsFloat() : 1; p.pop = o.has("pop"); String w = o.has("show") ? o.get("show").getAsString() : "always"; p.show = w.equals("full") ? 1 : w.equals("empty") ? 2 : 0; p.out = o.has("empty") && p.show == 1; l.add(p); } return l;
        });
    }
    static float ease(float t) { t = Mth.clamp(t, 0, 1); return t * t * (3 - 2 * t); }
    static void turn(PoseStack ps, int ax, float deg) { ps.mulPose((ax == 0 ? Axis.XP : ax == 1 ? Axis.YP : Axis.ZP).rotationDegrees(deg)); }
    @Override public void render(LootBoxBE e, float pt, PoseStack ps, MultiBufferSource bs, int light, int ov) {
        var st = e.getBlockState(); if (!(st.getBlock() instanceof LootBox b)) return; float op = Mth.lerp(pt, e.open0, e.open), em = Mth.lerp(pt, e.emp0, e.emp); double t = e.ticks + pt; ps.pushPose(); ps.translate(.5, 0, .5); ps.mulPose(Axis.YP.rotationDegrees(-st.getValue(HorizontalDirectionalBlock.FACING).toYRot())); ps.translate(-.5, 0, -.5); VertexConsumer vc = bs.getBuffer(Sheets.cutoutBlockSheet()); var mc = Minecraft.getInstance();
        for (Part p : parts(b.id)) {
            float gone = ease(em * 1.15f); if (p.show == 1 && (p.out ? em > .97f : em > .45f) || p.show == 2 && em < (p.pop ? .55f : .5f)) continue; BakedModel m = mc.getModelManager().getModel(p.model); ps.pushPose(); if (p.pop && b.wall && e.getLevel() != null && e.getLevel().getBlockState(e.getBlockPos().below()).getCollisionShape(e.getLevel(), e.getBlockPos().below()).isEmpty()) ps.translate(0, -1, 0); ps.translate(p.px, p.py, p.pz);
            if (p.open != null) { float k = ease((op - p.a0) / Math.max(.01f, p.a1 - p.a0)); ps.translate(p.open.x * k, p.open.y * k, p.open.z * k); turn(ps, p.open.ax, p.open.deg * k); }
            if (p.empty != null) { float k = p.out ? em * em : gone; ps.translate(p.empty.x * k, p.empty.y * k, p.empty.z * k); turn(ps, p.empty.ax, p.empty.deg * k); if (p.out) { float q = 1 - .35f * k; ps.scale(1, q, 1); } }
            if (p.sway > 0) { float w = p.sway * (.35f + 9 * e.shake) * (p.show == 1 ? 1 - em : 1); if (e.shake < .02f && !e.isOpen && p.sway < .5f) w = 0; ps.mulPose(Axis.ZP.rotationDegrees((float) Math.sin(t * (e.shake > .05 ? .55 : .06) + p.phase) * w)); ps.mulPose(Axis.XP.rotationDegrees((float) Math.cos(t * (e.shake > .05 ? .47 : .047) + p.phase * 2) * w * .6f)); }
            if (p.squash < 1) { float k = 1 - (1 - p.squash) * gone; ps.scale(1 + .04f * gone, k, 1 + .1f * gone); } if (p.pop) { float k = ease((em - .55f) / .4f); ps.scale(.5f + .5f * k, .2f + .8f * k, .5f + .5f * k); }
            ps.translate(-p.px, -p.py, -p.pz); mc.getBlockRenderer().getModelRenderer().renderModel(ps.last(), vc, null, m, 1, 1, 1, light, ov, ModelData.EMPTY, null); ps.popPose();
        }
        ps.popPose();
    }
    @Override public int getViewDistance() { return 72; }
}
