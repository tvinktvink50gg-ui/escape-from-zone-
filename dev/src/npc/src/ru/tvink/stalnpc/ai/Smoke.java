package ru.tvink.stalnpc.ai;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.Vec3;

import java.util.ArrayList;
import java.util.List;

/**
 * Дымовые завесы. Сервер помнит облака (центр, радиус, до какого тика) и считает их непрозрачными:
 * видимость НПС (Perception, Sense) сквозь дым пропадает — луч «глаза → глаза» пересекает шар облака.
 * Игрокам облако рисует клиент (client/SmokeClient) по пакету ZoneNet.SmokePkt — сами частицы по сети не гоняются.
 */
public final class Smoke {
    private Smoke() {}
    public record Cloud(String dim, Vec3 c, double r, long until) {}
    private static final List<Cloud> CLOUDS = new ArrayList<>();

    public static void add(ServerLevel lv, Vec3 c, double r, int ticks) {
        long now = lv.getGameTime();
        CLOUDS.removeIf(x -> x.until < now);
        CLOUDS.add(new Cloud(lv.dimension().location().toString(), c, r, now + ticks));
        for (ServerPlayer p : lv.players())
            if (p.distanceToSqr(c) < 128 * 128) ZoneNet.smoke(p, c, (float) r, ticks);
    }

    /** перекрывает ли дым линию a→b (облако «съёжено» на 15 % — у краёв видно сквозь дымку) */
    public static boolean blocks(Level lv, Vec3 a, Vec3 b) {
        if (CLOUDS.isEmpty()) return false;
        long now = lv.getGameTime();
        String dim = lv.dimension().location().toString();
        for (Cloud cl : CLOUDS) {
            if (cl.until < now || !cl.dim.equals(dim)) continue;
            double r = cl.r * 0.85;
            Vec3 ab = b.subtract(a), ac = cl.c.subtract(a);
            double len2 = ab.lengthSqr();
            double t = len2 < 1e-6 ? 0 : Math.max(0, Math.min(1, ac.dot(ab) / len2));
            if (a.add(ab.scale(t)).distanceToSqr(cl.c) < r * r) return true;
        }
        return false;
    }
}
