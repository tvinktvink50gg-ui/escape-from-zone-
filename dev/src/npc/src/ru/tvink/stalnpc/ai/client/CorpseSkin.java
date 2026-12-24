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
        Body b = bodies.computeIfAbsent(e, k -> new Body(e, id));
        if (NpcBody.humanAny(b)) { fall(b, e, pt, ps, buf, light); return; }
        if (e.tickCount < 24 && !e.level().getEntitiesOfClass(ru.tvink.stalnpc.NpcEntity.class, e.getBoundingBox().inflate(1.5), n -> n.deathTime > 0).isEmpty()) return;   // пока НПС падает, тело не показывать
        ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(-e.getYRot()));
        boolean face = Main.SERVER_CONFIG.spawnCorpseOnFace.get(); ps.mulPose(Axis.XP.rotationDegrees(face ? 90 : -90)); ps.translate(0, -1, face ? -.125625 : .125625);
        EntityRenderer<? super Body> r = Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(b); r.render(b, 0, 1, ps, buf, light); ps.popPose();
    }

    /** люди (stalface) падают и лежат сами: PlayerAnim ставит позу, здесь — только место и поворот */
    private static void fall(net.minecraft.client.player.AbstractClientPlayer b, CorpseEntity e, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        ps.pushPose(); ps.mulPose(Axis.YP.rotationDegrees(-e.getYRot())); b.tickCount = e.tickCount; b.setId(e.getId()); EntityRenderer<? super net.minecraft.client.player.AbstractClientPlayer> r = Minecraft.getInstance().getEntityRenderDispatcher().getRenderer(b); r.render(b, 0, pt, ps, buf, light); ps.popPose();
    }
    private final Map<CorpseEntity, DummyPlayer> players = new WeakHashMap<>();
    private boolean player(CorpseEntity e, UUID id, float pt, PoseStack ps, MultiBufferSource buf, int light) {
        if (id == null || e.isSkeleton()) return false; DummyPlayer b = players.computeIfAbsent(e, k -> new DummyPlayer((ClientLevel) e.level(), new GameProfile(id, e.getCorpseName()), e.getEquipment(), e.getCorpseModel()));
        if (!NpcBody.humanAny(b)) return false; fall(b, e, pt, ps, buf, light); return true;
    }

    static final class Body extends DummyPlayer {
        private final ResourceLocation tex; private final boolean slim;
        Body(CorpseEntity e, UUID id) {
            super((ClientLevel) e.level(), new GameProfile(id, "npc"), e.getEquipment(), (byte) 127);
            slim = (id.getMostSignificantBits() & 1) == 1; int h = (int) id.getLeastSignificantBits(); String s = "novice"; for (String q : NpcSkins.list()) if (q.hashCode() == h) s = q; tex = NpcSkins.texture(s);
        }
        @Override public ResourceLocation getSkinTextureLocation() { return tex; }
        @Override public boolean isSkinLoaded() { return true; }
        @Override public String getModelName() { return slim ? "slim" : "default"; }
        @Override public boolean shouldShowName() { return false; }
    }
}
