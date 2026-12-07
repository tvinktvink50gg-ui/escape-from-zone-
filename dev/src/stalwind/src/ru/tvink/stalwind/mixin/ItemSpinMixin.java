package ru.tvink.stalwind.mixin;

import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.item.ItemEntity;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

/** Артефакты на земле не крутятся «ванильно» — только своим общим медленным вращением, как в руке. */
@Mixin(value = ItemEntity.class, remap = false)
public abstract class ItemSpinMixin {
    @Inject(method = "m_32008_", at = @At("HEAD"), cancellable = true, remap = false)
    private void stalwind$spin(float pt, CallbackInfoReturnable<Float> cir) {
        ResourceLocation id = BuiltInRegistries.ITEM.getKey(((ItemEntity) (Object) this).getItem().getItem());
        if (id != null && "stalarts".equals(id.getNamespace())) cir.setReturnValue(0f);
    }
}
