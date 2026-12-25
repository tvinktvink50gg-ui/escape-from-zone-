package ru.tvink.stalrefit;

import com.tacz.guns.api.item.IGun;
import com.tacz.guns.api.item.attachment.AttachmentType;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;

/** Глушитель и НПС: приглушённый выстрел слышен впятеро ближе. «Вал» и ВСС тихие от рождения */
public final class Quiet {
    static final boolean DEBUG = Boolean.getBoolean("stalrefit.debug");
    public static double near(double r) { if (DEBUG) System.out.println("[stalrefit] quiet shot " + r + " -> " + r * .2); return r * .2; }
    public static boolean gun(LivingEntity e) {
        ItemStack g = e.getMainHandItem(); IGun ig = IGun.getIGunOrNull(g); if (ig == null) return false; ResourceLocation id = ig.getGunId(g); if (id != null && (id.getPath().equals("as_val") || id.getPath().equals("vss"))) return true;
        ResourceLocation m = ig.getAttachmentId(g, AttachmentType.MUZZLE); return m != null && (m.getPath().startsWith("sup_") || m.getPath().contains("silencer"));
    }
}
