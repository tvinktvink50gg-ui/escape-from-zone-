package ru.tvink.stalface.mixin;

import com.mojang.blaze3d.vertex.PoseStack;
import net.minecraft.client.model.PlayerModel;
import net.minecraft.world.entity.HumanoidArm;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stalface.client.PlayerAnim;

/** последними, после TACZ и прочих, ставим кости игрока */
@Mixin(value = PlayerModel.class, priority = 2600, remap = false)
public class ModelMixin {
    @Inject(method = "m_6973_(Lnet/minecraft/world/entity/LivingEntity;FFFFF)V", at = @At("TAIL"), remap = false)
    private void face$pose(LivingEntity e, float a, float b, float age, float yaw, float pitch, CallbackInfo ci) { if (e instanceof Player) PlayerAnim.setup((PlayerModel<?>) (Object) this, e, age, yaw, pitch); }

    @Inject(method = "m_6002_", at = @At("HEAD"), cancellable = true, remap = false)
    private void face$hand(HumanoidArm arm, PoseStack ps, CallbackInfo ci) { if (PlayerAnim.hand((PlayerModel<?>) (Object) this, arm, ps)) ci.cancel(); }
}
