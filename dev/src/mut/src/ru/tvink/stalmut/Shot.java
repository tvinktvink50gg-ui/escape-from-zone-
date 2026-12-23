package ru.tvink.stalmut;

import net.minecraft.core.particles.*;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.protocol.Packet;
import net.minecraft.network.protocol.game.ClientGamePacketListener;
import net.minecraft.network.syncher.*;
import net.minecraft.server.level.*;
import net.minecraft.sounds.*;
import net.minecraft.world.entity.*;
import net.minecraft.world.level.*;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.phys.*;
import net.minecraftforge.network.NetworkHooks;

/** Летящее: кислота плоти (растекается лужей и жжёт) или ком земли псевдогиганта */
public class Shot extends Entity {
    static final EntityDataAccessor<Byte> TYPE = SynchedEntityData.defineId(Shot.class, EntityDataSerializers.BYTE); static final EntityDataAccessor<Boolean> POOL = SynchedEntityData.defineId(Shot.class, EntityDataSerializers.BOOLEAN); Mutant from; int pool;
    public Shot(EntityType<?> t, Level l) { super(t, l); } @Override protected void defineSynchedData() { entityData.define(TYPE, (byte) 0); entityData.define(POOL, false); } public boolean rock() { return entityData.get(TYPE) == 1; } public boolean pool() { return entityData.get(POOL); }
    /** бросок по дуге так, чтобы попасть в цель с упреждением */
    static void fire(Mutant m, LivingEntity t, boolean rock, double speed) {
        Shot s = StalMut.SHOT.get().create(m.level()); s.entityData.set(TYPE, (byte) (rock ? 1 : 0)); s.from = m; Vec3 f = Vec3.directionFromRotation(0, m.yBodyRot), p = m.position().add(f.scale(m.getBbWidth() * .8)).add(0, m.getBbHeight() * (rock ? 1 : .75), 0); s.setPos(p); double dist = t.position().distanceTo(p), tt = Math.max(6, dist / speed); Vec3 aim = t.position().add(t.getDeltaMovement().multiply(tt * .8, 0, tt * .8)).add(0, rock ? .9 : .4, 0).subtract(p); s.setDeltaMovement(aim.x / tt, aim.y / tt + .5 * .05 * tt, aim.z / tt); m.level().addFreshEntity(s);
    }
    @Override public void tick() {
        super.tick(); if (pool()) { if (level().isClientSide) { if (random.nextInt(4) == 0) level().addParticle(ParticleTypes.SNEEZE, getX() + (random.nextFloat() - .5) * 1.8, getY() + .1, getZ() + (random.nextFloat() - .5) * 1.8, 0, .015, 0); return; } if (++pool > 110) { discard(); return; } if (pool % 10 == 0) for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, new AABB(position(), position()).inflate(1.1, .6, 1.1))) if (!(e instanceof Mutant) && e.onGround()) e.hurt(damageSources().magic(), 1.5f); return; }
        Vec3 v = getDeltaMovement(), a = position(), b = a.add(v); HitResult h = level().clip(new ClipContext(a, b, ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this)); if (h.getType() != HitResult.Type.MISS) b = h.getLocation();
        if (!level().isClientSide) { LivingEntity q = null; for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().expandTowards(v).inflate(.3))) if (!(e instanceof Mutant) && e.isAlive()) q = e; if (q != null || h.getType() != HitResult.Type.MISS || tickCount > 120) { setPos(b); land(q); return; } }
        else for (int i = 0; i < 2; i++) level().addParticle(rock() ? new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DIRT.defaultBlockState()) : ParticleTypes.SNEEZE, getX() + (random.nextFloat() - .5) * .3, getY() + .2, getZ() + (random.nextFloat() - .5) * .3, 0, 0, 0); setPos(b); setDeltaMovement(v.add(0, -.05, 0));
    }
    void land(LivingEntity hit) {
        ServerLevel w = (ServerLevel) level(); if (rock()) { w.sendParticles(new BlockParticleOption(ParticleTypes.BLOCK, Blocks.DIRT.defaultBlockState()), getX(), getY() + .3, getZ(), 70, .7, .3, .7, .25); w.playSound(null, blockPosition(), Sounds.get("slam"), SoundSource.HOSTILE, 1.4f, 1); for (LivingEntity e : w.getEntitiesOfClass(LivingEntity.class, new AABB(position(), position()).inflate(2.6))) if (!(e instanceof Mutant)) { double d = Math.sqrt(e.distanceToSqr(this)); if (from != null) e.hurt(from.source(), (float) (e == hit ? 12 : Math.max(2, 9 - d * 3))); Vec3 k = e.position().subtract(position()).normalize(); e.push(k.x * .5, .35, k.z * .5); e.hurtMarked = true; if (e instanceof ServerPlayer p) StalMut.fx(p, "shake", .7f, 12, this); } discard(); return; }
        w.sendParticles(ParticleTypes.SNEEZE, getX(), getY() + .2, getZ(), 26, .6, .2, .6, .06); w.playSound(null, blockPosition(), Sounds.get("acid"), SoundSource.HOSTILE, 1, 1); if (hit != null) { if (from != null) from.strike(hit, .8, 0, 0); else hit.hurt(damageSources().magic(), 4); } var g = w.clip(new ClipContext(position().add(0, .3, 0), position().add(0, -4, 0), ClipContext.Block.COLLIDER, ClipContext.Fluid.NONE, this)); if (g.getType() == HitResult.Type.MISS) { discard(); return; } setPos(g.getLocation().add(0, .02, 0)); setDeltaMovement(Vec3.ZERO); entityData.set(POOL, true);
    }
    @Override protected void readAdditionalSaveData(CompoundTag t) { discard(); } @Override protected void addAdditionalSaveData(CompoundTag t) { } @Override public boolean shouldBeSaved() { return false; } @Override public Packet<ClientGamePacketListener> getAddEntityPacket() { return NetworkHooks.getEntitySpawningPacket(this); }
}
