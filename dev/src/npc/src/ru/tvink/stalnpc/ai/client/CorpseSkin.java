package ru.tvink.stalnpc.ai.client;

import com.mojang.authlib.GameProfile;
import com.mojang.blaze3d.vertex.PoseStack;
import com.mojang.math.Axis;
import de.maxhenkel.corpse.Main;
import de.maxhenkel.corpse.entities.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRenderer;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.EntityRenderers;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.EquipmentSlot;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.StalNpc;
import ru.tvink.stalnpc.client.NpcSkins;

import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/** Тело НПС лежит в его скине, а не в скине Стива. Скин зашит в UUID тела (CorpseHook.id). */
public final class CorpseSkin extends CorpseRenderer {
    public static final long MAGIC = 0x534E504300000000L;
    private final Map<CorpseEntity, Body> bodies = new WeakHashMap<>();
    private CorpseSkin(EntityRendererProvider.Context c) { super(c); }

    static void register() {
        EntityRendererProvider<CorpseEntity> p = CorpseSkin::new;
        try { net.minecraftforge.fml.util.ObfuscationReflectionHelper.findMethod(EntityRenderers.class, "m_174036_", EntityType.class, EntityRendererProvider.class).invoke(null, Main.CORPSE_ENTITY_TYPE.get(), p); }
        catch (Throwable t) { com.mojang.logging.LogUtils.getLogger().warn("[НПС] тела останутся со стандартным скином", t); }
    }

    @Override
    public void render(CorpseEntity e, float yaw, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        UUID id = e.getCorpseUUID().orElse(null);
        if (id == null || (id.getMostSignificantBits() & 0xFFFFFFFF00000000L) != MAGIC || e.isSkeleton()) { if (!player(e, id, pt, ps, buf, light)) super.render(e, yaw, pt, ps, buf, light); return; }
        NpcEntity n = lying.get(e);
        if (e.tickCount < 24) {                                                 // пока боец падает, рисуется он сам; тело появится там и так, как он упал
            int h = (int) (id.getMostSignificantBits() & 0xFFFFFFFFL) >>> 1;
            for (NpcEntity d : e.level().getEntitiesOfClass(NpcEntity.class, e.getBoundingBox().inflate(3), d -> d.deathTime > 0 && (d.getUUID().hashCode() & 0x7FFFFFFF) == h)) { lying.put(e, d); dress(d, e); return; }
        }
        Body b = bodies.computeIfAbsent(e, k -> new Body(e, id));
        if (NpcBody.humanAny(b)) { fall(b, e, n == null ? e.getYRot() : NpcAnim.of(n).yaw(), pt, ps, buf, light); return; }
        if (n == null) {                                                        // как падал, не видели (подошли позже)
            n = new NpcEntity(StalNpc.NPC.get(), e.level()); n.setId(e.getId()); n.previewSkin = b.skin; n.previewSlim = b.slim; n.setPos(e.getX(), e.getY(), e.getZ());
            NpcAnim.of(n).lie(e.getYRot(), id.hashCode()); lying.put(e, n);
        }
        dress(n, e); n.setCustomNameVisible(false); n.deathTime = 40; n.hurtTime = 0; n.tickCount++;
        double dx = net.minecraft.util.Mth.clamp(n.getX() - e.getX(), -.8, .8), dz = net.minecraft.util.Mth.clamp(n.getZ() - e.getZ(), -.8, .8);
        var off = NpcAnim.of(n).shift(); ps.pushPose(); ps.translate(dx + off.x, 0, dz + off.z);
        Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(n).render(n, 0, 1, ps, buf, light); ps.popPose();
    }
    private final Map<CorpseEntity, NpcEntity> lying = new WeakHashMap<>();
    /** снаряжение — из тела: у самого бойца сервер его уже забрал */
    private static void dress(NpcEntity n, CorpseEntity e) { var q = e.getEquipment(); for (EquipmentSlot s : EquipmentSlot.values()) if (s.ordinal() < q.size() && n.getItemBySlot(s) != q.get(s.ordinal())) n.setItemSlot(s, q.get(s.ordinal())); }

    /** люди (stalface) падают и лежат сами: PlayerAnim ставит позу, здесь — только место и поворот */
    private static void fall(net.minecraft.client.player.AbstractClientPlayer b, CorpseEntity e, float yaw, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(-yaw)); b.tickCount = e.tickCount; b.setId(e.getId()); EntityRenderer<? super net.minecraft.client.player.AbstractClientPlayer> r = Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(b); r.render(b, 0, pt, ps, buf, light); ps.popPose();
    }
    private final Map<CorpseEntity, DummyPlayer> players = new WeakHashMap<>();
    private boolean player(CorpseEntity e, UUID id, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        if (id == null || e.isSkeleton()) return false; DummyPlayer b = players.computeIfAbsent(e, k -> new DummyPlayer((ClientLevel) e.level(), new GameProfile(id, e.getCorpseName()), e.getEquipment(), e.getCorpseModel()));
        if (!NpcBody.humanAny(b)) return false; fall(b, e, e.getYRot(), pt, ps, buf, light); return true;
    }

    static final class Body extends DummyPlayer {
        private final ResourceLocation tex; final boolean slim; final String skin;
        Body(CorpseEntity e, UUID id) {
            super((ClientLevel) e.level(), new GameProfile(id, "npc"), e.getEquipment(), (byte) 127);
            slim = (id.getMostSignificantBits() & 1) == 1; int h = (int) id.getLeastSignificantBits(); String s = "novice"; for (String q : NpcSkins.list()) if (q.hashCode() == h) s = q; skin = s; tex = NpcSkins.texture(s);
        }
        @Override public ResourceLocation getSkinTextureLocation() { return tex; }
        @Override public boolean isSkinLoaded() { return true; }
        @Override public String getModelName() { return slim ? "slim" : "default"; }
        @Override public boolean shouldShowName() { return false; }
    }
}
