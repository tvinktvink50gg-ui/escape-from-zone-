package ru.tvink.stalguntune;

import com.tacz.guns.resource.pojo.data.gun.BulletData;
import com.tacz.guns.resource.pojo.data.gun.GunData;
import com.tacz.guns.resource.pojo.data.gun.GunRecoilKeyFrame;
import com.tacz.guns.resource.pojo.data.gun.InaccuracyType;

import java.lang.reflect.Field;
import java.util.EnumMap;
import java.util.Map;

/** Шесть настраиваемых величин пушки: урон, выстр./мин, отдача вверх, отдача вбок, разброс от бедра, разброс в прицеле. */
public final class Values {
    public static final int N = 6;
    public static final String[] NAMES = {"Урон", "Скорострельность (выстр./мин)", "Отдача вертикальная", "Отдача горизонтальная",
            "Разброс от бедра", "Разброс в прицеле"};

    static Field f(Class<?> c, String n) {
        try { Field x = c.getDeclaredField(n); x.setAccessible(true); return x; } catch (Exception e) { throw new RuntimeException(e); }
    }
    static final Field RPM = f(GunData.class, "roundsPerMinute"), DMG = f(BulletData.class, "damageAmount");

    static float peak(GunRecoilKeyFrame[] k) {
        float m = 0;
        if (k != null) for (GunRecoilKeyFrame f : k) for (float v : f.getValue()) m = Math.max(m, Math.abs(v));
        return m;
    }

    static void scale(GunRecoilKeyFrame[] k, float to) {
        if (k == null) return;
        float p = peak(k);
        for (GunRecoilKeyFrame f : k) {
            float[] v = f.getValue().clone();
            for (int i = 0; i < v.length; i++) v[i] = p > 1e-6f ? v[i] * to / p : (i == 0 ? -to : to) * (k.length > 1 && f.getTime() > 0 ? 0 : 1);
            f.setValue(v);
        }
    }

    public static float[] read(GunData d) {
        float[] v = new float[N];
        v[0] = d.getBulletData().getDamageAmount();
        v[1] = d.getRoundsPerMinute();
        v[2] = peak(d.getRecoil().getPitch());
        v[3] = peak(d.getRecoil().getYaw());
        v[4] = d.getInaccuracy(InaccuracyType.STAND);
        v[5] = d.getInaccuracy(InaccuracyType.AIM);
        return v;
    }

    public static void apply(GunData d, float[] v) {
        try {
            float[] old = read(d);
            DMG.setFloat(d.getBulletData(), v[0]);
            RPM.setInt(d, Math.max(1, Math.round(v[1])));
            if (Math.abs(old[2] - v[2]) > 1e-5f) scale(d.getRecoil().getPitch(), v[2]);
            if (Math.abs(old[3] - v[3]) > 1e-5f) scale(d.getRecoil().getYaw(), v[3]);
            Map<InaccuracyType, Float> m = new EnumMap<>(InaccuracyType.class);
            m.putAll(d.getInaccuracy());
            float k = old[4] > 1e-6f ? v[4] / old[4] : 1f;          // бег/присед/лёжа — в той же пропорции, что стоя
            for (InaccuracyType t : InaccuracyType.values()) {
                if (t == InaccuracyType.AIM) m.put(t, v[5]);
                else if (t == InaccuracyType.STAND) m.put(t, v[4]);
                else if (m.containsKey(t)) m.put(t, old[4] > 1e-6f ? m.get(t) * k : v[4]);
            }
            d.setInaccuracy(m);
        } catch (Exception e) { StalGunTune.LOG.error("не удалось применить настройку", e); }
    }

    public static boolean same(float[] a, float[] b) {
        for (int i = 0; i < N; i++) if (Math.abs(a[i] - b[i]) > 1e-3f * Math.max(1, Math.abs(b[i]))) return false;
        return true;
    }
}
