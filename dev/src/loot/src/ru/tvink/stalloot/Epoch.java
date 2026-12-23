package ru.tvink.stalloot;

import java.lang.reflect.Method;
import net.minecraft.core.BlockPos;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.level.Level;

/** «Поколение» добычи: в рейде — номер рейда, в обычном мире — раз в N минут. Сменилось — ящик снова полный */
final class Epoch {
    private static Method raid; private static boolean looked;
    static boolean raid(Level l) { return l.dimension().location().getNamespace().equals("stalraid"); }
    static long of(ServerLevel l, BlockPos p) {
        if (raid(l)) { if (!looked) { looked = true; try { raid = Class.forName("ru.tvink.stalraid.Raids").getMethod("epoch", ServerLevel.class, int.class, int.class); } catch (ReflectiveOperationException e) { LootMod.LOG.warn("[добыча] нет stalraid", e); } } try { return raid == null ? 0 : (long) raid.invoke(null, l, p.getX(), p.getZ()); } catch (ReflectiveOperationException e) { return 0; } }
        return Tables.minutes <= 0 ? 0 : (l.getGameTime() + Math.floorMod(p.asLong() * 31, 1200L * Tables.minutes)) / (1200L * Tables.minutes);
    }
}
