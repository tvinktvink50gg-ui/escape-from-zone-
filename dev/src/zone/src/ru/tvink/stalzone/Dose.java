package ru.tvink.stalzone;

import net.minecraft.core.BlockPos;
import net.minecraft.core.NonNullList;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.event.TickEvent;
import ru.tvink.stalarts.Belt;
import ru.tvink.stalarts.Rad;
import ru.tvink.stalarts.StalArts;

/** Раз в секунду считает дозу от очагов вокруг игрока и добавляет заражение через «Артефакты Зоны». */
final class Dose {
    private Dose() {}
    static final int RH = 8, RV = 5;

    static void tick(TickEvent.PlayerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.player instanceof ServerPlayer sp)) return;
        if (sp.tickCount % 20 != 7 || sp.isCreative() || sp.isSpectator()) return;
        ServerLevel lvl = sp.serverLevel();
        float[] dose = new float[Contam.values().length];
        boolean any = false;
        BlockPos c = sp.blockPosition();
        BlockPos.MutableBlockPos m = new BlockPos.MutableBlockPos();
        double ex = sp.getX(), ey = sp.getY() + 1.0, ez = sp.getZ();
        for (int dy = -RV; dy <= RV; dy++)
            for (int dx = -RH; dx <= RH; dx++)
                for (int dz = -RH; dz <= RH; dz++) {
                    m.set(c.getX() + dx, c.getY() + dy, c.getZ() + dz);
                    BlockState s = lvl.getBlockState(m);
                    if (!(s.getBlock() instanceof ContamBlock cb)) continue;
                    int l = s.getValue(ContamBlock.LEVEL);
                    double ddx = m.getX() + 0.5 - ex, ddy = m.getY() + 0.5 - ey, ddz = m.getZ() + 0.5 - ez;
                    double d = Math.sqrt(ddx * ddx + ddy * ddy + ddz * ddz), r = Contam.RADIUS[l];
                    if (d >= r) continue;
                    double k = 1 - d / r;
                    dose[cb.type.ordinal()] += (float) (Contam.DOSE[l] * (0.25 + 0.75 * k * k));
                    any = true;
                }
        if (!any) return;
        NonNullList<ItemStack> gear = Rad.gear(sp, Belt.load(sp));
        for (Contam t : Contam.values()) {
            float d = Math.min(dose[t.ordinal()], 6f);
            if (d <= 0) continue;
            Rad.Kind k = t.kind();
            float got = d * Rad.mult(gear, k.prot);
            if (got > 0) Rad.add(sp, k, got);
            if (t == Contam.RAD) {
                float vol = Math.min(1f, 0.35f + d * 0.25f);
                sp.playNotifySound(StalArts.GEIGER.get(), SoundSource.PLAYERS, vol, 0.9f + Math.min(d, 4f) * 0.08f);
            }
        }
    }
}
