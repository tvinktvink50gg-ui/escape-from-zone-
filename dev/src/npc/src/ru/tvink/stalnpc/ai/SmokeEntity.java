package ru.tvink.stalnpc.ai;

import net.minecraft.server.level.ServerLevel;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.entity.EntityType;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.Item;
import net.minecraft.world.level.Level;

/** Дымовая граната РДГ-2: через 1,5 с — облако радиусом 4,5 блока на 20 с (Smoke). Урона нет. */
public class SmokeEntity extends GrenadeEntity {
    public SmokeEntity(EntityType<? extends SmokeEntity> type, Level lv) { super(type, lv); }
    public SmokeEntity(Level lv, LivingEntity owner) { super(AiRegistry.SMOKE_TYPE, lv, owner); }

    @Override protected int fuseTicks() { return 30; }
    @Override protected Item getDefaultItem() { return AiRegistry.SMOKE_ITEM; }

    @Override protected void detonate() {
        if (!(level() instanceof ServerLevel sl)) return;
        sl.playSound(null, getX(), getY(), getZ(), SoundEvents.FIRE_EXTINGUISH, SoundSource.NEUTRAL, 1.5f, 0.6f);
        Smoke.add(sl, position().add(0, 1.2, 0), 4.5, 400);
    }
}
