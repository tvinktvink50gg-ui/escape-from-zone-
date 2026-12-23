package ru.tvink.stalarmor;

import net.minecraft.core.NonNullList;
import net.minecraft.network.chat.Component;
import net.minecraft.world.entity.player.Player;
import net.minecraft.world.item.ItemStack;
import ru.stalker.stalinv.Extra;

import java.util.Map;
import java.util.WeakHashMap;

/** Заражение: без маски обычный костюм защищает плохо, маска помогает, пока жив фильтр; у герметичных костюмов всё своё. */
public final class Filter {
    private Filter() {}
    /** какая часть защиты костюма остаётся без маски */
    private static final float BARE = .4f;
    private static NonNullList<ItemStack> list; private static Player who;
    private static final Map<Player, Integer> LAST = new WeakHashMap<>();

    /** stalarts собрал снаряжение игрока для расчёта */
    public static void gear(Player p, NonNullList<ItemStack> l) { who = p; list = l; }
    /** stat — BIO_PROT или RAD_PROT; m — множитель дозы, что насчитал stalarts; suit — защита костюма, % */
    public static float mult(NonNullList<ItemStack> l, String stat, float m, float suit) {
        if (l != list || who == null) return m; boolean bio = stat.equals("BIO_PROT"); if (!bio && !stat.equals("RAD_PROT")) return m; Player p = who; Looks.Look k = Looks.of(p);
        if (k != null && k.sealed()) return m * (1 - (bio ? k.bio() : k.rad()) / 100f);
        ItemStack s = Extra.get(p).getItem(Extra.MASK); boolean on = GearItem.works(s); GearItem.Gear g = on ? ((GearItem) s.getItem()).g : null; boolean real = on && g.hp() > 0;
        if (!real && suit > 0 && suit < 100) m = m / (1 - suit / 100f) * (1 - suit * BARE / 100f);
        if (on) m *= 1 - g.v() * (bio ? 1f : .45f) / 100f;
        if (real && !p.level().isClientSide && !p.getAbilities().instabuild) {
            Integer t = LAST.get(p); if (t == null || p.tickCount - t >= 18 || p.tickCount < t) { LAST.put(p, p.tickCount); s.setDamageValue(Math.min(s.getMaxDamage(), s.getDamageValue() + 1)); Extra.get(p).setChanged(); int q = GearItem.left(s); if (q == 0) p.displayClientMessage(Component.literal("Фильтр забит! Поставь новый"), true); else if (q == 60) p.displayClientMessage(Component.literal("Фильтра осталось на минуту"), true); }
        }
        return m;
    }
}
