package ru.tvink.stalmut;

import java.util.*;
import net.minecraft.core.BlockPos;
import net.minecraft.core.particles.*;
import net.minecraft.core.registries.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.syncher.*;
import net.minecraft.resources.*;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.util.Mth;
import net.minecraft.world.*;
import net.minecraft.world.damagesource.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.entity.ai.attributes.Attributes;
import net.minecraft.world.entity.ai.goal.*;
import net.minecraft.world.entity.ai.goal.target.*;
import net.minecraft.world.entity.monster.Monster;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalmut.anim.Pose;

public class Mutant extends Monster {
    static final EntityDataAccessor<Integer> ACT = SynchedEntityData.defineId(Mutant.class, EntityDataSerializers.INT); static final EntityDataAccessor<Byte> FLAGS = SynchedEntityData.defineId(Mutant.class, EntityDataSerializers.BYTE);
    static final ResourceKey<DamageType> DMG = ResourceKey.create(Registries.DAMAGE_TYPE, new ResourceLocation(StalMut.MODID, "mutant"));
    private Kind kind; public Brain brain; public Mutant owner; public int life = -1, actEnd; int actN; public static final int CORPSE = 1200;
    // только у игрока: плавность движений
    public float phase, phase0, spd, spd0, turn, turn0, hurtA, hurtA0, dead, dead0, air, air0, vis = 1, vis0 = 1, mix, mix0; public int act, actT; public final float seed = random.nextFloat() * 10;

    public Mutant(EntityType<? extends Mutant> t, Level l) { super(t, l); xpReward = 0; setMaxUpStep(kind().h > 1.4 || kind() == Kind.CHIMERA ? 1.25f : 1.05f); }
    public Kind kind() { if (kind == null) kind = Kind.of(EntityType.getKey(getType()).getPath()); return kind; }
    @Override protected void defineSynchedData() { super.defineSynchedData(); entityData.define(ACT, 0); entityData.define(FLAGS, (byte) 0); }
    @Override protected void registerGoals() { goalSelector.addGoal(0, new FloatGoal(this)); brain = new Brain(this); goalSelector.addGoal(1, brain); }

    /** начать действие (Pose.*); повтор того же — тоже видно */
    static final boolean DEBUG = Boolean.getBoolean("stalmut.debug"); static final String[] AN = {"-", "укус", "лапа Л", "лапа П", "таран", "волна", "плевок", "пси", "вой", "прыжок", "присел", "рёв", "оглушён", "ест", "пьёт", "обе лапы"};
    public void act(int a) { if (DEBUG && a != 0) StalMut.LOG.info("[мутанты] {}#{}{} {} цель {}", kind().title, getId(), ghost() ? " морок" : "", AN[a], brain == null || brain.tg == null ? "-" : String.format("%.1f", brain.dist())); actN = actN + 1 & 0xffff; entityData.set(ACT, a | actN << 8); int d = Pose.DUR[a]; actEnd = tickCount + (d < 0 ? 100000 : d); }
    public int act() { return entityData.get(ACT) & 255; }
    public boolean ghost() { return (entityData.get(FLAGS) & 1) != 0; } public void ghost(boolean v) { flag(1, v); } public boolean hidden() { return (entityData.get(FLAGS) & 2) != 0; } public void hidden(boolean v) { if (hidden() != v) { flag(2, v); playSound(Sounds.get(kind(), "special"), .8f, 1.1f); } }
    void flag(int b, boolean v) { byte f = entityData.get(FLAGS); entityData.set(FLAGS, (byte) (v ? f | b : f & ~b)); }

    @Override public void aiStep() {
        super.aiStep(); if (level().isClientSide) return; if (act() != 0 && tickCount >= actEnd) act(0); if (life > 0 && --life == 0) vanish(); if (owner != null && (!owner.isAlive() || owner.level() != level())) vanish();
        if (kind() == Kind.CHIMERA && tickCount % 20 == 0 && tickCount - getLastHurtByMobTimestamp() > 120 && getHealth() < getMaxHealth()) heal(2);
    }
    /** морок рассеивается */
    void vanish() { if (isRemoved()) return; if (level() instanceof ServerLevel w) { w.sendParticles(ParticleTypes.LARGE_SMOKE, getX(), getY() + .5, getZ(), 22, .35, .3, .35, .02); w.sendParticles(ParticleTypes.REVERSE_PORTAL, getX(), getY() + .5, getZ(), 20, .3, .3, .3, .05); w.playSound(null, blockPosition(), SoundEvents.FIRE_EXTINGUISH, SoundSource.HOSTILE, .5f, 1.5f); } discard(); }
    @Override public void tick() { super.tick(); if (level().isClientSide) client(); }
    void client() {
        phase0 = phase; spd0 = spd; turn0 = turn; hurtA0 = hurtA; dead0 = dead; air0 = air; vis0 = vis; mix0 = mix; double dx = getX() - xo, dz = getZ() - zo; float v = (float) Math.sqrt(dx * dx + dz * dz), a = (float) (2.16 * kind().walk * kind().walk), b = (float) (2.16 * kind().run * kind().run); float s = isAlive() ? v < a ? v / a : 1 + Math.min(1.15f, (v - a) / Math.max(.01f, b - a)) : 0; if (v < .006f) s = 0; spd += (s - spd) * (s > spd ? .35f : .25f); if (spd < .02f) spd = 0;
        double f = Math.toRadians(yBodyRot); float fwd = (float) (-Math.sin(f) * dx + Math.cos(f) * dz); var r = ru.tvink.stalmut.client.MutClient.rig(kind()); if (r != null) phase += Pose.advance(r, kind().style, Math.max(.2f, spd), fwd < -.01f ? -v : v); if (phase > 1000) { phase -= 1000; phase0 -= 1000; }
        turn += (Mth.clamp(Mth.wrapDegrees(yBodyRotO - yBodyRot) / 14f, -1, 1) - turn) * .25f; hurtA = hurtTime > 0 ? Math.max(hurtA, hurtTime / 10f) : hurtA * .7f; dead = isAlive() ? 0 : Math.min(1, dead + .055f); boolean fly = !onGround() && isAlive() && !isInWater(); air += ((fly ? 1 : 0) - air) * .3f; vis += Math.signum((hidden() ? .07f : 1) - vis) * Math.min(Math.abs((hidden() ? .07f : 1) - vis), .06f);
        int e = entityData.get(ACT); int n = e & 255; if (e != lastAct) { lastAct = e; if (n == 0 && act != 0 && Pose.DUR[act] < 0) fade = true; else { act = n; actT = 0; mix = Pose.DUR[n] < 0 ? 0 : 1; mix0 = mix; fade = false; } } actT++; if (Pose.DUR[act] < 0) { mix = Mth.clamp(mix + (fade ? -.16f : .25f), 0, 1); if (fade && mix <= 0) { act = 0; fade = false; } }
        if (ghost() && tickCount % 3 == 0) level().addParticle(ParticleTypes.SMOKE, getRandomX(.6), getRandomY(), getRandomZ(.6), 0, .01, 0); if (hidden() && tickCount % 7 == 0 && spd > .3) level().addParticle(ParticleTypes.CLOUD, getRandomX(.4), getY() + .1, getRandomZ(.4), 0, .01, 0);
    }
    int lastAct; boolean fade;

    // ------------------------------------------------------------------ урон
    DamageSource source() { return new DamageSource(level().registryAccess().registryOrThrow(Registries.DAMAGE_TYPE).getHolderOrThrow(DMG), this); }
    /** ударить: урон, отбрасывание по горизонтали и вверх */
    public boolean strike(LivingEntity t, double k, double push, double up) {
        float d = (float) (getAttributeValue(Attributes.ATTACK_DAMAGE) * k); if (ghost()) d = 1; boolean ok = t.hurt(source(), d); if (DEBUG) StalMut.LOG.info("[мутанты] {}#{} УДАР {} {}", kind().title, getId(), d, ok ? "" : "мимо"); if (ok) { setLastHurtMob(t); playSound(Sounds.get(kind(), "attack"), 1, .9f + random.nextFloat() * .2f); if (push != 0 || up != 0) { Vec3 v = t.position().subtract(position()); v = new Vec3(v.x, 0, v.z).normalize(); t.setDeltaMovement(t.getDeltaMovement().scale(.4).add(v.x * push, up, v.z * push)); t.hurtMarked = true; } if (t instanceof ServerPlayer p) StalMut.fx(p, "shake", (float) Math.min(1, d / 14), 8, this); } return ok;
    }
    @Override public boolean hurt(DamageSource s, float a) {
        if (s.getEntity() instanceof Mutant && !level().isClientSide) return false; boolean ok = super.hurt(s, a); if (ok && !level().isClientSide && brain != null) brain.onHurt(s, a); return ok;
    }
    @Override public boolean causeFallDamage(float d, float m, DamageSource s) { return super.causeFallDamage(d - 6, m, s); }
    @Override protected float getStandingEyeHeight(net.minecraft.world.entity.Pose p, EntityDimensions d) { return d.height * .85f; }
    @Override public boolean canAttack(LivingEntity t) { return t.canBeSeenAsEnemy(); }
    @Override protected boolean shouldDespawnInPeaceful() { return false; }
    @Override public boolean removeWhenFarAway(double d) { return owner != null || super.removeWhenFarAway(d); }
    /** туша лежит минуту: пули и игроки сквозь неё проходят */
    @Override protected void tickDeath() { if (ghost()) { if (!level().isClientSide) vanish(); return; } if (++deathTime >= CORPSE && !level().isClientSide && !isRemoved()) { ((ServerLevel) level()).sendParticles(ParticleTypes.SMOKE, getX(), getY() + .3, getZ(), 12, .4, .1, .4, .01); remove(RemovalReason.KILLED); } }
    @Override public boolean isPickable() { return isAlive(); } @Override public boolean isPushable() { return isAlive() && kind() != Kind.PSEUDOGIANT; } @Override protected boolean shouldDropLoot() { return !ghost(); }
    @Override public void die(DamageSource s) { super.die(s); if (!level().isClientSide) { hidden(false); act(0); getNavigation().stop(); if (brain != null) brain.onDeath(); } }

    @Override public SoundSource getSoundSource() { return SoundSource.HOSTILE; }
    @Override protected SoundEvent getAmbientSound() { return hidden() || ghost() && random.nextInt(3) > 0 ? null : Sounds.get(kind(), "idle"); } @Override protected SoundEvent getHurtSound(DamageSource s) { return Sounds.get(kind(), "hurt"); } @Override protected SoundEvent getDeathSound() { return ghost() ? null : Sounds.get(kind(), "death"); }
    @Override public int getAmbientSoundInterval() { return kind() == Kind.PSEUDOGIANT || kind() == Kind.CONTROLLER ? 190 : kind() == Kind.RAT ? 150 : 130; } @Override protected float getSoundVolume() { return kind() == Kind.PSEUDOGIANT || kind() == Kind.CHIMERA ? 1.8f : kind() == Kind.RAT ? .5f : 1; }
    @Override public float getVoicePitch() { return 1 + (random.nextFloat() - .5f) * .15f; }
    @Override protected void playStepSound(BlockPos p, BlockState s) { if (ghost()) return; if (kind() == Kind.PSEUDOGIANT) { playSound(SoundEvents.RAVAGER_STEP, 1, .55f); for (Player q : level().getEntitiesOfClass(Player.class, getBoundingBox().inflate(9))) if (q instanceof ServerPlayer v) StalMut.fx(v, "shake", .16f, 5, this); } else if (hidden()) playSound(s.getSoundType().getStepSound(), .35f, .8f); else super.playStepSound(p, s); }
    @Override public void addAdditionalSaveData(CompoundTag t) { super.addAdditionalSaveData(t); t.putBoolean("ghost", ghost()); } @Override public void readAdditionalSaveData(CompoundTag t) { super.readAdditionalSaveData(t); if (t.getBoolean("ghost")) { ghost(true); life = 1; } }
    @Override public net.minecraft.world.phys.AABB getBoundingBoxForCulling() { return super.getBoundingBoxForCulling().inflate(1.2); }
}
