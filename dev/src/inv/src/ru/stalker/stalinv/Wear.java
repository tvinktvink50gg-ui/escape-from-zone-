package ru.stalker.stalinv;

import net.minecraft.world.Container;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;

import java.util.function.Function;

/** Что с чем можно носить: одно правило для сервера (не даёт надеть) и окна (красит ячейки). */
public final class Wear {
    private Wear() {}
    /** ячейки окна по порядку: 0 костюм, 1 броник, 2–3 гранаты, 4 шлем, 5 маска, 6 разгрузка, 7 рюкзак */
    public static final String[] SLOT = {"suit", "vest", "grenade", "grenade", "helmet", "mask", "rig", "pack"};
    /** by — ячейка, которая мешает, text — почему */
    public record Block(String by, String text) {}
    /** slot — куда надевают, s — что (пусто: просто закрыта ли ячейка костюмом), on — что уже надето; null — можно. Ставит stalarmor */
    public interface Rule { Block test(String slot, ItemStack s, Function<String, ItemStack> on); }
    public static Rule RULE = (slot, s, on) -> null;

    public static String key(ItemStack s) {
        if (s.isEmpty()) return ""; if (s.getItem() instanceof Sized z && !z.slot().isEmpty()) return z.slot(); if (Sizes.grenade(s)) return "grenade"; return LivingEntity.getEquipmentSlotForItem(s) == EquipmentSlot.CHEST ? "suit" : "";
    }
    static int extra(String slot) { return switch (slot) { case "vest" -> Extra.VEST; case "helmet" -> Extra.HELMET; case "mask" -> Extra.MASK; case "rig" -> Extra.RIG; case "pack" -> Extra.PACK; default -> -1; }; }
    static Block why(Player p, Container x, String slot, ItemStack s) { return RULE.test(slot, s, k -> k.equals("suit") ? p.getItemBySlot(EquipmentSlot.CHEST) : extra(k) < 0 ? ItemStack.EMPTY : x.getItem(extra(k))); }
}
