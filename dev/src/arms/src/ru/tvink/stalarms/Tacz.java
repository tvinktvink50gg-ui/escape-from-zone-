package ru.tvink.stalarms;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.client.gameplay.IClientPlayerGunOperator;
import com.tacz.guns.api.entity.IGunOperator;
import com.tacz.guns.api.event.common.GunFireEvent;
import com.tacz.guns.api.item.IGun;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

import java.util.HashMap;
import java.util.Map;

/** Всё, что берём у TACZ (класс грузится, только если мод стоит) */
final class Tacz {
    private Tacz() {}
    static final Map<ResourceLocation, String> TYPE = new HashMap<>();

    static float aim(LocalPlayer p, float pt) {
        return IGun.getIGunOrNull(p.getMainHandItem()) == null ? 0 : IClientPlayerGunOperator.fromLocalPlayer(p).getClientAimingProgress(pt);
    }
    /** обе руки заняты: перезарядка, доставание */
    static boolean busy(LocalPlayer p) {
        if (IGun.getIGunOrNull(p.getMainHandItem()) == null) return false;
        IGunOperator op = IGunOperator.fromLivingEntity(p);
        return op.getSynReloadState().getStateType().isReloading() || op.getSynDrawCoolDown() > 0;
    }
    /** pistol, smg, rifle, dmr, sniper, shotgun, mg, rpg */
    static String type(ItemStack st) {
        IGun g = IGun.getIGunOrNull(st);
        if (g == null) return "rifle";
        return TYPE.computeIfAbsent(g.getGunId(st), id -> TimelessAPI.getCommonGunIndex(id).map(i -> i.getType()).orElse("rifle"));
    }
    static void init() { net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(Tacz::fire); }
    static void fire(GunFireEvent e) {
        if (e.getLogicalSide().isClient() && e.getShooter() == Minecraft.getInstance().player) Motion.shotAt = System.currentTimeMillis();
    }
}
