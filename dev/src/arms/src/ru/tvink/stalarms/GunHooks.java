package ru.tvink.stalarms;

import com.mojang.blaze3d.vertex.PoseStack;
import com.tacz.guns.api.TimelessAPI;
import net.minecraft.client.Minecraft;
import net.minecraft.world.item.ItemStack;

/** Входы из миксинов TACZ */
public final class GunHooks {
    private GunHooks() {}
    public static void apply(PoseStack ps, ItemStack stack) {
        if (!ArmsRender.weaponMotion) { Motion.gunInv = null; return; }
        GunMotion.apply(ps, () -> Tacz.type(stack));
    }
    public static void done() { Motion.gunInv = null; }
    /** анимация пушки всегда «стоит»; false — пусть работает TACZ */
    public static boolean idle() {
        var pl = Minecraft.getInstance().player;
        if (!ArmsRender.weaponMotion || pl == null) return false;
        TimelessAPI.getGunDisplay(pl.getMainHandItem()).ifPresent(d -> { var sm = d.getAnimationStateMachine(); if (sm != null) sm.trigger("idle"); });
        return true;
    }
}
