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
    }
}
