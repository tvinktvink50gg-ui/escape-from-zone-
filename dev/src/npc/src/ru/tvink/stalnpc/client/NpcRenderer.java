package ru.tvink.stalnpc.client;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.HumanoidModel;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.client.model.geom.ModelLayers;
import net.minecraft.client.renderer.MultiBufferSource;
import net.minecraft.client.renderer.entity.EntityRendererProvider;
import net.minecraft.client.renderer.entity.HumanoidMobRenderer;
import net.minecraft.client.renderer.entity.layers.HumanoidArmorLayer;
import net.minecraft.resources.ResourceLocation;
import ru.tvink.stalnpc.NpcEntity;
import ru.tvink.stalnpc.ai.client.NpcAnim;
import ru.tvink.stalnpc.ai.client.NpcBody;
import ru.tvink.stalnpc.ai.client.NpcModel;

/** Рисует НПС: поза — NpcAnim/NpcPose (скелет с коленями и локтями), тело и костюм с согнутыми руками и ногами — NpcBody. */
public class NpcRenderer extends HumanoidMobRenderer<NpcEntity, PlayerModel<NpcEntity>> {
    final PlayerModel<NpcEntity> wide;
    final PlayerModel<NpcEntity> slim;

    public NpcRenderer(EntityRendererProvider.Context c) {
        super(c, new NpcModel(c.bakeLayer(ModelLayers.PLAYER), false), 0.5f);
        wide = this.model;
        slim = new NpcModel(c.bakeLayer(ModelLayers.PLAYER_SLIM), true);
        addLayer(new HumanoidArmorLayer<>(this, new HumanoidModel<>(c.bakeLayer(ModelLayers.PLAYER_INNER_ARMOR)),
                new HumanoidModel<>(c.bakeLayer(ModelLayers.PLAYER_OUTER_ARMOR)), c.getModelManager()));
        NpcAnim.init();
    }

    @Override
    public void render(NpcEntity e, float yaw, float partial, PoseStack ps, MultiBufferSource buf, int light) {
        this.model = e.effectiveSlim() ? slim : wide;
        model.setAllVisible(true);
        model.rightArmPose = model.leftArmPose = HumanoidModel.ArmPose.EMPTY;      // руки ставит NpcModel
        NpcBody.install(this, layers);
        super.render(e, yaw, partial, ps, buf, light);
    }

    /** корпус в бою смотрит туда, куда целится, а не туда, куда идёт */
    @Override
    protected void setupRotations(NpcEntity e, PoseStack ps, float age, float bodyYaw, float partial) {
        super.setupRotations(e, ps, age, NpcAnim.of(e).prepare(e, bodyYaw, partial), partial);
    }

    /** человек падает сам (NpcPose.die), ванильный завал набок не нужен */
    @Override
    protected float getFlipDegrees(NpcEntity e) { return NpcBody.isHuman(e) ? 0 : 90; }

    @Override
    protected void scale(NpcEntity e, PoseStack ps, float partial) { float s = 0.9375f * NpcBody.size(e); ps.scale(s, s, s); }

    @Override
    public ResourceLocation getTextureLocation(NpcEntity e) { return NpcSkins.texture(e.effectiveSkin()); }
}
