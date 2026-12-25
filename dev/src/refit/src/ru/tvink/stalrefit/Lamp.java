package ru.tvink.stalrefit;

import com.tacz.guns.api.item.IGun;
import com.tacz.guns.api.item.attachment.AttachmentType;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.item.ItemStack;

import java.util.Map;

/** Фонари и ЛЦУ на оружии: какие детали светят и как, что включено. Состояние лежит в самой пушке (StalLamp) — его видят все.
 *  Бит 1 — фонарь, бит 2 — луч; нет записи — включено всё. */
public final class Lamp {
    /** дальность (блоков), половина угла яркого пятна и всего луча (градусы), сила, цвет */
    public record Spec(float range, float inner, float outer, float power, float r, float g, float b) {}
    public static final Map<String, Spec> SPEC = Map.of(
        "zone:light_tube", new Spec(56, 6, 23, 6.0f, .96f, .98f, 1f), "zone:light_mini", new Spec(36, 9, 30, 4.6f, .96f, .98f, 1f), "zone:light_old", new Spec(28, 13, 36, 3.9f, 1f, .80f, .52f),
        "zone:laser_combo", new Spec(38, 8, 27, 4.8f, .96f, .98f, 1f), "zone:light_pistol", new Spec(34, 9, 29, 4.6f, .96f, .98f, 1f), "zone:combo_pistol", new Spec(30, 9, 29, 4.2f, .96f, .98f, 1f));
    public static final Map<String, Integer> BEAM = Map.of("zone:laser_red", 0xFF2A1C, "zone:laser_box", 0xFF2A1C, "zone:laser_pistol", 0xFF2A1C, "zone:laser_green", 0x3CFF50, "zone:laser_combo", 0x3CFF50, "zone:combo_pistol", 0x3CFF50);
    static final String TAG = "StalLamp";
    static final AttachmentType[] AT = {AttachmentType.EXTENDED_MAG, AttachmentType.LASER};

    public static boolean ours(ItemStack gun) { IGun g = IGun.getIGunOrNull(gun); if (g == null) return false; ResourceLocation id = g.getGunId(gun); return id != null && id.getNamespace().equals("zone"); }
    static String part(ItemStack gun, AttachmentType t) { IGun g = IGun.getIGunOrNull(gun); if (g == null) return ""; ResourceLocation id = g.getAttachmentId(gun, t); return id == null ? "" : id.toString(); }
    public static int mode(ItemStack gun) { CompoundTag t = gun.getTag(); return t == null || !t.contains(TAG) ? 3 : t.getByte(TAG); }
    /** фонарь на пушке, если есть (горит или нет — mode) */
    public static Spec light(ItemStack gun) { for (AttachmentType t : AT) { Spec s = SPEC.get(part(gun, t)); if (s != null) return s; } return null; }
    /** цвет луча или -1 */
    public static int beam(ItemStack gun) { return BEAM.getOrDefault(part(gun, AttachmentType.LASER), -1); }
    public static boolean lit(ItemStack gun) { return (mode(gun) & 1) != 0 && light(gun) != null; }

    /** следующее положение: оба → только фонарь → только луч → выключено; одно устройство — вкл/выкл */
    static int next(ItemStack gun) {
        boolean l = light(gun) != null, b = beam(gun) >= 0; int m = mode(gun) & ((l ? 1 : 0) | (b ? 2 : 0));
        if (l && b) return m == 3 ? 1 : m == 1 ? 2 : m == 2 ? 0 : 3; return l ? m ^ 1 : b ? m ^ 2 : -1;
    }
    static void set(ItemStack gun, int m) { gun.getOrCreateTag().putByte(TAG, (byte) m); }
}
