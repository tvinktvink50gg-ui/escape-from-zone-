package ru.tvink.stalarmor;

import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.sounds.SoundEvents;
import net.minecraft.sounds.SoundSource;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.InteractionResultHolder;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.Item;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.TooltipFlag;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Extra;
import ru.stalker.stalinv.Sized;

import java.util.List;

/** Фильтр: ПКМ — вкрутить в надетую маску. */
public final class FilterItem extends Item implements Sized {
    public FilterItem() { super(new Properties().stacksTo(4)); }
    @Override public Component getName(ItemStack s) { return Component.literal("Фильтр противогаза"); }
    @Override public int[] cells() { return new int[]{1, 1}; }
    @Override public boolean bulky() { return false; }
    @Override public double kg() { return .3; }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { t.add(Component.literal("ПКМ — поставить в надетый противогаз").withStyle(ChatFormatting.GRAY)); }
    @Override public InteractionResultHolder<ItemStack> use(Level l, Player p, InteractionHand h) {
        ItemStack s = p.getItemInHand(h); if (l.isClientSide) return InteractionResultHolder.success(s);
        ItemStack m = Extra.get(p).getItem(Extra.MASK);
        if (!(m.getItem() instanceof GearItem g) || g.g.hp() == 0) { p.displayClientMessage(Component.literal("Противогаз не надет"), true); return InteractionResultHolder.fail(s); }
        if (m.getDamageValue() == 0) { p.displayClientMessage(Component.literal("Фильтр ещё новый"), true); return InteractionResultHolder.fail(s); }
        ItemStack n = m.copy(); n.setDamageValue(0); Extra.get(p).setItem(Extra.MASK, n); if (!p.getAbilities().instabuild) s.shrink(1); p.getCooldowns().addCooldown(this, 30);
        l.playSound(null, p.blockPosition(), SoundEvents.ARMOR_EQUIP_CHAIN, SoundSource.PLAYERS, .8f, .8f); p.displayClientMessage(Component.literal("Фильтр заменён"), true); return InteractionResultHolder.consume(s);
    }
}
