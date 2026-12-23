package ru.tvink.stalloot;

import com.google.gson.JsonObject;
import java.util.List;
import net.minecraft.ChatFormatting;
import net.minecraft.network.chat.Component;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;

/** Ключ: что открывает и сколько раз осталось — в самом предмете. Лежит в рюкзаке, дверь находит его сама */
public class KeyItem extends LootItem {
    KeyItem(JsonObject j) { super(j); }
    public static String id(ItemStack s) { return s.getItem() instanceof KeyItem && s.hasTag() ? s.getTag().getString("key") : ""; }
    @Override public Component getName(ItemStack s) { return s.hasTag() && !s.getTag().getString("n").isEmpty() ? Component.literal(s.getTag().getString("n")) : super.getName(s); }
    @Override public void appendHoverText(ItemStack s, Level l, List<Component> t, TooltipFlag f) {
        if (id(s).isEmpty()) { t.add(Component.literal("Ни к чему не подходит").withStyle(ChatFormatting.DARK_GRAY)); return; }
        String h = s.getTag().getString("h"); if (!h.isEmpty()) t.add(Component.literal(h).withStyle(ChatFormatting.GRAY)); int u = s.getTag().getInt("u"), m = s.getTag().getInt("m"); t.add(Component.literal(m <= 0 ? "Не ломается" : "Осталось открытий: " + u + " из " + m).withStyle(m > 0 && u <= 1 ? ChatFormatting.RED : ChatFormatting.YELLOW)); t.add(Component.literal("Достаточно держать в рюкзаке").withStyle(ChatFormatting.DARK_GRAY));
    }
    @Override public boolean isBarVisible(ItemStack s) { return s.hasTag() && s.getTag().getInt("m") > 0 && s.getTag().getInt("u") < s.getTag().getInt("m"); }
    @Override public int getBarWidth(ItemStack s) { return Math.max(1, Math.round(13f * s.getTag().getInt("u") / s.getTag().getInt("m"))); }
    @Override public int getBarColor(ItemStack s) { return 0xD2A94E; }
}
