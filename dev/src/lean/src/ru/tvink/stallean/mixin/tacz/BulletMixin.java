package ru.tvink.stallean.mixin.tacz;

import com.tacz.guns.entity.EntityKineticBullet;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.phys.Vec3;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.Shadow;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import ru.tvink.stallean.Lean;

/** Пуля вылетает от наклонённой головы */
@Mixin(value = EntityKineticBullet.class, remap = false)
public abstract class BulletMixin {
    @Shadow(remap = false) private Vec3 startPos;
    @Inject(method = "<init>(Lnet/minecraft/world/entity/EntityType;Lnet/minecraft/world/level/Level;Lnet/minecraft/world/entity/LivingEntity;Lnet/minecraft/world/item/ItemStack;Lnet/minecraft/resources/ResourceLocation;Lnet/minecraft/resources/ResourceLocation;Lnet/minecraft/resources/ResourceLocation;ZLcom/tacz/guns/resource/pojo/data/gun/GunData;Lcom/tacz/guns/resource/pojo/data/gun/BulletData;)V", at = @At("RETURN"), remap = false)
    private void stallean$from(CallbackInfo ci) {
        Entity me = (Entity) (Object) this, o = ((net.minecraft.world.entity.projectile.Projectile) me).getOwner();
        if (o == null) return;
        Vec3 d = Lean.offset(o, 1);
        if (d == Vec3.ZERO) return;
        me.setPos(me.getX() + d.x, me.getY() + d.y, me.getZ() + d.z);
        startPos = me.position();
    }
}
