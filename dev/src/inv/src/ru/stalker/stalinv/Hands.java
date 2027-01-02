package ru.stalker.stalinv;

import java.util.*;
import java.util.function.Supplier;
import java.util.regex.Pattern;
import net.minecraft.network.FriendlyByteBuf;
import net.minecraft.network.chat.Component;
import net.minecraft.network.protocol.game.ClientboundSetCarriedItemPacket;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.sounds.*;
import net.minecraft.world.*;
import net.minecraft.world.entity.player.*;
import net.minecraft.world.item.*;
import net.minecraft.world.level.Level;
import net.minecraftforge.event.ForgeEventFactory;
import net.minecraftforge.network.*;
import net.minecraftforge.registries.ForgeRegistries;

/**
 * В выживании в руки берётся только оружие, медицина и артефакты. Еда, вода, гранаты, болты, фильтры лежат в быстрых ячейках и срабатывают
 * сразу по цифре (или по F в окне), остальное — только в карманах и рюкзаке. Исключения — список hand в config/stalinv-sizes.json.
 */
public final class Hands {
    private Hands() {}
    static final List<String> EXTRA = new ArrayList<>();                                     // начало ид: можно держать в руках
    private static final Map<Item, Integer> KIND = new IdentityHashMap<>(); private static final int HAND = 1, QUICK = 2;
    private static final Pattern MED = Pattern.compile("(.*_)?(ai_?\\d|sas)|.*(med_?kit|medpack|medicine|aid_?kit|bandage|bandge|morphine|painkill|ibuprofen|anti_?rad|antidote|psy_?block|drug|tetracycline|vitamin|pill|syringe|splint|tourniquet|stimul|defibrillator|saline|potassium|yadulin|barvinok|gerkulez|caffeine|sulfadimethoxine|diclofenac|salewa|grizzly|ledx|helix).*"), NOMED = Pattern.compile(".*(empty|waste|shelves|box|decor).*");
    static void reset() { synchronized (KIND) { KIND.clear(); } }

    private static int kind(ItemStack s) {
        Item it = s.getItem(); synchronized (KIND) { Integer k = KIND.get(it); if (k == null) KIND.put(it, k = make(s, it)); return k; }
    }
    private static int make(ItemStack s, Item it) {
        ResourceLocation id = ForgeRegistries.ITEMS.getKey(it); if (id == null) return 0; String n = id.toString(), p = id.getPath(); for (String e : EXTRA) if (n.startsWith(e)) return HAND | QUICK;
        if (ArtBelt.isArtifact(s) || p.startsWith("artefact") || id.getNamespace().equals("stalcrys")) return HAND | QUICK; if (Sizes.key(s) || it instanceof SpawnEggItem || it instanceof ArmorItem) return 0;
        if (it.getClass().getSimpleName().equals("MedItem") || MED.matcher(p).matches() && !NOMED.matcher(p).matches()) return HAND | QUICK; if (Sizes.grenade(s)) return QUICK;
        if (it.isEdible() || s.getUseAnimation() == UseAnim.DRINK) return QUICK; if (it instanceof BlockItem || Sizes.bulky(s) || Grid.vital(s) || id.getNamespace().equals("minecraft") || id.getNamespace().equals("tacz")) return 0; if (it instanceof Sized z && !z.slot().isEmpty()) return 0;
        return acts(it) ? QUICK : 0;
    }
    /** у предмета есть своё действие по правой кнопке */
    private static boolean acts(Item it) {
        try { for (Class<?> c = it.getClass(); c != null && c != Item.class; c = c.getSuperclass()) for (var m : c.getDeclaredMethods()) { var q = m.getParameterTypes(); if (!m.isSynthetic() && m.getReturnType() == InteractionResultHolder.class && q.length == 3 && q[0] == Level.class && q[1] == Player.class && q[2] == InteractionHand.class) return true; } } catch (Throwable ignored) { } return false;
    }
    /** можно держать в руках */
    public static boolean hand(ItemStack s) { return s.isEmpty() || Sizes.isGun(s) || (kind(s) & HAND) != 0; }
    /** можно положить в быструю ячейку 5–9 */
    public static boolean quick(ItemStack s) { return s.isEmpty() || Sizes.isGun(s) || kind(s) != 0; }
    /** F в окне: съесть, выпить, перевязаться, вкрутить фильтр */
    public static boolean usable(ItemStack s) { return !s.isEmpty() && !Sizes.isGun(s) && !Sizes.grenade(s) && kind(s) != 0 && !ArtBelt.isArtifact(s); }
    static boolean free(Player p) { return p.isCreative() || p.isSpectator(); }

    /** лишнее из рук — в рюкзак; не влезло — остаётся в ячейке, но выбрать её нельзя */
    static void tidy(Player p, Grid bag) {
        if (free(p)) return; Inventory v = p.getInventory();
        for (int k = 0; k < 10; k++) { int i = k == 9 ? 40 : k; ItemStack t = v.getItem(i); if (t.isEmpty() || (i > 3 && i < 9 ? quick(t) : hand(t))) continue; if (i < 4 && quick(t)) for (int j = 4; j < 9; j++) if (v.getItem(j).isEmpty() && Sizes.area(t) <= 4) { v.setItem(j, t); v.setItem(i, t = ItemStack.EMPTY); break; } if (t.isEmpty()) continue; ItemStack r = bag.insert(t); if (r.getCount() != t.getCount()) v.setItem(i, r); }
        if (hand(v.getSelected())) return; int to = next(v, v.selected, 0); if (to < 0) { p.drop(v.removeItemNoUpdate(v.selected), false); return; } v.selected = to; if (p instanceof ServerPlayer s) s.connection.send(new ClientboundSetCarriedItemPacket(to));
    }
    /** ближайшая ячейка, которую можно взять в руки: dir ±1 — по колесу, 0 — с первой */
    static int next(Inventory v, int from, int dir) { for (int k = dir == 0 ? 0 : 1; k < 10; k++) { int i = dir == 0 ? k : Math.floorMod(from + dir * k, 9); if (i < 9 && hand(v.getItem(i))) return i; } return -1; }

    // ------------------------------------------------------------ использование, не беря в руки
    /** где лежит: g 0 — рюкзак, 1 — сумка, 3 — ячейка 0…8 */
    private record Ref(int g, int s) {
        ItemStack get(ServerPlayer p) { if (g == 3) return s >= 0 && s < 9 ? p.getInventory().getItem(s) : ItemStack.EMPTY; Grid q = grid(p); return s >= 0 && s < q.size() ? q.get(s) : ItemStack.EMPTY; }
        Grid grid(ServerPlayer p) { return g == 1 ? Extra.grids(p).pouch() : Extra.grids(p).bag(); }
        void spend(ServerPlayer p, ItemStack left) {
            ItemStack t = get(p); if (t.isEmpty()) return;
            if (!left.isEmpty() && left.getItem() == t.getItem() && t.getCount() == 1) t.setTag(left.getTag()); else if (left.isEmpty() || left.getItem() != t.getItem()) { if (g == 3) p.getInventory().removeItem(s, 1); else grid(p).take(s, 1); if (!left.isEmpty()) { ItemStack r = Extra.give(p, left.copy()); if (!r.isEmpty()) p.drop(r, false); } }
            if (g != 3) { Grid q = grid(p); if (!q.get(s).isEmpty()) q.changed(s); } p.getInventory().setChanged();
        }
    }
    private static final class Job { Ref ref; ItemStack one; int left, all; }
    private static final Map<UUID, Job> JOBS = new HashMap<>();

    static void use(ServerPlayer p, int g, int s) {
        Ref f = new Ref(g, s); ItemStack t = f.get(p); if (free(p) || !p.isAlive() || t.isEmpty() || kind(t) == 0 || Sizes.isGun(t) || p.isUsingItem()) return; if (p.getCooldowns().isOnCooldown(t.getItem())) return;
        Job o = JOBS.get(p.getUUID()); if (o != null) { stop(p); if (o.ref.equals(f)) return; }                   // повторное нажатие — отменить
        ItemStack one = t.copyWithCount(1), held = p.getInventory().getSelected(); int sel = p.getInventory().selected; boolean timed; ItemStack left;
        p.getInventory().items.set(sel, one);
        try { one.use(p.level(), p, InteractionHand.MAIN_HAND); timed = p.isUsingItem(); if (timed) { int d = one.getUseDuration(); if (d > 200) { one.releaseUsing(p.level(), p, Math.max(0, d - 30)); timed = false; } p.stopUsingItem(); } left = p.getInventory().items.get(sel); } finally { p.getInventory().items.set(sel, held); }
        if (!timed) { if (Sizes.grenade(t) || g == 3) p.swing(InteractionHand.MAIN_HAND, true); f.spend(p, left); return; }
        Job j = new Job(); j.ref = f; j.one = t.copyWithCount(1); j.left = j.all = Math.max(1, one.getUseDuration()); JOBS.put(p.getUUID(), j); bar(p, j.all, j.one);
    }
    static void tick(ServerPlayer p) {
        Job j = JOBS.get(p.getUUID()); if (j == null) return; ItemStack t = j.ref.get(p); if (!p.isAlive() || free(p) || t.isEmpty() || !ItemStack.isSameItemSameTags(t, j.one)) { stop(p); return; }
        if (--j.left > 0) { if (j.left % 4 == 0 && j.all - j.left > 6) { UseAnim a = j.one.getUseAnimation(); SoundEvent e = a == UseAnim.EAT ? j.one.getEatingSound() : a == UseAnim.DRINK ? j.one.getDrinkingSound() : null; if (e != null) p.level().playSound(null, p.getX(), p.getY(), p.getZ(), e, SoundSource.PLAYERS, .5f, .9f + p.getRandom().nextFloat() * .2f); } return; }
        JOBS.remove(p.getUUID()); ItemStack one = j.one.copy(), was = one.copy(); ItemStack left = ForgeEventFactory.onItemUseFinish(p, was, 0, one.finishUsingItem(p.level(), p)); j.ref.spend(p, left);
    }
    static void stop(ServerPlayer p) { if (JOBS.remove(p.getUUID()) != null) bar(p, 0, ItemStack.EMPTY); }
    static void forget(Player p) { JOBS.remove(p.getUUID()); }

    // ------------------------------------------------------------ пакеты
    record Use(int s) { void run(Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { ServerPlayer p = x.getSender(); if (p != null && s >= 0 && s < 9 && !hand(p.getInventory().getItem(s))) Hands.use(p, 3, s); }); x.setPacketHandled(true); } }
    /** полоса «ем / пью» у игрока */
    record Bar(int ticks, ItemStack what) { void run(Supplier<NetworkEvent.Context> c) { var x = c.get(); x.enqueueWork(() -> { all = ticks; item = what; since = System.currentTimeMillis(); }); x.setPacketHandled(true); } }
    static volatile int all; static volatile ItemStack item = ItemStack.EMPTY; static volatile long since;
    private static void bar(ServerPlayer p, int n, ItemStack t) { StalInv.NET.send(PacketDistributor.PLAYER.with(() -> p), new Bar(n, t)); }
    static void init() {
        StalInv.NET.registerMessage(4, Use.class, (m, b) -> b.writeByte(m.s), b -> new Use(b.readByte()), Use::run, Optional.of(NetworkDirection.PLAY_TO_SERVER));
        StalInv.NET.registerMessage(5, Bar.class, (m, b) -> { b.writeVarInt(m.ticks); b.writeItem(m.what); }, b -> new Bar(b.readVarInt(), b.readItem()), Bar::run, Optional.of(NetworkDirection.PLAY_TO_CLIENT));
    }
}
