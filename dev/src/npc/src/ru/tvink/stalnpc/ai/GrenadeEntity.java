package ru.tvink.stalnpc.ai;

import net.minecraft.core.Direction;
import net.minecraft.core.particles.ParticleTypes;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.projectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.EntityHitResult;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;

/**
 * Граната Ф-1: летит по дуге, отскакивает от стен и пола (теряя скорость), взрывается по запалу.
 * Блоки по умолчанию не ломает (AiConfig.grenadeBreaksBlocks), чтобы не портить карту сервера.
 */
public class GrenadeEntity extends ThrowableItemProjectile {
    private int fuse;

    public GrenadeEntity(EntityType<? extends GrenadeEntity> type, Level lv) { super(type, lv); fuse = fuseTicks(); }

    public GrenadeEntity(Level lv, LivingEntity owner) { super(AiRegistry.GRENADE_TYPE, owner, lv); fuse = fuseTicks(); }

    protected GrenadeEntity(EntityType<? extends GrenadeEntity> type, Level lv, LivingEntity owner) { super(type, owner, lv); fuse = fuseTicks(); }

    protected int fuseTicks() { AiConfig.ensure(); return Math.round(AiConfig.grenadeFuse * 20); }

    /** граната «выдержана» в руке перед броском: до взрыва осталось не больше ticks */
    public void cook(int ticks) { fuse = Math.min(fuse, Math.max(4, ticks)); }

    /** через сколько тиков взорвётся (для НПС, ждущих взрыва перед штурмом) */
    public int fuseLeft() { return fuse; }

    /** взрыв: осколочная — урон и отбрасывание; светошумовая переопределяет */
    protected void detonate() {
        level().explode(this, getX(), getY(0.0625), getZ(), AiConfig.grenadePower,
                AiConfig.grenadeBreaksBlocks ? Level.ExplosionInteraction.TNT : Level.ExplosionInteraction.NONE);
    }

    @Override protected Item getDefaultItem() { return AiRegistry.GRENADE_ITEM; }

    @Override protected float getGravity() { return GrenadeSolver.GRAVITY; }

    @Override public void tick() {
        super.tick();
        if (level().isClientSide) {
            if (tickCount % 2 == 0) level().addParticle(ParticleTypes.SMOKE, getX(), getY() + 0.1, getZ(), 0, 0.02, 0);
            return;
        }
        if (--fuse <= 0) {
            detonate();
            discard();
        }
    }

    /** вместо исчезновения при попадании — отскок */
    @Override protected void onHit(HitResult r) {
        Vec3 v = getDeltaMovement();
        if (r instanceof BlockHitResult bh) {
            Direction f = bh.getDirection();
            v = switch (f.getAxis()) {
                case X -> new Vec3(-v.x, v.y, v.z);
                case Y -> new Vec3(v.x * 0.6, -v.y, v.z * 0.6);   // о пол — ещё и трение
                case Z -> new Vec3(v.x, v.y, -v.z);
            };
            v = v.scale(0.35);
            Vec3 n = Vec3.atLowerCornerOf(f.getNormal());
            setPos(bh.getLocation().add(n.scale(0.06)));
            if (getDeltaMovement().length() > 0.12)
                level().playSound(null, getX(), getY(), getZ(), SoundEvents.CHAIN_HIT, SoundSource.NEUTRAL, 0.7f, 1.4f);
            if (f == Direction.UP && v.length() < 0.08) { v = Vec3.ZERO; setNoGravity(true); }   // легла
        } else if (r instanceof EntityHitResult) {
            v = v.scale(-0.2);
        }
        setDeltaMovement(v);
    }

    @Override public void addAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) { super.addAdditionalSaveData(tag); tag.putInt("Fuse", fuse); }
    @Override public void readAdditionalSaveData(net.minecraft.nbt.CompoundTag tag) { super.readAdditionalSaveData(tag); fuse = tag.getInt("Fuse"); }
}
