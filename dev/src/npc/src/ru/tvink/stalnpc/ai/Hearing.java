package ru.tvink.stalnpc.ai;

import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import net.minecraftforge.registries.ForgeRegistries;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcAccess;
import ru.tvink.stalnpc.NpcEntity;

import java.util.HashMap;
import java.util.Map;
import java.util.UUID;

/**
 * Слух. Шаги игрока (бег громче ходьбы, присед почти бесшумно) и выстрелы TACZ (появление пули — выстрел у стрелка).
 *  • тихий звук — НПС насторожится, повернётся и отряд сходит проверить (Intel.suspect → PatrolGoal);
 *  • громкий (выстрел, бег рядом) или уже знакомый враг — отряд узнаёт, где он примерно (Intel.report), и идёт в бой,
 *    даже не видя его: перебежками к месту звука;
 *  • за пределами своей территории звуки не интересуют.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Hearing {
    private Hearing() {}
    private static final Map<UUID, Vec3> PREV = new HashMap<>();

    @SubscribeEvent
    public static void tick(TickEvent.ServerTickEvent e) {
        if (e.phase != TickEvent.Phase.END || e.getServer().getTickCount() % 5 != 0) return;
        AiConfig.ensure();
        if (!AiConfig.hearing) return;
        for (ServerPlayer p : e.getServer().getPlayerList().getPlayers()) {
            Tells.check(p);
            Vec3 prev = PREV.put(p.getUUID(), p.position());
            if (prev == null || p.isSpectator() || p.isCreative()) continue;
            double v = p.position().subtract(prev).horizontalDistance() / 5.0;      // блоков за тик
            double r;
            if (p.isSprinting() && v > 0.12) r = AiConfig.hearSprint;
            else if (v > 0.05) r = p.isCrouching() ? 2.5 : AiConfig.hearWalk;
            else continue;
            noise(p, p.position(), r, p.isSprinting() && v > 0.12);
        }
    }

    @SubscribeEvent
    public static void shot(EntityJoinLevelEvent e) {
        if (e.getLevel().isClientSide() || !(e.getEntity() instanceof Projectile pr)) return;
        ResourceLocation k = ForgeRegistries.ENTITY_TYPES.getKey(e.getEntity().getType());
        if (k == null || !k.getNamespace().equals("tacz")) return;
        AiConfig.ensure();
        if (!AiConfig.hearing) return;
        Entity o = pr.getOwner();
        if (!(o instanceof LivingEntity src)) return;
        if (src instanceof Player p && (p.isCreative() || p.isSpectator())) return;
        nearMiss(src, pr);
        noise(src, src.position(), AiConfig.hearShot, true);                     // и выстрелы враждебных НПС слышны (свои — hostile() отсеивает)
    }

    /**
     * Пуля прошла рядом — «под огнём»: растёт подавление (прячется, мажет, дольше сидит в укрытии), и по свисту ясно,
     * откуда стреляют — даже если стрелка не видно. Раньше НПС «замечали» огонь только по попаданию.
     */
    static void nearMiss(LivingEntity src, Projectile pr) {
        if (AiConfig.nearMiss <= 0) return;
        Vec3 p0 = pr.position(), v = pr.getDeltaMovement();
        if (v.lengthSqr() < 1e-4) return;
        Vec3 u = v.normalize();
        double R = AiConfig.nearMiss;
        long now = src.level().getGameTime();
        for (NpcEntity n : src.level().getEntitiesOfClass(NpcEntity.class, new AABB(p0, p0.add(u.scale(80))).inflate(R))) {
            if (n == src || n.isFriend(src) || (src instanceof NpcEntity s && !NpcAccess.squad(n).isEmpty() && NpcAccess.squad(n).equalsIgnoreCase(NpcAccess.squad(s)))) continue;
            Vec3 c = n.getEyePosition().add(0, -0.4, 0);
            double t = c.subtract(p0).dot(u);
            if (t < 1 || t > 80) continue;
            double d = c.distanceTo(p0.add(u.scale(t)));
            if (d > R) continue;
            Brain b = Brain.of(n);
            if (b != null) { b.bb.suppression = Math.min(1f, b.bb.suppression + (0.12f + 0.2f * (float) (1 - d / R)) * b.bb.calm()); b.bb.lastShotAtAt = now; }
            TestBench.nearMiss(n);
            if (n.getMode() != 0 && hostile(n, src)) {
                Vec3 guess = src.position().add((n.getRandom().nextDouble() - 0.5) * 4, 0, (n.getRandom().nextDouble() - 0.5) * 4);
                Intel.report(n, src, guess, false);
                if (n.getTarget() == null && Sense.keep(n, src)) n.setTarget(src);
            }
        }
    }

    static void noise(LivingEntity src, Vec3 pos, double r, boolean loud) {
        for (NpcEntity n : src.level().getEntitiesOfClass(NpcEntity.class, new AABB(pos, pos).inflate(r, Math.min(r, 16), r)))
            if (n.position().distanceToSqr(pos) <= r * r) hear(n, src, pos, loud);
    }

    static boolean hostile(NpcEntity n, LivingEntity src) {
        if (n.getTarget() == src || Intel.about(n, src, 20L * 60) != null) return true;
        if (n.isFriend(src)) return false;
        if (src instanceof Player) return n.getMode() == 2 || n.isEnemy(src);
        return n.isEnemy(src);
    }

    static void hear(NpcEntity n, LivingEntity src, Vec3 pos, boolean loud) {
        if (n.getMode() == 0 || !hostile(n, src)) return;
        Gunner.ready(n);
        Zone z = Sense.zone(n);
        if (z != null && z.distXZ(pos) > z.limit() + AiConfig.engage) return;
        double spread = loud ? 3 : 1.5;                                          // на слух — примерно
        Vec3 guess = pos.add((n.getRandom().nextDouble() - 0.5) * 2 * spread, 0, (n.getRandom().nextDouble() - 0.5) * 2 * spread);
        boolean known = n.getTarget() == src || Intel.about(n, src, 20L * 60) != null;
        if (known || loud) {
            Intel.report(n, src, guess, false);
            if (n.getTarget() == null && Sense.keep(n, src)) n.setTarget(src);
        } else {
            Intel.suspect(n, guess);
            if (!NpcAccess.stationary(n) || n.getTarget() == null) n.getLookControl().setLookAt(guess.x, guess.y + 1.5, guess.z, 20f, 20f);
        }
    }
}
