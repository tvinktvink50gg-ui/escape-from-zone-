package ru.tvink.stalnpc.ai;

import net.minecraft.nbt.CompoundTag;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResult;
import net.minecraft.world.damagesource.DamageSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.entity.projectile.ThrowableItemProjectile;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.Level;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import ru.tvink.stalnpc.AiConfig;
import ru.tvink.stalnpc.NpcEntity;

/**
 * Растяжка: Ф-1, привязанная к колышку на точке патруля. Лежит на земле (видно, если смотреть под ноги).
 * Задел чужой (игрок не в творческом, НПС враждебной хозяину фракции) — щелчок и через 0,3 с взрыв.
 * Shift+ПКМ — снять (отдаёт гранату). Сама исчезает через 10 минут. Хозяин выгружен/погиб — срабатывает только на игроков.
 */
public class TripwireEntity extends ThrowableItemProjectile {
    private int age, armed = -1;

    public TripwireEntity(EntityType<? extends TripwireEntity> type, Level lv) { super(type, lv); setNoGravity(true); }
    public TripwireEntity(Level lv, LivingEntity owner, Vec3 at) {
        super(AiRegistry.TRIP_TYPE, owner, lv);
        setNoGravity(true); setPos(at.x, at.y + 0.05, at.z); setDeltaMovement(Vec3.ZERO);
    }

    @Override protected Item getDefaultItem() { return AiRegistry.GRENADE_ITEM; }
    @Override protected void onHit(HitResult r) {}
    @Override public boolean isPickable() { return true; }

    @Override public void tick() {
        setDeltaMovement(Vec3.ZERO);
        super.tick();
        if (level().isClientSide) return;
        if (++age > 12000) { discard(); return; }
        if (armed >= 0) {
            if (--armed <= 0) {
                AiConfig.ensure();
                level().explode(this, getX(), getY(), getZ(), AiConfig.grenadePower,
                        AiConfig.grenadeBreaksBlocks ? Level.ExplosionInteraction.TNT : Level.ExplosionInteraction.NONE);
                discard();
            }
            return;
        }
        if (age % 4 != 0) return;
        for (LivingEntity e : level().getEntitiesOfClass(LivingEntity.class, getBoundingBox().inflate(0.9, 0.6, 0.9))) {
            if (triggers(e)) {
                armed = 6;
                level().playSound(null, getX(), getY(), getZ(), SoundEvents.TRIPWIRE_CLICK_ON, SoundSource.HOSTILE, 1.2f, 1.0f);
                break;
            }
        }
    }

    private boolean triggers(LivingEntity e) {
        if (!e.isAlive()) return false;
        if (e instanceof Player p) {
            if (p.isCreative() || p.isSpectator()) return false;
            return !(getOwner() instanceof NpcEntity o) || !o.isFriend(p);
        }
        if (!(getOwner() instanceof NpcEntity o) || e == o) return false;
        if (e instanceof NpcEntity n) {
            String a = n.getSquad(), b = o.getSquad();
            if (a != null && !a.isEmpty() && a.equals(b)) return false;
            return o.isEnemy(n);
        }
        return false;
    }

    @Override public InteractionResult interact(Player p, InteractionHand hand) {
        if (!p.isShiftKeyDown()) return InteractionResult.PASS;
        if (!level().isClientSide) {
            p.getInventory().add(new ItemStack(AiRegistry.GRENADE_ITEM));
            p.displayClientMessage(Component.literal("§aРастяжка снята"), true);
            level().playSound(null, getX(), getY(), getZ(), SoundEvents.TRIPWIRE_DETACH, SoundSource.PLAYERS, 1f, 1f);
            discard();
        }
        return InteractionResult.sidedSuccess(level().isClientSide);
    }

    @Override public boolean hurt(DamageSource s, float amount) {
        if (!level().isClientSide && armed < 0 && amount > 0) armed = 2;          // попали пулей/взрывом — рванёт
        return true;
    }

    @Override public void addAdditionalSaveData(CompoundTag t) { super.addAdditionalSaveData(t); t.putInt("Age", age); }
    @Override public void readAdditionalSaveData(CompoundTag t) { super.readAdditionalSaveData(t); age = t.getInt("Age"); }
}
