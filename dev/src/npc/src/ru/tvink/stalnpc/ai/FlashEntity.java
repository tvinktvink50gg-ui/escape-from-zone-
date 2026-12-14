package ru.tvink.stalnpc.ai;

import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.effect.MobEffectInstance;
import net.minecraft.world.effect.MobEffects;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

/**
 * Светошумовая граната («Заря»): летит и отскакивает как Ф-1, но не ранит. Вспышка ослепляет всех,
 * кто её видит (луч от вспышки до глаз не перекрыт блоками) в радиусе AiConfig.flashRadius:
 *  • сила = близость × (смотрел на вспышку ? 1 : 0,45);
 *  • игроку — белый экран на 1–5 с (пакет на клиент), замедление, при сильной вспышке — тошнота;
 *  • НПС — оглушение (не стреляет, не думает, крутит головой) до 5 с; прочим мобам — слепота и замедление.
 */
public class FlashEntity extends GrenadeEntity {
    public FlashEntity(EntityType<? extends FlashEntity> type, Level lv) { super(type, lv); }
    public FlashEntity(Level lv, LivingEntity owner) { super(AiRegistry.FLASH_TYPE, lv, owner); }

    @Override protected int fuseTicks() { AiConfig.ensure(); return Math.round(AiConfig.flashFuse * 20); }
    @Override protected Item getDefaultItem() { return AiRegistry.FLASH_ITEM; }

    /** вспышку видно, если от неё (с пола, с полблока или с блока над полом) до глаз не мешают блоки */
    private boolean visible(ServerLevel sl, Vec3 c, Vec3 eye) {
        for (double dy : new double[] { 0, 0.5, 1.0 }) {
            Vec3 a = c.add(0, dy, 0);
            if (sl.clip(new ClipContext(a, eye, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this)).getType() == HitResult.Type.MISS) return true;
        }
        return false;
    }

    private static boolean sameSquad(NpcEntity a, NpcEntity b) {
        return a.getSquad() != null && !a.getSquad().isEmpty() && a.getSquad().equals(b.getSquad());
    }

    @Override protected void detonate() {
        if (!(level() instanceof ServerLevel sl)) return;
        Vec3 c = position().add(0, 0.3, 0);
        sl.sendParticles(ParticleTypes.FLASH, c.x, c.y, c.z, 1, 0, 0, 0, 0);
        sl.sendParticles(ParticleTypes.EXPLOSION, c.x, c.y, c.z, 1, 0, 0, 0, 0);
        sl.sendParticles(ParticleTypes.CLOUD, c.x, c.y, c.z, 12, 0.4, 0.3, 0.4, 0.03);
        sl.playSound(null, c.x, c.y, c.z, SoundEvents.GENERIC_EXPLODE, SoundSource.NEUTRAL, 3.0f, 1.7f);
        sl.playSound(null, c.x, c.y, c.z, SoundEvents.FIREWORK_ROCKET_BLAST, SoundSource.NEUTRAL, 3.0f, 0.6f);
        double r = AiConfig.flashRadius;
        for (LivingEntity e : sl.getEntitiesOfClass(LivingEntity.class, new AABB(c, c).inflate(r))) {
            Vec3 eye = e.getEyePosition();
            double d = eye.distanceTo(c);
            if (d > r) continue;
            if (!visible(sl, c, eye)) continue;
            Vec3 look = e.getViewVector(1f);
            double facing = look.dot(c.subtract(eye).normalize());
            float k = (float) ((1 - d / r * 0.85) * (facing > 0.2 ? 1.0 : 0.6));
            if (e != getOwner() && e instanceof NpcEntity n && getOwner() instanceof NpcEntity o && (n.isFriend(o) || sameSquad(n, o)))
                k *= 0.25f;                                                // свои знали — отвернулись, закрыли глаза
            if (d < 2.5) k = Math.max(k, 0.8f);                       // вплотную — бьёт по ушам и глазам в любом случае
            if (k < 0.08f) continue;
            int ticks = (int) (30 + 90 * k);
            if (e instanceof ServerPlayer p) {
                if (p.isCreative() || p.isSpectator()) continue;
                ZoneNet.flash(p, k, ticks);
                p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, ticks, k > 0.6f ? 1 : 0, false, false));
                if (k > 0.7f) p.addEffect(new MobEffectInstance(MobEffects.CONFUSION, 60, 0, false, false));
            } else if (e instanceof NpcEntity n) {
                Brain b = Brain.of(n);
                if (b != null) b.stun(ticks);
                n.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, ticks, 1, false, false));
            } else {
                e.addEffect(new MobEffectInstance(MobEffects.BLINDNESS, ticks, 0, false, false));
                e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, ticks, 1, false, false));
            }
        }
    }
}
