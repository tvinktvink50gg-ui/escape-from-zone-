package ru.tvink.stalzone;

import net.minecraft.client.Minecraft;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.BlockParticleOption;
import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.state.BlockState;
import org.joml.Vector3f;

/** Значок очага (как у барьера) и цветная пыль — только когда в руке предмет очага. */
final class ClientFx {
    private ClientFx() {}

    static void marker(BlockState s, Level level, BlockPos pos, RandomSource r, Contam type) {
        Player p = Minecraft.getInstance().player;
        if (p == null || !(StalZone.isContamItem(p.getMainHandItem()) || StalZone.isContamItem(p.getOffhandItem()))) return;
        level.addParticle(new BlockParticleOption(ParticleTypes.BLOCK_MARKER, s), pos.getX() + 0.5, pos.getY() + 0.5, pos.getZ() + 0.5, 0, 0, 0);
        int c = type.color; int lvl = s.getValue(ContamBlock.LEVEL);
        Vector3f col = new Vector3f(((c >> 16) & 255) / 255f, ((c >> 8) & 255) / 255f, (c & 255) / 255f);
        for (int i = 0; i < lvl * 2; i++) {
            double a = r.nextDouble() * Math.PI * 2, d = r.nextDouble() * Contam.RADIUS[lvl];
            level.addParticle(new DustParticleOptions(col, 1.2f), pos.getX() + 0.5 + Math.cos(a) * d, pos.getY() + 0.2 + r.nextDouble(),
                    pos.getZ() + 0.5 + Math.sin(a) * d, 0, 0.01, 0);
        }
    }
}
