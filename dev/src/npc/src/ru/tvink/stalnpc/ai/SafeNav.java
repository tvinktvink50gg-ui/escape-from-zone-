package ru.tvink.stalnpc.ai;

import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.ai.navigation.GroundPathNavigation;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.pathfinder.BlockPathTypes;
import net.minecraft.world.level.pathfinder.PathFinder;
import net.minecraft.world.level.pathfinder.WalkNodeEvaluator;
import ru.tvink.stalnpc.AiConfig;

/**
 * Навигация НПС, которая обходит аномалии: клетки ближе AiConfig.anomalyAvoid к аномалии считаются
 * «опасными» (DAMAGE_OTHER, штраф 16) — путь идёт в обход, а насквозь — только если иначе никак.
 * Верх ящиков и низких стенок (CoverFinder.obstacle) тоже со штрафом: обойти, если крюк до ~14 блоков; своё укрытие — до ~40.
 */
public class SafeNav extends GroundPathNavigation {
    public SafeNav(Mob mob, Level lv) { super(mob, lv); }

    @Override protected PathFinder createPathFinder(int maxVisited) {
        this.nodeEvaluator = new Eval();
        this.nodeEvaluator.setCanPassDoors(true);
        return new PathFinder(this.nodeEvaluator, maxVisited);
    }

    static final class Eval extends WalkNodeEvaluator {
        @Override public BlockPathTypes getBlockPathType(BlockGetter lv, int x, int y, int z, Mob mob) {
            BlockPathTypes t = super.getBlockPathType(lv, x, y, z, mob);
            if (mob != null && AiConfig.anomalyAvoid > 0 && t == BlockPathTypes.WALKABLE
                    && Anomalies.near(mob.level(), x, y, z, AiConfig.anomalyAvoid)) return BlockPathTypes.DAMAGE_OTHER;
            return t;
        }

        private final it.unimi.dsi.fastutil.longs.Long2ByteOpenHashMap top = new it.unimi.dsi.fastutil.longs.Long2ByteOpenHashMap();
        @Override public void done() { super.done(); top.clear(); }

        @Override public int getNeighbors(net.minecraft.world.level.pathfinder.Node[] out, net.minecraft.world.level.pathfinder.Node from) {
            int n = super.getNeighbors(out, from);
            net.minecraft.core.BlockPos own = null;
            if (mob instanceof ru.tvink.stalnpc.NpcEntity e) { Brain b = Brain.of(e); if (b != null && b.bb.cover != null) own = b.bb.cover.pos; }
            for (int i = 0; i < n; i++) {
                var p = out[i];
                if (p.costMalus < 0) continue;
                long k = net.minecraft.core.BlockPos.asLong(p.x, p.y, p.z);
                byte v = top.get(k);
                if (v == 0) { v = (byte) (CoverFinder.obstacle(level, p.x, p.y, p.z) ? 1 : 2); top.put(k, v); }
                if (v != 1) continue;
                boolean mine = own != null && Math.abs(own.getX() - p.x) <= 2 && Math.abs(own.getZ() - p.z) <= 2;
                p.costMalus = Math.max(p.costMalus, mine ? 40f : 14f);
            }
            return n;
        }
    }
}
