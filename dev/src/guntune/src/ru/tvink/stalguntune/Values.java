package ru.tvink.stalguntune;

import com.tacz.guns.resource.pojo.data.gun.BulletData;
import com.tacz.guns.resource.pojo.data.gun.ExtraDamage;
import com.tacz.guns.resource.pojo.data.gun.GunData;
import com.tacz.guns.resource.pojo.data.gun.GunRecoilKeyFrame;
import com.tacz.guns.resource.pojo.data.gun.InaccuracyType;

import java.lang.reflect.Field;
import java.util.EnumMap;
import java.util.Map;
import java.util.WeakHashMap;

/** Настраиваемые величины пушки. Форма кривых (отдача по времени, спад урона по дальности, разброс в беге/присяде)
 *  берётся из значений пака, запомненных при первой правке, — поэтому из нуля можно вернуться к любому числу. */
public final class Values {
    public static final int N = 9;
    public static final String[] NAMES = {"Урон", "Скорострельность (выстр./мин)", "Отдача вертикальная", "Отдача горизонтальная",
            "Разброс от бедра", "Разброс в прицеле", "Пробитие брони", "Множитель в голову", "Скорость пули"};

    static Field f(Class<?> c, String n) {
        try { Field x = c.getDeclaredField(n); x.setAccessible(true); return x; } catch (Exception e) { throw new RuntimeException(e); }
    }
    static final Field RPM = f(GunData.class, "roundsPerMinute"), DMG = f(BulletData.class, "damageAmount"), SPD = f(BulletData.class, "speed"),
            ARM = f(ExtraDamage.class, "armorIgnore"), HEAD = f(ExtraDamage.class, "headShotMultiplier"), PAIR = f(ExtraDamage.DistanceDamagePair.class, "damage");

    /** исходная форма данных пушки (из пака) */
    static final class Base {
        float[][] pitch, yaw;          // значения ключей отдачи
        float pitchPeak, yawPeak;
        float[] pairs;                 // урон по дальности / урон вблизи
        Map<InaccuracyType, Float> inacc = new EnumMap<>(InaccuracyType.class);
    }
    static final Map<GunData, Base> BASE = new WeakHashMap<>();

    static float peak(GunRecoilKeyFrame[] k) {
        float m = 0;
        if (k != null) for (GunRecoilKeyFrame f : k) for (float v : f.getValue()) m = Math.max(m, Math.abs(v));
        return m;
    }
    static float[][] copy(GunRecoilKeyFrame[] k) {
        if (k == null) return null;
        float[][] a = new float[k.length][];
        for (int i = 0; i < k.length; i++) a[i] = k[i].getValue().clone();
        return a;
    }

    static Base base(GunData d) {
        return BASE.computeIfAbsent(d, x -> {
            Base b = new Base();
            b.pitch = copy(d.getRecoil().getPitch()); b.yaw = copy(d.getRecoil().getYaw());
            b.pitchPeak = peak(d.getRecoil().getPitch()); b.yawPeak = peak(d.getRecoil().getYaw());
            ExtraDamage e = d.getBulletData().getExtraDamage();
            if (e != null && e.getDamageAdjust() != null && !e.getDamageAdjust().isEmpty()) {
                float d0 = e.getDamageAdjust().getFirst().getDamage(); int i = 0;
                b.pairs = new float[e.getDamageAdjust().size()];
                for (ExtraDamage.DistanceDamagePair p : e.getDamageAdjust()) b.pairs[i++] = d0 > 1e-6f ? p.getDamage() / d0 : 1f;
            }
            b.inacc.putAll(d.getInaccuracy());
            return b;
        });
    }

    public static float[] read(GunData d) {
        float[] v = new float[N];
        BulletData bd = d.getBulletData(); ExtraDamage x = bd.getExtraDamage();
        v[0] = bd.getDamageAmount();
        if (x != null && x.getDamageAdjust() != null && !x.getDamageAdjust().isEmpty()) v[0] = x.getDamageAdjust().getFirst().getDamage();   // TACZ берёт урон из таблицы по дальности
        v[1] = d.getRoundsPerMinute();
        v[2] = peak(d.getRecoil().getPitch());
        v[3] = peak(d.getRecoil().getYaw());
        v[4] = d.getInaccuracy(InaccuracyType.STAND);
        v[5] = d.getInaccuracy(InaccuracyType.AIM);
        v[6] = x == null ? 0 : x.getArmorIgnore();
        v[7] = x == null ? 1 : x.getHeadShotMultiplier();
        v[8] = bd.getSpeed();
        return v;
    }

    static void recoil(GunRecoilKeyFrame[] k, float[][] orig, float origPeak, float to) {
        if (k == null || orig == null) return;
        for (int i = 0; i < k.length && i < orig.length; i++) {
            float[] v = orig[i].clone();
            for (int j = 0; j < v.length; j++) v[j] = origPeak > 1e-6f ? v[j] * to / origPeak : (j == 0 ? -to : to);
            k[i].setValue(v);
        }
    }

    public static void apply(GunData d, float[] v) {
        try {
            Base b = base(d);
            BulletData bd = d.getBulletData(); ExtraDamage x = bd.getExtraDamage();
            DMG.setFloat(bd, Math.max(0, v[0]));
            if (x != null && b.pairs != null) { int i = 0; for (ExtraDamage.DistanceDamagePair p : x.getDamageAdjust()) PAIR.setFloat(p, Math.max(0, v[0]) * b.pairs[Math.min(i++, b.pairs.length - 1)]); }
            RPM.setInt(d, Math.max(1, Math.round(v[1])));
            recoil(d.getRecoil().getPitch(), b.pitch, b.pitchPeak, v[2]);
            recoil(d.getRecoil().getYaw(), b.yaw, b.yawPeak, v[3]);
            Map<InaccuracyType, Float> m = new EnumMap<>(InaccuracyType.class);
            float st = b.inacc.getOrDefault(InaccuracyType.STAND, 0f);
            for (var en : b.inacc.entrySet()) {                    // бег/присед/лёжа — в той же пропорции к «стоя», что в паке
                InaccuracyType t = en.getKey();
                if (t == InaccuracyType.AIM) m.put(t, v[5]);
                else if (t == InaccuracyType.STAND) m.put(t, v[4]);
                else m.put(t, st > 1e-6f ? en.getValue() * v[4] / st : v[4]);
            }
            m.putIfAbsent(InaccuracyType.STAND, v[4]); m.putIfAbsent(InaccuracyType.AIM, v[5]);
            d.setInaccuracy(m);
            if (x != null) { ARM.setFloat(x, Math.max(0, Math.min(1, v[6]))); HEAD.setFloat(x, Math.max(0, v[7])); }
            SPD.setFloat(bd, Math.max(1, v[8]));
        } catch (Exception e) { StalGunTune.LOG.error("не удалось применить настройку", e); }
    }

    public static boolean same(float[] a, float[] b) {
        for (int i = 0; i < N; i++) if (Math.abs(a[i] - b[i]) > 1e-3f * Math.max(1, Math.abs(b[i]))) return false;
        return true;
    }
}
