package ru.tvink.stalface.client;

import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.*;

/** во сколько раз уменьшить вещь в руке: игра рисует пачку патронов размером с чемодан */
public final class HandSize {
    private HandSize() {}
    public static float of(ItemStack st, LivingEntity e) {
        Item it = st.getItem(); String n = it.getClass().getName(); if (it instanceof BowItem || it instanceof CrossbowItem || it instanceof ShieldItem || it instanceof TridentItem || it instanceof MapItem || it instanceof SpyglassItem) return 1;
        if (n.startsWith("com.tacz")) return n.contains("Ammo") ? .24f : n.contains("Attachment") ? .6f : 1;
        var m = Minecraft.getInstance().getItemRenderer().getModel(st, e.level(), e, e.getId()); if (m.isCustomRenderer()) return 1;
        return !m.isGui3d() && m.getTransforms().thirdPersonRightHand.scale.x() > .7f ? .85f : .6f;
    }
}
