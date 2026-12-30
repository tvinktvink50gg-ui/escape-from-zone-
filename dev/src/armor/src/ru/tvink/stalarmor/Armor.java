package ru.tvink.stalarmor;

import com.tacz.guns.api.event.common.EntityHurtByGunEvent;
import net.minecraft.network.chat.Component;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.tags.DamageTypeTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.living.LivingHurtEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;

/** Защита: пули в корпус держат плиты, в голову — нет; от удержанного урона плиты крошатся. */
public final class Armor {
    private int headId = -1; private long headAt;

    /** доля урона, которую держит броник: разбитые плиты держат broken от целых */
    static float reduce(int cls, float whole) { return Conf.REDUCE[Math.max(0, Math.min(6, cls))] * (Conf.broken + (1 - Conf.broken) * Math.min(1, whole * 1.6f)); }

    @SubscribeEvent public void gun(EntityHurtByGunEvent.Pre e) { if (e.isHeadShot() && e.getHurtEntity() instanceof LivingEntity l) { headId = l.getId(); headAt = l.level().getGameTime(); } else headId = -1; }

    /** выстрел в голову: каска или встроенный шлем */
    private void head(LivingEntity l, LivingHurtEvent e, float k) {
        Looks.Look s = Looks.of(l); if (s != null && s.sealed()) { e.setAmount(e.getAmount() * (1 - Conf.REDUCE[s.own().startsWith("exo") ? 4 : 1] * k)); if (s.own().startsWith("exo")) ping(l); return; }
        ItemStack h = Worn.get(l, Worn.HELMET); if (!(h.getItem() instanceof GearItem g)) return; float held = e.getAmount() * reduce(g.g.v(), VestItem.whole(h)) * k; e.setAmount(e.getAmount() - held);
        int old = h.getDamageValue(), now = Math.min(h.getMaxDamage(), old + Math.max(1, Math.round(held * Conf.wear))); h.setDamageValue(now); Worn.save(l, Worn.HELMET, h); ping(l); if (now >= h.getMaxDamage() && old < now && l instanceof ServerPlayer p) p.displayClientMessage(Component.literal("Шлем разбит"), true);
    }
    private static void ping(LivingEntity l) { l.level().playSound(null, l.getX(), l.getEyeY(), l.getZ(), SoundEvents.ANVIL_LAND, SoundSource.PLAYERS, .25f, 1.9f + l.getRandom().nextFloat() * .1f); }

    @SubscribeEvent(priority = EventPriority.LOW) public void hurt(LivingHurtEvent e) {
        LivingEntity l = e.getEntity(); if (l.level().isClientSide || e.getAmount() <= 0) return;
        var src = e.getSource(); String type = src.typeHolder().unwrapKey().map(k -> k.location().toString()).orElse(""); boolean bullet = type.startsWith("tacz:bullet"); float k;
        if (bullet) { if (headId == l.getId() && headAt == l.level().getGameTime()) { head(l, e, type.contains("ignore") ? .6f : 1); return; } k = type.contains("ignore") ? .6f : 1; }            // часть пули, что пробивает броню, плиты держат хуже
        else if (src.is(DamageTypeTags.IS_EXPLOSION)) k = Conf.blast;
        else if (src.getEntity() != null && !src.is(DamageTypeTags.BYPASSES_ARMOR) && !src.is(DamageTypeTags.IS_FIRE)) k = Conf.melee;
        else return;
        ItemStack s = Worn.get(l); if (!(s.getItem() instanceof VestItem v) || v.rig()) return;
        float w = VestItem.whole(s), held = e.getAmount() * reduce(v.v.cls(), w) * k; e.setAmount(e.getAmount() - held);
        int old = s.getDamageValue(), now = Math.min(s.getMaxDamage(), old + Math.max(1, Math.round(held * Conf.wear))); s.setDamageValue(now); Worn.save(l, s);
        if (bullet) l.level().playSound(null, l.getX(), l.getY() + 1.2, l.getZ(), SoundEvents.NETHERITE_BLOCK_HIT, SoundSource.PLAYERS, .7f, 1.5f + l.getRandom().nextFloat() * .3f);
        if (now >= s.getMaxDamage() && old < now) { l.level().playSound(null, l.blockPosition(), SoundEvents.SHIELD_BREAK, SoundSource.PLAYERS, .8f, .8f); if (l instanceof ServerPlayer p) p.displayClientMessage(Component.literal("Плиты броника разбиты"), true); }
    }
}
