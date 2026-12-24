package ru.tvink.stalnpc.ai;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.world.item.ItemStack;

import java.util.Locale;

/**
 * Класс оружия по id пушки TACZ (тег GunId, напр. "tacz:ak47").
 * От класса зависят: на какой дистанции НПС хочет драться, длина очереди, паузы, разброс.
 * Свои пушки добавляются в {@link #classify} по куску имени.
 */
public enum WeaponProfile {
    //            мин  лучш  макс  очередь  пауза(с)  разброс  скорость пули (блок/тик, для упреждения)
    PISTOL       ( 0,   10,   34,   2,       0.45f,    1.10f,   12),
    SMG          ( 0,   12,   44,   6,       0.55f,    1.20f,   14),
    SHOTGUN      ( 0,    6,   22,   1,       0.75f,    1.00f,   10),
    RIFLE        ( 4,   22,   55,   4,       0.75f,    1.00f,   20),
    LMG          ( 6,   26,   60,   9,       1.00f,    1.25f,   20),
    SNIPER       (10,   40,   90,   1,       1.60f,    0.45f,   30);

    public final float minRange, bestRange, maxRange, burstPause, spread, bulletSpeed;
    public final int burst;

    WeaponProfile(float min, float best, float max, int burst, float pause, float spread, float speed) {
        minRange = min; bestRange = best; maxRange = max; this.burst = burst; burstPause = pause; this.spread = spread; bulletSpeed = speed;
    }

    public static WeaponProfile of(ItemStack gun) {
        CompoundTag t = gun.getTag();
        String id = t != null ? t.getString("GunId") : "";
        if (id.isEmpty()) id = gun.getItem().toString();
        return classify(id.toLowerCase(Locale.ROOT));
    }

    static WeaponProfile classify(String id) {
        if (has(id, "awp", "m700", "m95", "svd", "sniper", "kar98", "mosin", "m107", "vintorez", "vss", "ai_awp", "gauss", "izdelie", "l96", "sr25", "m24", "sv98", "sv_98")) return SNIPER;
        if (has(id, "shotgun", "m870", "aa12", "spas", "saiga", "db_short", "toz", "ithaca", "m1014", "mossberg", "r870")) return SHOTGUN;
        if (has(id, "glock", "deagle", "p320", "m1911", "pistol", "cz75", "makarov", "b93r", "fn57", "revolver", "beretta", "usp", "desert", "m9_", "tt33", "fort12")) return PISTOL;
        if (has(id, "uzi", "mp5", "vector", "ump", "p90", "mp7", "ppsh", "bizon", "vityaz", "evo3", "smg")) return SMG;
        if (has(id, "rpk", "m249", "pkm", "pkp", "mg42", "mg_42", "lmg", "minigun", "bren")) return LMG;
        return RIFLE; // АК, М4, АС «Вал» и всё остальное
    }

    private static boolean has(String id, String... keys) { for (String k : keys) if (id.contains(k)) return true; return false; }
}
