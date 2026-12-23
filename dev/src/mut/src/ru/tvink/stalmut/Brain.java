package ru.tvink.stalmut;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.*;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.util.*;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.effect.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.goal.Goal;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.levelgen.Heightmap;
import net.minecraft.world.phys.*;
import ru.tvink.stalmut.anim.Pose;

/** Голова мутанта: чует, преследует и бьёт — каждый вид по-своему */
public class Brain extends Goal {
    static final int IDLE = 0, HUNT = 1, ATTACK = 2, CHARGE = 3, AIR = 4, FLEE = 5, HOLD = 6, STUNNED = 7;
    final Mutant m; final Kind k; int st, t, cd, cd2, combo, orbit, dir = 1, lost, walkCd, seenT, lowDmg; double od; boolean sees; LivingEntity tg; Vec3 last, charge, heard; int heardT; BlockPos home; Runnable hit; int hitAt; float taken; boolean struck; final List<Mutant> ghosts = new ArrayList<>(); final RandomSource r;
    static final Map<UUID, Map<Integer, Long>> TOKENS = new HashMap<>();
    /** выстрелы и взрывы рядом: мир, место, время */
    record Noise(net.minecraft.resources.ResourceKey<net.minecraft.world.level.Level> w, Vec3 p, long t, LivingEntity who) { } static final ArrayDeque<Noise> NOISE = new ArrayDeque<>();
    static void noise(LivingEntity e) { if (e.level().isClientSide) return; if (NOISE.size() > 24) NOISE.poll(); NOISE.add(new Noise(e.level().dimension(), e.position(), e.level().getGameTime(), e)); }

    Brain(Mutant m) { this.m = m; k = m.kind(); r = m.getRandom(); orbit = r.nextInt(628); dir = r.nextBoolean() ? 1 : -1; setFlags(EnumSet.of(Flag.MOVE, Flag.LOOK, Flag.JUMP)); }
    @Override public boolean canUse() { return m.isAlive(); } @Override public boolean requiresUpdateEveryTick() { return true; }

    // ------------------------------------------------------------------ мелочи
    void set(int s) { st = s; t = 0; } double R() { return m.getBbWidth() * .6 + 1.35; } double walk() { return k.walk / k.run; }
    double dist() { return tg == null ? 99 : Math.sqrt(m.distanceToSqr(tg)); } double flat() { double x = tg.getX() - m.getX(), z = tg.getZ() - m.getZ(); return Math.sqrt(x * x + z * z); }
    void go(Vec3 p, double v) { if (walkCd-- <= 0 || m.getNavigation().isDone()) { walkCd = 5 + r.nextInt(4); m.getNavigation().moveTo(p.x, p.y, p.z, v); } else m.getNavigation().setSpeedModifier(v); }
    void go(Entity e, double v) { if (walkCd-- <= 0 || m.getNavigation().isDone()) { walkCd = 5 + r.nextInt(4); m.getNavigation().moveTo(e, v); } else m.getNavigation().setSpeedModifier(v); }
    void halt() { m.getNavigation().stop(); }
    void look() { m.getLookControl().setLookAt(tg, 40, 30); }
    void face(double x, double z, float max) { float a = (float) (Mth.atan2(z, x) * Mth.RAD_TO_DEG) - 90; a = Mth.approachDegrees(m.getYRot(), a, max); m.setYRot(a); m.yBodyRot = a; m.yHeadRot = a; }
    void faceT(float max) { face(tg.getX() - m.getX(), tg.getZ() - m.getZ(), max); }
    void say(String s, float v, float p) { m.playSound(Sounds.get(k, s), v, p); }
    /** замах: на тике at — удар, до конца анимации стоим */
    void swing(int act, int at, Runnable h) { m.act(act); hit = h; hitAt = at; set(ATTACK); }
    boolean near(double add) { return tg != null && m.getBoundingBox().inflate(R() - m.getBbWidth() * .6 + add, .8, R() - m.getBbWidth() * .6 + add).intersects(tg.getBoundingBox()); }
    boolean inFront(double cos) { Vec3 f = Vec3.directionFromRotation(0, m.yBodyRot), d = tg.position().subtract(m.position()); d = new Vec3(d.x, 0, d.z).normalize(); return f.dot(d) > cos; }
    boolean token(int max) { Map<Integer, Long> q = TOKENS.computeIfAbsent(tg.getUUID(), u -> new HashMap<>()); long now = m.level().getGameTime(); q.values().removeIf(v -> v < now); if (q.containsKey(m.getId()) || q.size() < max) { q.put(m.getId(), now + 45); return true; } return false; }
    void release() { if (tg != null && TOKENS.containsKey(tg.getUUID())) TOKENS.get(tg.getUUID()).remove(m.getId()); }
    List<Mutant> pals(double d) { return m.level().getEntitiesOfClass(Mutant.class, m.getBoundingBox().inflate(d, 8, d), q -> q != m && q.isAlive() && q.kind() == k); }
    Vec3 ground(double x, double z) { ServerLevel w = (ServerLevel) m.level(); BlockPos p = BlockPos.containing(x, m.getY() + 3, z); for (int i = 0; i < 9; i++) { BlockPos q = p.below(i); if (!w.getBlockState(q.below()).getCollisionShape(w, q.below()).isEmpty() && w.getBlockState(q).getCollisionShape(w, q).isEmpty() && w.getBlockState(q.above()).getCollisionShape(w, q.above()).isEmpty()) return new Vec3(x, q.getY(), z); } return new Vec3(x, m.getY(), z); }
    Vec3 around(double rad) { double a = orbit / 100.0; return ground(tg.getX() + Math.cos(a) * rad, tg.getZ() + Math.sin(a) * rad); }
    void circle(double rad, double v) { orbit += dir * (int) (rad < 5 ? 7 : 4); if (r.nextInt(160) == 0) dir = -dir; go(around(rad), v); look(); }
    void flee(int ticks) { set(FLEE); od = ticks; }

    // ------------------------------------------------------------------ чутьё
    boolean prey(LivingEntity e) { if (e == null || !e.isAlive() || e == m || e instanceof Mutant || !m.canAttack(e)) return false; if (e instanceof Player p) return !p.isCreative() && !p.isSpectator(); return EntityType.getKey(e.getType()).getNamespace().equals("stalnpc"); }
    double sense(LivingEntity e) {
        double d = Math.sqrt(m.distanceToSqr(e)); boolean run = e.isSprinting(), sn = e.isCrouching(); double hear = run ? 22 : sn ? 4 : e.getDeltaMovement().horizontalDistanceSqr() > 1e-4 ? 12 : 5, see = sn ? 14 : 28; if (k == Kind.BLIND_DOG) { see = 0; hear *= 1.6; } if (k == Kind.RAT) see = 12; if (k == Kind.DEER) { see = 16; hear *= .7; } if (k == Kind.PSEUDOGIANT || k == Kind.CONTROLLER) see = 34; if (d < hear * .6) return d; boolean los = m.getSensing().hasLineOfSight(e); if (d < hear && los) return d;
        if (d < see && los) { Vec3 f = Vec3.directionFromRotation(0, m.getYHeadRot()), q = e.getEyePosition().subtract(m.getEyePosition()).normalize(); if (f.dot(q) > .15 || d < 5) return d; } return 1e9;
    }
    void find() {
        if (tg != null && (!prey(tg) || m.distanceToSqr(tg) > 70 * 70)) drop(); if (tg != null) { sees = m.getSensing().hasLineOfSight(tg); if (sees || sense(tg) < 1e8) { last = tg.position(); lost = 0; } else if ((lost += 10) > 260) drop(); return; }
        if (m.ghost()) { if (m.owner != null && m.owner.brain.tg != null) hunt(m.owner.brain.tg); return; } double best = 1e8; LivingEntity b = null; for (LivingEntity e : m.level().getEntitiesOfClass(LivingEntity.class, m.getBoundingBox().inflate(36, 14, 36), this::prey)) { double s = sense(e); if (s < best) { best = s; b = e; } }
        if (b != null) { if (k == Kind.DEER && best > 7.5 && lowDmg == 0) { m.getLookControl().setLookAt(b, 30, 30); if (st == IDLE) { halt(); if (m.act() == Pose.EAT) m.act(0); } if (++seenT > 14) { seenT = 0; last = b.position(); tgFrom(b); flee(90); } return; } hunt(b); alert(); return; }
        long now = m.level().getGameTime(); for (Noise n : NOISE) if (now - n.t < 30 && n.w == m.level().dimension() && n.p.distanceToSqr(m.position()) < 60 * 60 && heardT <= 0 && k != Kind.DEER) { heard = n.p.add(r.nextInt(9) - 4, 0, r.nextInt(9) - 4); heardT = 300; }
    }
    void tgFrom(LivingEntity e) { charge = new Vec3(m.getX() - e.getX(), 0, m.getZ() - e.getZ()).normalize(); }
    void hunt(LivingEntity e) { if (tg == e) return; tg = e; m.setTarget(e); last = e.position(); lost = 0; heardT = 0; if (st == IDLE) { set(HUNT); if (m.act() == Pose.EAT) m.act(0); } cd = Math.max(cd, 12 + r.nextInt(20)); if (!m.ghost()) say("special", k == Kind.PSEUDOGIANT ? 1.8f : 1.1f, 1); if (k == Kind.CHIMERA && cd2 <= 0) roar(); }
    void drop() { release(); tg = null; m.setTarget(null); m.hidden(false); if (st != AIR) { set(IDLE); m.act(0); } }
    void alert() { if (tg != null && !m.ghost()) for (Mutant q : pals(k == Kind.RAT || k == Kind.BLIND_DOG ? 26 : 16)) if (q.brain.tg == null) q.brain.hunt(tg); }
    void onHurt(DamageSource s, float a) {
        taken += a; lowDmg = 400; if (s.getEntity() instanceof LivingEntity e && prey(e)) { if (tg == null) hunt(e); else if (r.nextInt(3) == 0 && m.distanceToSqr(e) < m.distanceToSqr(tg)) { tg = null; hunt(e); } last = e.position(); lost = 0; alert(); }
        switch (k) { case WOLF -> { if (!m.ghost() && !ghosts.isEmpty() && cd2 <= 0) { cd2 = 70; swap(); } } case BLOODSUCKER -> { if (st == HOLD && taken > 14) { free(); flee(60); } } case CONTROLLER -> { if (st == HOLD && a > 9) { m.act(0); set(HUNT); cd = 45; } } default -> { } }
    }
    void onDeath() { release(); free(); for (Mutant g : new ArrayList<>(ghosts)) g.vanish(); if (m.owner != null) m.owner.brain.ghosts.remove(m); }

    // ------------------------------------------------------------------ каждый тик
    @Override public void tick() {
        t++; if (cd > 0) cd--; if (cd2 > 0) cd2--; if (heardT > 0) heardT--; if (lowDmg > 0) lowDmg--; if (home == null) home = m.blockPosition(); if ((m.tickCount + m.getId()) % 10 == 0) find(); if (hit != null && t >= hitAt && st == ATTACK) { Runnable h = hit; hit = null; if (tg != null) h.run(); if (st != ATTACK) return; }
        switch (st) {
            case IDLE -> idle(); case AIR -> air(); case CHARGE -> charge(); case STUNNED -> { halt(); if (t > 46) { m.act(0); set(tg == null ? IDLE : HUNT); cd = 30; } }
            case FLEE -> { if (t > od) { set(tg == null ? IDLE : HUNT); break; } Vec3 a = tg != null ? new Vec3(m.getX() - tg.getX(), 0, m.getZ() - tg.getZ()).normalize() : charge == null ? Vec3.ZERO : charge; if (t % 12 == 1 || m.getNavigation().isDone()) { double w = (r.nextDouble() - .5) * 1.4, c = Math.cos(w), s = Math.sin(w); a = new Vec3(a.x * c - a.z * s, 0, a.x * s + a.z * c); Vec3 q = ground(m.getX() + a.x * 13, m.getZ() + a.z * 13); m.getNavigation().moveTo(q.x, q.y, q.z, 1); } }
            case ATTACK -> { halt(); if (tg != null && hit != null) faceT(k == Kind.PSEUDOGIANT ? 6 : 14); if (m.act() == 0 && hit == null) { set(tg == null ? IDLE : HUNT); after(); } }
            default -> { if (tg == null) { set(IDLE); break; } if (st == HOLD) { if (k == Kind.CONTROLLER) psi(); else hold(); break; } switch (k) { case RAT -> rat(); case BLIND_DOG -> dog(); case FLESH -> flesh(); case BOAR, DEER -> ram(); case WOLF -> wolf(); case SNORK -> snork(); case BLOODSUCKER -> sucker(); case CONTROLLER -> controller(); case CHIMERA -> chimera(); case PSEUDOGIANT -> giant(); } }
        }
    }
    void after() { switch (k) { case BLOODSUCKER -> { m.hidden(true); flee(45 + r.nextInt(40)); } case SNORK -> { if (r.nextInt(2) == 0) hopAway(.55); } case CHIMERA -> { if (combo >= 3) { combo = 0; cd = 50; hopAway(.75); } } case FLESH -> cd = Math.max(cd, 20); default -> { } } }
    void idle() {
        if (m.ghost()) { if (m.owner != null) go(m.owner, 1); return; } if (heardT > 0 && heard != null) { if (m.act() == Pose.EAT) m.act(0); go(heard, k == Kind.PSEUDOGIANT || k == Kind.CONTROLLER ? walk() : .8); if (m.distanceToSqr(heard) < 9) heardT = 0; return; }
        if (m.act() == Pose.EAT) { if (t > 120 + r.nextInt(100)) { m.act(0); t = 0; } return; } if (t > 70 && r.nextInt(60) == 0) { t = 0; if (r.nextInt(3) == 0 && (k == Kind.DEER || k == Kind.FLESH || k == Kind.BOAR || k == Kind.RAT || k == Kind.BLIND_DOG || k == Kind.CHIMERA)) { halt(); m.act(Pose.EAT); return; } if (k == Kind.BLIND_DOG && r.nextInt(9) == 0) { halt(); m.act(Pose.HOWL); m.playSound(SoundEvents.WOLF_HOWL, 2, .75f); return; } double a = r.nextDouble() * 6.28, d = 5 + r.nextInt(k == Kind.RAT ? 5 : 10); Vec3 c = m.blockPosition().distSqr(home) > 26 * 26 ? Vec3.atBottomCenterOf(home) : m.position(); List<Mutant> p = pals(20); if (!p.isEmpty() && r.nextInt(3) == 0) c = p.get(0).position(); Vec3 q = ground(c.x + Math.cos(a) * d, c.z + Math.sin(a) * d); m.getNavigation().moveTo(q.x, q.y, q.z, walk()); }
    }

    // ------------------------------------------------------------------ прыжок и таран
    /** прыгнуть в точку: время полёта — по дальности */
    void leap(Vec3 to, double fast, double extraUp) { Vec3 d = to.subtract(m.position()); double h = Math.sqrt(d.x * d.x + d.z * d.z), tt = Mth.clamp(h / fast, 6, 26); m.setDeltaMovement(d.x / tt * 1.06, Math.min(1.15, d.y / tt + .04 * tt + extraUp), d.z / tt * 1.06); m.hasImpulse = true; m.setOnGround(false); m.act(Pose.LEAP); struck = false; halt(); set(AIR); say("attack", 1, 1); face(d.x, d.z, 180); }
    void jumpAt(double fast) { double tt = flat() / fast; leap(tg.position().add(tg.getDeltaMovement().multiply(tt * .7, 0, tt * .7)), fast, 0); }
    void hopAway(double v) { Vec3 d = m.position().subtract(tg == null ? last == null ? m.position().add(1, 0, 0) : last : tg.position()); d = new Vec3(d.x, 0, d.z).normalize(); double a = (r.nextBoolean() ? 1 : -1) * .7; d = new Vec3(d.x * Math.cos(a) - d.z * Math.sin(a), 0, d.x * Math.sin(a) + d.z * Math.cos(a)); m.setDeltaMovement(d.x * v, .42, d.z * v); m.hasImpulse = true; m.setOnGround(false); struck = true; halt(); set(AIR); }
    void air() {
        Vec3 v = m.getDeltaMovement(); if (!struck) m.setDeltaMovement(v.x * 1.09, v.y, v.z * 1.09);                  // воздух не должен тормозить бросок
        if (!struck && tg != null && m.getBoundingBox().inflate(.45, .25, .45).intersects(tg.getBoundingBox())) { struck = true; m.strike(tg, k == Kind.CHIMERA ? 1.1 : k == Kind.SNORK ? 1.15 : 1, k == Kind.CHIMERA ? .9 : .5, .28); if (k == Kind.SNORK || k == Kind.CHIMERA) tg.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 30, 2, false, false)); m.setDeltaMovement(m.getDeltaMovement().multiply(.25, 1, .25)); }
        if (t > 3 && (m.onGround() || m.isInWater()) || t > 60) { if (m.act() == Pose.LEAP) m.act(0); set(tg == null ? IDLE : HUNT); if (k == Kind.CHIMERA && tg != null && near(.5)) { combo = 1; claw(); } }
    }
    void startCharge() { halt(); m.act(Pose.RAM); say("special", 1.3f, .9f); set(CHARGE); charge = null; struck = false; }
    void charge() {
        int pre = k == Kind.DEER ? 16 : 18; if (tg == null && charge == null) { m.act(0); set(IDLE); return; } if (t < pre) { faceT(12); if (t % 7 == 2) { m.playSound(SoundEvents.GRAVEL_STEP, 1, .6f); ((ServerLevel) m.level()).sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, m.level().getBlockState(m.blockPosition().below())), m.getX(), m.getY() + .1, m.getZ(), 6, .4, .05, .4, .1); } return; }
        if (t == pre) charge = new Vec3(tg.getX() + tg.getDeltaMovement().x * 6 - m.getX(), 0, tg.getZ() + tg.getDeltaMovement().z * 6 - m.getZ()).normalize(); if (tg != null && t < pre + 26 && !struck) { Vec3 w = new Vec3(tg.getX() - m.getX(), 0, tg.getZ() - m.getZ()).normalize(); if (w.dot(charge) > .2) charge = charge.scale(1).add(w.scale(.07)).normalize(); }
        double v = 2.16 * k.run * k.run * Math.min(1.35, .5 + (t - pre) * .09); Vec3 q = m.getDeltaMovement(); m.setDeltaMovement(charge.x * v, m.onGround() ? -.08 : q.y, charge.z * v); face(charge.x, charge.z, 30); if (t % 4 == 0) m.playSound(SoundEvents.RAVAGER_STEP, .5f, 1.3f);
        for (LivingEntity e : m.level().getEntitiesOfClass(LivingEntity.class, m.getBoundingBox().inflate(.35).expandTowards(charge.scale(.7)), this::prey)) if (!struck) { struck = true; m.strike(e, 1.15, 1.35, .48); e.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 25, 1, false, false)); t = Math.max(t, pre + 38); }
        boolean wall = m.horizontalCollision && t > pre + 3 && m.getDeltaMovement().horizontalDistanceSqr() < v * v * .25; if (wall) { m.playSound(SoundEvents.ZOMBIE_ATTACK_WOODEN_DOOR, 1, .6f); m.act(Pose.STUN); m.setDeltaMovement(charge.scale(-.35).add(0, .2, 0)); combo++; set(STUNNED); return; }
        if (t > pre + 48) { m.act(0); combo++; cd = 45 + r.nextInt(30); set(tg == null ? IDLE : HUNT); }
    }

    // ------------------------------------------------------------------ виды
    void bite(int reachAct) { swing(Pose.BITE, 6, () -> { if (near(.35) && inFront(.2)) m.strike(tg, 1, .15, .06); }); cd = reachAct; }
    void rat() { double d = dist(); look(); if (m.getHealth() < 2 && pals(14).size() < 2) { flee(80); return; } if (cd <= 0 && near(.1)) { bite(14 + r.nextInt(12)); return; } if (cd <= 0 && d > 1.8 && d < 4 && sees && r.nextInt(12) == 0 && m.onGround()) { jumpAt(.42); cd = 40; return; } if (token(6)) go(tg, 1 + .1 * Math.sin(m.tickCount * .2 + m.getId())); else circle(3.2, .9); }
    void dog() {
        double d = dist(); int p = m.ghost() || k == Kind.WOLF ? 9 : pals(24).size(); if (p == 0 && m.getHealth() < m.getMaxHealth() * .45) { flee(140); say("hurt", 1, 1.2f); return; }
        if (cd <= 0 && token(k == Kind.WOLF ? 3 : 2)) { if (near(.15)) { bite(38 + r.nextInt(30)); release(); if (r.nextInt(2) == 0) od = 1; return; } if (d > 2.4 && d < 5 && sees && m.onGround() && r.nextInt(8) == 0) { m.act(Pose.CROUCH); jumpAt(.55); cd = 46; release(); return; } go(tg, 1); look(); } else circle(cd > 25 ? 7.5 : 6, k == Kind.WOLF ? .8 : .85); if (r.nextInt(70) == 0 && !m.ghost()) say("attack", .9f, 1.05f);
    }
    void wolf() {
        if (m.ghost()) { dog(); return; } ghosts.removeIf(g -> !g.isAlive()); if (ghosts.isEmpty() && cd2 <= 0 && dist() < 26) { halt(); cd2 = 380; swing(Pose.HOWL, 26, this::split); m.playSound(SoundEvents.WOLF_HOWL, 3, .7f); return; } if (!ghosts.isEmpty() && dist() < 4 && cd > 0) { circle(9, 1); return; } dog();
    }
    /** пси-волк: три-четыре морока, живут 25 с, гибнут от пары пуль; сам встаёт на случайное место среди них */
    void split() {
        ServerLevel w = (ServerLevel) m.level(); int n = 3 + r.nextInt(2), self = r.nextInt(n + 1); Vec3 c = m.position(); double a0 = r.nextDouble() * 6.28; w.sendParticles(ParticleTypes.LARGE_SMOKE, c.x, c.y + .6, c.z, 50, 1, .5, 1, .03); m.playSound(SoundEvents.ILLUSIONER_MIRROR_MOVE, 1.6f, .7f);
        for (int i = 0; i <= n; i++) { double a = a0 + i * 6.283 / (n + 1); Vec3 p = ground(c.x + Math.cos(a) * 3.4, c.z + Math.sin(a) * 3.4); if (i == self) { m.teleportTo(p.x, p.y, p.z); continue; } Mutant g = StalMut.TYPES.get(k).get().create(w); g.moveTo(p.x, p.y, p.z, m.getYRot(), 0); g.yBodyRot = g.yHeadRot = m.getYRot(); g.ghost(true); g.owner = m; g.life = 500; g.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.MAX_HEALTH).setBaseValue(6); g.getAttribute(net.minecraft.world.entity.ai.attributes.Attributes.ARMOR).setBaseValue(0); g.setHealth(6); g.brain.home = home; w.addFreshEntity(g); g.brain.hunt(tg); g.brain.cd = 20 + r.nextInt(50); ghosts.add(g); w.sendParticles(ParticleTypes.LARGE_SMOKE, p.x, p.y + .5, p.z, 14, .3, .3, .3, .02); }
        for (Entity e : List.of(tg)) if (e instanceof ServerPlayer p) StalMut.fx(p, "psi", .45f, 26, m);
    }
    void swap() { Mutant g = ghosts.get(r.nextInt(ghosts.size())); if (!g.isAlive()) return; Vec3 a = m.position(), b = g.position(); ServerLevel w = (ServerLevel) m.level(); for (Vec3 p : new Vec3[]{a, b}) w.sendParticles(ParticleTypes.LARGE_SMOKE, p.x, p.y + .5, p.z, 16, .35, .35, .35, .02); m.teleportTo(b.x, b.y, b.z); g.teleportTo(a.x, a.y, a.z); w.playSound(null, m.blockPosition(), SoundEvents.ILLUSIONER_MIRROR_MOVE, SoundSource.HOSTILE, 1, 1.2f); }
    void ram() { double d = dist(); look(); if (combo >= (k == Kind.DEER ? 2 : 4)) { combo = 0; flee(k == Kind.DEER ? 160 : 40); return; } if (cd <= 0 && near(.1)) { swing(Pose.BITE, 6, () -> { if (near(.4) && inFront(.1)) m.strike(tg, .7, .7, .3); }); cd = 40; return; } if (cd <= 0 && d > 4.5 && d < 20 && sees && Math.abs(tg.getY() - m.getY()) < 2.2 && m.onGround()) { startCharge(); return; } if (d > 12) go(tg, .8); else if (cd > 0) circle(9, .55); else go(tg, .75); }
    void flesh() {
        double d = dist(); look(); if (cd <= 0 && near(.1)) { bite(36); return; } if (cd2 <= 0 && sees && d > 4 && d < 19) { halt(); say("special", 1, .8f); swing(Pose.SPIT, 14, () -> { Shot.fire(m, tg, false, .85); m.playSound(SoundEvents.LLAMA_SPIT, 1.4f, .6f); }); cd2 = 75 + r.nextInt(50); return; } if (d < 5 && m.getHealth() < m.getMaxHealth() * .6) { flee(45); return; } if (d < 6 && cd2 > 0) go(tg, .9); else if (d > 13 || !sees) go(tg, .75); else circle(10, .55);
    }
    void snork() {
        double d = dist(); look(); if (m.act() == Pose.CROUCH) { halt(); faceT(20); if (t > 13) { jumpAt(.78); cd = 34 + r.nextInt(24); } return; } if (cd <= 0 && near(.15)) { boolean l = r.nextBoolean(); swing(l ? Pose.CLAW_L : Pose.CLAW_R, 8, () -> { if (near(.45)) m.strike(tg, 1, .35, .12); }); cd = 24 + r.nextInt(20); return; }
        if (cd <= 0 && d > 3.6 && d < 13 && sees && m.onGround()) { m.act(Pose.CROUCH); t = 0; say("special", 1, 1.1f); return; } if (d > 13 || !sees) go(tg, 1); else if (cd > 0) { if (r.nextInt(26) == 0 && m.onGround()) hopAway(.5); else circle(7, .95); } else go(tg, 1);
    }
    void sucker() {
        double d = dist(); if (!m.hidden() && d > 3.6 && cd2 <= 0) { m.hidden(true); cd2 = 20; say("special", .9f, 1); } if (m.hurtTime > 0 && m.hidden() && r.nextInt(3) == 0) { m.hidden(false); cd2 = 50; } Vec3 lookT = Vec3.directionFromRotation(0, tg.getYHeadRot()), to = m.position().subtract(tg.position()).normalize(); boolean seen = lookT.dot(to) > .35;
        if (near(.3) && cd <= 0) { m.hidden(false); boolean back = !seen; swing(Pose.BOTH, 9, () -> { if (!near(.6)) return; m.strike(tg, back ? 1.2 : 1, .1, 0); if (tg instanceof LivingEntity && tg.isAlive() && (back || tg.getHealth() < tg.getMaxHealth() * .5) && r.nextInt(5) > 0) { m.act(Pose.DRINK); taken = 0; set(HOLD); } }); cd = 30; return; }
        if (st == HOLD) { hold(); return; } if (seen && d < 14 && d > 4 && t < 170) { od = 5.5; circle(8, .9); return; } if (d > 5 && t < 170) { Vec3 b = tg.position().subtract(lookT.scale(3)); go(b, 1); } else go(tg, 1); look();
    }
    /** присосался: держит жертву, пьёт и лечится; вырваться — нанести 15 урона */
    void hold() {
        halt(); if (tg == null || !tg.isAlive() || t > 52 || dist() > 4) { free(); m.act(0); m.hidden(true); flee(80); return; } if (k == Kind.BLOODSUCKER) { faceT(40); Vec3 f = Vec3.directionFromRotation(0, m.yBodyRot).scale(1.15), p = m.position().add(f); Vec3 d = p.subtract(tg.position()); tg.setDeltaMovement(d.x * .35, tg.getDeltaMovement().y, d.z * .35); tg.hurtMarked = true; tg.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 8, 6, false, false)); if (t % 9 == 5) { tg.invulnerableTime = 0; m.strike(tg, .22, 0, 0); m.heal(5); m.playSound(SoundEvents.HONEY_DRINK, 1.2f, .6f); ((ServerLevel) m.level()).sendParticles(new DustParticleOptions(new org.joml.Vector3f(.45f, .02f, .02f), 1.3f), tg.getX(), tg.getEyeY() - .2, tg.getZ(), 8, .2, .2, .2, 0); if (tg instanceof ServerPlayer q) StalMut.fx(q, "fear", .5f, 14, m); } }
    }
    void free() { if (st == HOLD && tg != null && k == Kind.BLOODSUCKER) tg.removeEffect(MobEffects.MOVEMENT_SLOWDOWN); }
    void controller() {
        double d = dist(); look(); if (st == HOLD) { psi(); return; } if (near(.3) && cd2 <= 0) { swing(Pose.BOTH, 9, () -> { if (near(.8)) m.strike(tg, .8, 1.3, .35); }); cd2 = 50; return; }
        if ((m.tickCount + m.getId()) % 60 == 0) for (Mutant q : m.level().getEntitiesOfClass(Mutant.class, m.getBoundingBox().inflate(26, 10, 26), q -> q != m && q.brain.tg == null && q.kind() != Kind.CONTROLLER)) q.brain.hunt(tg); if (tg instanceof ServerPlayer p && m.tickCount % 50 == 0 && d < 34) StalMut.fx(p, "psi", (float) Math.max(.08, .3 - d * .008), 56, m);
        if (cd <= 0 && sees && d < 28) { halt(); m.act(Pose.PSI); m.playSound(Sounds.get("psi"), 2, 1); set(HOLD); struck = false; return; } if (d > 22 || !sees) go(tg, 1); else if (d < 8) { if (m.getNavigation().isDone()) { Vec3 a = m.position().subtract(tg.position()); a = new Vec3(a.x, 0, a.z).normalize().scale(9); Vec3 q = ground(m.getX() + a.x, m.getZ() + a.z); m.getNavigation().moveTo(q.x, q.y, q.z, 1); } } else circle(15, .6);
    }
    /** пси-удар: держит взглядом; спрятался за стену — не достал */
    void psi() {
        halt(); if (tg == null) { m.act(0); set(IDLE); return; } faceT(12); look(); boolean los = m.getSensing().hasLineOfSight(tg); od = los ? 0 : od + 1; if (od > 9 || !tg.isAlive()) { m.act(0); set(HUNT); cd = 60; return; } if (los && t % 5 == 0 && tg instanceof ServerPlayer p) StalMut.fx(p, "psi", Math.min(1, .35f + t / 45f), 14, m); if (los && t % 10 == 0) tg.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 14, 1, false, false));
        if (t == 34 || t == 58) { if (los) { tg.invulnerableTime = 0; tg.hurt(m.damageSources().magic(), (float) k.dmg * (t == 34 ? 1 : 1.3f)); Vec3 v = m.position().subtract(tg.position()).normalize(); tg.setDeltaMovement(v.x * .55, .2, v.z * .55); tg.hurtMarked = true; m.playSound(Sounds.get(k, "attack"), 2, 1); if (tg instanceof ServerPlayer p) { StalMut.fx(p, "psi", 1, 24, m); StalMut.fx(p, "shake", .9f, 14, m); Compat.psy(p, 14); } } } if (t > 66) { m.act(0); set(HUNT); cd = 90 + r.nextInt(50); }
    }
    void roar() { cd2 = 700; halt(); if (tg == null) return; m.playSound(Sounds.get(k, "special"), 3, .8f); swing(Pose.ROAR, 9, () -> { for (ServerPlayer p : m.level().getEntitiesOfClass(ServerPlayer.class, m.getBoundingBox().inflate(16), this::prey)) { StalMut.fx(p, "fear", 1, 40, m); p.addEffect(new MobEffectInstance(MobEffects.MOVEMENT_SLOWDOWN, 40, 1, false, false)); } }); }
    void claw() { boolean l = combo % 2 == 0; if (combo == 2) swing(Pose.BITE, 6, () -> { if (near(.6)) m.strike(tg, 1.1, .7, .25); }); else swing(l ? Pose.CLAW_L : Pose.CLAW_R, 8, () -> { if (near(.6)) m.strike(tg, .8, .25, .05); }); combo++; }
    void chimera() {
        double d = dist(); look(); if (m.act() == Pose.CROUCH) { halt(); faceT(25); if (t > 11) { jumpAt(1.05); cd = 46; } return; } if (near(.35) && (cd <= 0 || combo > 0)) { claw(); return; } if (combo > 0 && d > 5) combo = 0;
        if (cd <= 0 && sees && d > 5 && d < 19 && m.onGround()) { m.act(Pose.CROUCH); t = 0; say("special", 1.2f, 1); return; } if (m.getHealth() < m.getMaxHealth() * .35 && lowDmg > 200 && cd2 < 500 && r.nextInt(80) == 0) { flee(130); return; } if (cd > 0 && d < 16) circle(9, .8); else go(tg, sees && d < 14 ? .7 : 1);
    }
    void giant() {
        double d = dist(); look(); if (cd <= 0 && near(.6)) { if (r.nextInt(3) == 0 || combo >= 2) { stomp(); return; } boolean l = r.nextBoolean(); swing(l ? Pose.CLAW_L : Pose.CLAW_R, 9, () -> { if (near(1.2) && inFront(-.1)) m.strike(tg, 1, 1.5, .5); }); combo++; cd = 26; return; }
        if (cd <= 0 && d < 7.5 && r.nextInt(30) == 0) { stomp(); return; } if (cd2 <= 0 && d > 9 && d < 30 && sees) { cd2 = 110 + r.nextInt(60); swing(Pose.BOTH, 10, () -> { Shot.fire(m, tg, true, 1.05); say("attack", 1.6f, .8f); }); return; } go(tg, d > 14 ? 1 : .75);
    }
    /** удар кулаками по земле: волна 7 блоков, прыгнул вовремя — не задело */
    void stomp() { combo = 0; cd = 62; say("special", 1.8f, .9f); swing(Pose.STOMP, 15, () -> { ServerLevel w = (ServerLevel) m.level(); m.playSound(Sounds.get("slam"), 2.4f, .8f); var b = new BlockParticleOption(ParticleTypes.BLOCK, w.getBlockState(m.blockPosition().below())); for (int i = 0; i < 40; i++) { double a = i * .157, q = 1.5 + i % 4 * 1.6; w.sendParticles(b, m.getX() + Math.cos(a) * q, m.getY() + .15, m.getZ() + Math.sin(a) * q, 5, .25, .1, .25, .15); } for (LivingEntity e : w.getEntitiesOfClass(LivingEntity.class, m.getBoundingBox().inflate(7, 2, 7), this::prey)) { double d = Math.sqrt(e.distanceToSqr(m)); if (e instanceof ServerPlayer p) StalMut.fx(p, "shake", (float) Math.max(.3, 1.1 - d * .1), 18, m); if (!e.onGround()) continue; e.hurt(m.source(), (float) (k.dmg * Math.max(.25, 1 - d / 9))); Vec3 v = e.position().subtract(m.position()).normalize(); e.setDeltaMovement(v.x * .8, .62, v.z * .8); e.hurtMarked = true; } }); }
}
