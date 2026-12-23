package ru.tvink.stalloot;

import com.google.gson.JsonObject;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.*;
import net.minecraft.world.item.context.UseOnContext;
import net.minecraft.world.level.Level;
import ru.stalker.stalinv.Sized;

/** Предмет добычи: только в рюкзак, на землю или на полку */
public class LootItem extends Item implements Sized {
    public final int[] cells; public final float fit; public final String group; public final int price; public final float[] dim;
    static final java.util.Map<String, String> GROUPS = java.util.Map.of("tech", "Техника", "tool", "Инструмент", "mat", "Материалы", "home", "Быт", "gold", "Ценности", "sci", "Наука", "mutant", "Часть мутанта");
    public LootItem(JsonObject j) { super(new Properties().stacksTo(1)); cells = new int[]{j.getAsJsonArray("cells").get(0).getAsInt(), j.getAsJsonArray("cells").get(1).getAsInt()}; fit = j.get("fit").getAsFloat(); group = j.get("group").getAsString(); price = j.get("price").getAsInt(); dim = new float[3]; for (int i = 0; i < 3; i++) dim[i] = j.getAsJsonArray("dim").get(i).getAsFloat(); }
    @Override public int[] cells() { return cells; }
    @Override public float fit() { return fit; }
    /** в творческом режиме можно поставить куда угодно */
    @Override public InteractionResult useOn(UseOnContext c) {
        Level w = c.getLevel(); Player p = c.getPlayer(); if (p == null || !p.isCreative()) return InteractionResult.PASS; if (!w.isClientSide) { var h = c.getClickLocation(); LootEntity e = LootEntity.of((net.minecraft.server.level.ServerLevel) w, h.x, h.y, h.z, c.getItemInHand().copyWithCount(1), p.getYRot() + 180); e.keep = true; w.addFreshEntity(e); } return InteractionResult.sidedSuccess(w.isClientSide);
    }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) { t.add(Component.literal(GROUPS.getOrDefault(group, "Добыча")).withStyle(ChatFormatting.GRAY)); t.add(Component.literal("В руки не взять: только в рюкзак").withStyle(ChatFormatting.DARK_GRAY)); }
}
