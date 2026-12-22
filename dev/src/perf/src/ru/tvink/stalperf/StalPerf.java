package ru.tvink.stalperf;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.Mob;
import net.minecraft.world.entity.MobSpawnType;
import net.minecraft.world.entity.TamableAnimal;
import net.minecraft.world.entity.player.Player;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.living.MobSpawnEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.List;

/**
 * Разгрузка сервера:
 * 1) мобы (NPC, мутанты) дальше SLEEP блоков от любого игрока «спят» — без ИИ и поиска пути; рядом с игроком просыпаются;
 * 2) лимит естественного появления мутантов: не больше AREA_CAP рядом и LEVEL_CAP на весь мир.
 */
@Mod("stalperf")
public class StalPerf {
    static final double SLEEP = 48, WAKE = 40;            // засыпают дальше 48, просыпаются ближе 40 (без дребезга на границе)
    static final String TAG = "stalperf_sleep";
    static final String MUTANTS = "stalkercubedr";
    static final int AREA_CAP = 10, LEVEL_CAP = 40;
    static final double AREA = 96;

    public StalPerf() {
        MinecraftForge.EVENT_BUS.addListener(StalPerf::tick);
        MinecraftForge.EVENT_BUS.addListener(StalPerf::spawn);
    }

    static int t;

    static void tick(TickEvent.LevelTickEvent e) {
        if (e.phase != TickEvent.Phase.END || !(e.level instanceof ServerLevel lvl)) return;
        if ((++t & 15) != 0) return;                       // раз в 16 тиков (~0.8 с)
        List<? extends Player> players = lvl.players();
        for (Entity ent : lvl.getAllEntities()) {
            if (!(ent instanceof Mob m) || !m.isAlive()) continue;
            boolean mine = m.getTags().contains(TAG);
            if (!mine && (m.isNoAi() || m instanceof TamableAnimal || m.isLeashed() || m.isVehicle() || m.isPassenger())) continue;
            double near = Double.MAX_VALUE;
            for (Player p : players) if (!p.isSpectator()) near = Math.min(near, p.distanceToSqr(m));
            // НПС сталкеры воюют и дальше 48 блоков: порог 88, а кто уже в бою — не засыпает вовсе (иначе снайпер — мишень в тире)
            var key = ForgeRegistries.ENTITY_TYPES.getKey(m.getType());
            boolean npc = key != null && "stalnpc".equals(key.getNamespace());
            double sleep = npc ? 88 : SLEEP, wake = npc ? 80 : WAKE;
            if (!mine && near > sleep * sleep && m.onGround() && !(npc && m.getTarget() != null)) {
                m.setNoAi(true); m.addTag(TAG);
            } else if (mine && near < wake * wake) {
                m.setNoAi(false); m.removeTag(TAG);
            }
        }
    }

    static boolean mutant(Entity e) {
        var k = ForgeRegistries.ENTITY_TYPES.getKey(e.getType());
        return k != null && MUTANTS.equals(k.getNamespace()) && e instanceof net.minecraft.world.entity.monster.Enemy;
    }

    static void spawn(MobSpawnEvent.FinalizeSpawn e) {
        MobSpawnType st = e.getSpawnType();
        if (st != MobSpawnType.NATURAL && st != MobSpawnType.CHUNK_GENERATION && st != MobSpawnType.PATROL) return;
        Mob m = e.getEntity();
        if (!mutant(m) || !(e.getLevel() instanceof ServerLevel lvl)) return;
        int all = 0, area = 0;
        for (Entity x : lvl.getAllEntities()) {
            if (!mutant(x) || !x.isAlive()) continue;
            all++;
            if (x.distanceToSqr(m) < AREA * AREA) area++;
        }
        if (all >= LEVEL_CAP || area >= AREA_CAP) e.setSpawnCancelled(true);
    }
}
