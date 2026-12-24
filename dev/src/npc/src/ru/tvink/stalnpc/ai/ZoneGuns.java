package ru.tvink.stalnpc.ai;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.item.ItemStack;
import ru.tvink.stalnpc.NpcEntity;

import java.lang.reflect.Method;
import java.util.HashMap;
import java.util.Map;
import java.util.Optional;

/**
 * Стандартные пушки TACZ из сборки убраны. НПС, которому когда-то выдали такую (яйца, старые точки, сохранённые бойцы),
 * получает ближайшую пушку Зоны — иначе в руках розовая заглушка и выстрелить он не может.
 */
public final class ZoneGuns {
    private ZoneGuns() {}
    private static final Map<String, String> MAP = new HashMap<>(); private static final Map<String, Boolean> KNOWN = new HashMap<>(); private static Method index; private static boolean off;
    static {
        String[] p = ("ak47 akm type_81 akm sks_tactical svd aa12 usas ai_awp l96a1 b93r beretta cz75 beretta db_short mossberg db_long r870 deagle_golden deagle timeless50 deagle fn_fal scarh g36k g36 glock_17 usp hk416d hk416 hk_g3 g28 "
                + "hk_mp5a5 vityaz m107 l96a1 m1911 usp m16a1 m4a1 m16a4 m4a1 m700 sv98 m870 r870 m95 l96a1 mk14 sr25 p320 usp qbz_95 aug qbz_191 hk416 scar_h scarh scar_l scarl spas_12 spas m1014 spas springfield1873 sv98 ump45 evo3 uzi mp7 vector45 vector minigun m249 sig_mcx lr300 mpx vityaz kar98 sv98").split(" ");
        for (int i = 0; i + 1 < p.length; i += 2) MAP.put(p[i], p[i + 1]);
    }
    private static boolean known(String id) {
        if (off) return true; Boolean k = KNOWN.get(id); if (k != null) return k;
        try { if (index == null) index = Class.forName("com.tacz.guns.api.TimelessAPI").getMethod("getCommonGunIndex", ResourceLocation.class); boolean r = ((Optional<?>) index.invoke(null, new ResourceLocation(id))).isPresent(); KNOWN.put(id, r); return r; }
        catch (Throwable t) { off = true; return true; }
    }
    public static void reset() { KNOWN.clear(); }
    /** заменить пушку, которой нет в игре; true — заменил */
    public static boolean fix(ItemStack s) {
        CompoundTag t = s.getTag(); if (t == null || !t.contains("GunId")) return false; String id = t.getString("GunId"); if (id.isEmpty() || known(id)) return false;
        String n = id.substring(id.indexOf(':') + 1), z = MAP.getOrDefault(n, n); if (!known("zone:" + z)) z = switch (WeaponProfile.classify(n)) { case SNIPER -> "svd"; case SHOTGUN -> "mossberg"; case PISTOL -> "beretta"; case SMG -> "vityaz"; case LMG -> "rpk"; default -> "ak74m"; };
        z = "zone:" + z;
        if (!known(z)) {                                                              // пака «Оружие Зоны» в этой сборке нет — ближайшая стандартная
            z = "tacz:" + n; if (!known(z)) { z = null; for (var m : MAP.entrySet()) if (m.getValue().equals(n) && known("tacz:" + m.getKey())) { z = "tacz:" + m.getKey(); break; } }
            if (z == null) z = "tacz:" + switch (WeaponProfile.classify(n)) { case SNIPER -> "ai_awp"; case SHOTGUN -> "m870"; case PISTOL -> "glock_17"; case SMG -> "hk_mp5a5"; case LMG -> "rpk"; default -> "ak47"; };
            if (!known(z)) return false;
        }
        t.putString("GunId", z); for (String k : t.getAllKeys().toArray(new String[0])) if (k.startsWith("Attachment")) t.remove(k); return true;
    }
    static void check(NpcEntity n) { ItemStack s = n.getItemBySlot(EquipmentSlot.MAINHAND); if (!s.isEmpty() && fix(s)) n.setItemSlot(EquipmentSlot.MAINHAND, s.copy()); ItemStack o = n.getItemBySlot(EquipmentSlot.OFFHAND); if (!o.isEmpty()) fix(o); }
}
