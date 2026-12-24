package ru.tvink.stalface.client;

import com.tacz.guns.api.TimelessAPI;
import com.tacz.guns.api.entity.IGunOperator;
import com.tacz.guns.api.event.common.GunFireEvent;
import com.tacz.guns.api.item.IGun;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.fml.ModList;

import java.util.HashMap;
import java.util.Map;
import java.util.function.Consumer;

/** Всё, что нужно от TACZ: пушка ли в руках, какая, целится ли, перезаряжает ли */
final class TaczLink {
    private TaczLink() {}
    static final boolean ON = ModList.get().isLoaded("tacz");
    record Kind(boolean pistol, boolean heavy, float support) {}
    private static final Map<String, Kind> KINDS = new HashMap<>();
    static boolean gun(ItemStack s) { return ON && !s.isEmpty() && In.gun(s); }
    static Kind kind(ItemStack s) { return In.kind(s); }
    static String id(ItemStack s) { return gun(s) ? In.id(s) : null; }
    static boolean aims(LivingEntity e) { return ON && IGunOperator.fromLivingEntity(e).getSynAimingProgress() > .35f; }
    static boolean reloads(LivingEntity e) { return ON && IGunOperator.fromLivingEntity(e).getSynReloadState().getStateType().isReloading(); }
    static void fire(Consumer<LivingEntity> f) { if (ON) MinecraftForge.EVENT_BUS.addListener((GunFireEvent e) -> { if (e.getShooter() != null && e.getShooter().level().isClientSide) f.accept(e.getShooter()); }); }
    private static final class In {
        static String id(ItemStack s) { return IGun.getIGunOrNull(s).getGunId(s).toString(); }
        static boolean gun(ItemStack s) { return IGun.getIGunOrNull(s) != null; }
        static Kind kind(ItemStack s) {
            var g = IGun.getIGunOrNull(s); if (g == null) return new Kind(false, false, 8);
            return KINDS.computeIfAbsent(g.getGunId(s).toString(), k -> { String t = TimelessAPI.getClientGunIndex(g.getGunId(s)).map(i -> i.getType()).orElse("rifle"); return new Kind(t.equals("pistol"), t.equals("sniper") || t.equals("mg") || t.equals("shotgun"), t.equals("smg") ? 6 : t.equals("sniper") || t.equals("mg") ? 9 : 8); });
        }
    }
}
