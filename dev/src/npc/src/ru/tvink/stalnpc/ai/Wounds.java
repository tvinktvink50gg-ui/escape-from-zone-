package ru.tvink.stalnpc.ai;

import net.minecraft.core.particles.DustParticleOptions;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.ai.attributes.AttributeModifier;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.projectile.Projectile;
import net.minecraft.world.phys.AABB;
import net.minecraft.world.phys.Vec3;
import net.minecraftforge.event.entity.living.LivingEvent;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import org.joml.Vector3f;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

import java.util.Map;
import java.util.UUID;
import java.util.WeakHashMap;

/**
 * Ранения НПС по частям тела (настройка wounds):
 *  • нога — хромает (−35% скорости), не убежит и не обойдёт;
 *  • рука — прицел хуже в 1,6 раза;
 *  • кровотечение — теряет здоровье, пока не перевяжется, и оставляет кровавый след: по нему раненого можно найти.
 * Лечится действием Actions.Heal по порядку: бинт → аптечка → шина; вне боя — сам, через несколько секунд.
 */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class Wounds {
    private Wounds() {}
    public enum Part { HEAD, TORSO, ARM, LEG }

    static final class W { boolean leg, arm; int bleed; long hurtAt, bleedAt; int calm; UUID by; }
    private static final Map<NpcEntity, W> MAP = new WeakHashMap<>();
    private static final UUID LIMP = UUID.fromString("6f0f6e1c-54a4-4b2f-9a1e-57a1c0de0001");
    private static final DustParticleOptions BLOOD = new DustParticleOptions(new Vector3f(0.45f, 0.02f, 0.02f), 0.9f);

    public static boolean leg(NpcEntity n) { W w = MAP.get(n); return w != null && w.leg; }
    public static boolean arm(NpcEntity n) { W w = MAP.get(n); return w != null && w.arm; }
    public static boolean bleeding(NpcEntity n) { W w = MAP.get(n); return w != null && w.bleed > 0; }

    static void bandage(NpcEntity n) { W w = MAP.get(n); if (w != null) w.bleed = 0; }
    static void splint(NpcEntity n) { W w = MAP.get(n); if (w != null) { w.leg = false; w.arm = false; limp(n, false); } }

    /** куда попало: луч пули (или взгляда стрелка) сквозь хитбокс */
    static Part part(NpcEntity v, LivingHurtEvent e) {
        Entity d = e.getSource().getDirectEntity(), a = e.getSource().getEntity();
        Vec3 from, dir;
        if (d instanceof Projectile p && p.getDeltaMovement().lengthSqr() > 1e-4) { dir = p.getDeltaMovement(); from = p.position().subtract(dir); dir = dir.scale(3); }
        else if (a instanceof LivingEntity l) { from = l.getEyePosition(); dir = Vec3.directionFromRotation(l.getXRot(), l.getYRot()).scale(l.distanceTo(v) + 3); }
        else return Part.TORSO;
        AABB box = v.getBoundingBox();
        Vec3 h = box.inflate(0.15).clip(from, from.add(dir)).orElse(null);
        if (h == null) return Part.TORSO;
        double rel = (h.y - box.minY) / Math.max(0.1, box.getYsize());
        if (rel > 0.8) return Part.HEAD;
        if (rel < 0.42) return Part.LEG;
        // вбок от оси тела дальше 0,2 блока — рука
        Vec3 u = dir.multiply(1, 0, 1).normalize(), c = v.position().subtract(h).multiply(1, 0, 1);
        return Math.abs(c.x * -u.z + c.z * u.x) > 0.2 ? Part.ARM : Part.TORSO;
    }

    @SubscribeEvent
    public static void hurt(LivingHurtEvent e) {
        if (!(e.getEntity() instanceof NpcEntity n) || n.level().isClientSide || e.getAmount() < 1) return;
        AiConfig.ensure();
        if (!AiConfig.wounds) return;
        Entity a = e.getSource().getEntity();
        if (a == null && e.getSource().getDirectEntity() == null) return;                 // кровь, падение, огонь — не ранят
        W w = MAP.computeIfAbsent(n, k -> new W());
        long now = n.level().getGameTime();
        w.hurtAt = now; w.calm = 0;
        if (a != null) w.by = a.getUUID();
        float dmg = e.getAmount();
        Part p = part(n, e);
        var r = n.getRandom();
        if (p == Part.LEG && !w.leg && r.nextFloat() < 0.25f + dmg * 0.06f) { w.leg = true; limp(n, true); TestBench.wound(n, "нога"); }
        if (p == Part.ARM && !w.arm && r.nextFloat() < 0.25f + dmg * 0.06f) { w.arm = true; TestBench.wound(n, "рука"); }
        if (w.bleed < 2 && r.nextFloat() < Math.min(0.6f, 0.08f + dmg * 0.04f)) { if (w.bleed++ == 0) w.bleedAt = now; TestBench.wound(n, "кровь"); }
        if (n.level() instanceof ServerLevel sl) sl.sendParticles(BLOOD, n.getX(), n.getY(0.6), n.getZ(), 5, 0.15, 0.2, 0.15, 0);
    }

    private static void limp(NpcEntity n, boolean on) {
        var at = n.getAttribute(Attributes.MOVEMENT_SPEED);
        if (at == null) return;
        at.removeModifier(LIMP);
        if (on) at.addTransientModifier(new AttributeModifier(LIMP, "stalnpc limp", -0.35, AttributeModifier.Operation.MULTIPLY_TOTAL));
    }

    @SubscribeEvent
    public static void tick(LivingEvent.LivingTickEvent e) {
        if (!(e.getEntity() instanceof NpcEntity n) || n.level().isClientSide) return;
        W w = MAP.get(n);
        if (w == null || (!w.leg && !w.arm && w.bleed == 0) || !n.isAlive()) return;
        long now = n.level().getGameTime();
        if (w.bleed > 0) {
            if ((now + n.getId()) % 8 == 0 && n.level() instanceof ServerLevel sl)         // след на земле
                sl.sendParticles(BLOOD, n.getX(), n.getY() + 0.05, n.getZ(), 2, 0.12, 0.02, 0.12, 0);
            if ((now - w.bleedAt) % (w.bleed == 1 ? 50 : 30) == 49 % (w.bleed == 1 ? 50 : 30)) {
                float hp = n.getHealth() - 1f;
                Brain b = Brain.of(n);
                if (hp <= 0) {                                                              // истёк кровью — на счёт того, кто ранил
                    Entity by = w.by != null && n.level() instanceof ServerLevel sl ? sl.getEntity(w.by) : null;
                    w.bleed = 0;
                    n.hurt(by instanceof net.minecraft.world.entity.player.Player pl ? n.damageSources().playerAttack(pl) : by instanceof LivingEntity l ? n.damageSources().mobAttack(l) : n.damageSources().generic(), 1000f);
                    return;
                }
                n.setHealth(hp);
                if (b != null) b.bb.lastHp = Math.min(b.bb.lastHp, hp);                     // это не новое попадание
            }
        }
        // вне боя — перевязывается сам
        if (n.getTarget() != null || now - w.hurtAt < 60) { w.calm = 0; return; }
        if (++w.calm == 40 && w.bleed > 0) { w.bleed = 0; w.calm = 0; sound(n); }
        else if (w.calm >= 100) { splint(n); sound(n); }
    }

    static void sound(NpcEntity n) { n.level().playSound(null, n.blockPosition(), SoundEvents.WOOL_BREAK, SoundSource.HOSTILE, 0.9f, 0.8f); }
}
