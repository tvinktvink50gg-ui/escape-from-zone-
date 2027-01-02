package ru.tvink.stalarmor;

import net.minecraft.util.RandomSource;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;
import net.minecraftforge.event.entity.EntityJoinLevelEvent;
import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.registries.ForgeRegistries;

import java.util.ArrayList;
import java.util.List;

/** Броня НПС: выдаётся один раз при появлении, с убитого падает целой редко, чаще — частями. */
public final class NpcGear {
    /** костюмы со своей бронёй или химзащитой — поверх не надевают */
    private static final String OWN = "ghillie|scilab|scipsilab|milofficer|hoodie";

    @SubscribeEvent public void join(EntityJoinLevelEvent e) {
        if (!e.getLevel().isClientSide && e.getEntity() instanceof LivingEntity q && Worn.npc(q) && suited(q) && !Worn.asked(q, Worn.HELMET) && !Worn.asked(q, Worn.MASK)) head(q);
        if (e.getLevel().isClientSide || !(e.getEntity() instanceof LivingEntity l) || !Worn.npc(l) || Worn.asked(l, Worn.VEST) || !suited(l)) return;
        String kind = l.getPersistentData().getString("raid_kind"); Conf.Set c = Conf.NPC.getOrDefault(kind.isEmpty() ? "world" : kind, Conf.NPC.get("world")); RandomSource r = l.getRandom();
        var suit = ForgeRegistries.ITEMS.getKey(l.getItemBySlot(EquipmentSlot.CHEST).getItem()); Looks.Look k = Looks.of(l); ItemStack s = ItemStack.EMPTY, g = ItemStack.EMPTY;
        if (c != null && (suit == null || !suit.getPath().matches(OWN)) && (k == null || !k.sealed() && k.vest() == null)) {
            String wear = k == null ? "" : k.wear(); VestItem v = pick(r, c.vests(), c.chance(), wear), w = pick(r, c.rigs(), c.rig(), wear);
            if (v != null) { s = new ItemStack(v); s.setDamageValue((int) (v.v.hp() * r.nextFloat() * (kind.equals("boss") ? .1f : .45f))); } if (w != null) g = new ItemStack(w);
        }
        ItemStack b = bag(r, kind, k); l.getPersistentData().put(Worn.BAG, b.isEmpty() ? new net.minecraft.nbt.CompoundTag() : b.save(new net.minecraft.nbt.CompoundTag()));
        l.getPersistentData().put(Worn.RIG, g.isEmpty() ? new net.minecraft.nbt.CompoundTag() : g.save(new net.minecraft.nbt.CompoundTag())); Worn.save(l, s);
    }
    /** рюкзак: у кого костюм с рюкзаком — такой же, остальным — иногда; за экзорамой и баллонами не носят */
    private static ItemStack bag(RandomSource r, String kind, Looks.Look k) {
        String own = k == null ? null : k.back(); BagItem b = null; if (own != null && !own.startsWith("pack")) return ItemStack.EMPTY;
        if (own != null) b = StalArmor.bag(own.equals("pack_brown") ? "bag_tour_brown" : own.equals("pack_black") ? "bag_tour_black" : "bag_tour");
        else if (!kind.equals("sniper") && r.nextInt(100) < (kind.equals("boss") || kind.equals("raider") ? 45 : 28)) { String[] a = (kind.equals("boss") || kind.equals("raider") ? "bag_raid bag_raid_black bag_raid_multi bag_tour_black" : "bag_sidor bag_sidor bag_sidor_grey bag_tour_brown bag_tour").split(" "); b = StalArmor.bag(a[r.nextInt(a.length)]); }
        return b == null ? ItemStack.EMPTY : new ItemStack(b);
    }
    /** на тёмную одежду — чёрное, на камуфляж — лесное, если у вещи есть такая окраска */
    private static VestItem pick(RandomSource r, List<String> ids, int chance, String wear) {
        if (ids.isEmpty() || r.nextInt(100) >= chance) return null; String id = StalArmor.now(ids.get(r.nextInt(ids.size()))), to = wear.matches("black|duty|navy|guard|telnik|sweater|denim") ? "_black" : wear.equals("camo") && r.nextInt(3) > 0 ? "_multi" : null;
        if (to != null) { VestItem v = StalArmor.byId(id.replaceFirst("_[a-z]+$", to)); if (v != null) return v; } return StalArmor.byId(id);
    }
    /** кому что на голову: костюм → {маски, шанс, шлемы, шанс}, % */
    private static final Object[][] HEAD = {
        {"bandit.*|hvybandit|leather|hoodcoat|hoodie", "baff hustka_red hustka_black gp5 resp", 60, "ushanka_black ushanka weld_jaws weld_skull moto_red tanker steel_black", 32},
        {"duty.*|psz.*|dolg.*|hvyduty", "pmk gp5 baff", 65, "ratnik_black steel_black heavy_black", 75},
        {"loner.*|stalker.*|hood.*|veter.*", "gp5 resp hustka_red baff_olive pano pmk", 50, "miner_orange miner_white ushanka tanker_brown tanker weld_petryk weld_danger moto_blue steel", 42},
        {"merc.*", "pano pano baff", 60, "fast_black fast ratnik_black", 75},
        {"monolith.*|hvymono", "pano baff pmk", 70, "ratnik_snow heavy_black ratnik_snow", 85},
        {"sci.*|guard_blue|heavy_blue", "pmk pano resp", 65, "ratnik_black ratnik_black heavy_black", 80},
        {"army.*|mil.*|heavy.*|taran|taktik.*|spetsnaz|berill|hvymil", "pmk baff_olive baff", 60, "ratnik fast_multi steel ratnik heavy", 85},
        {"freedom.*|veter.*|hvyfreedom", "pano pmk baff_olive", 55, "fast_multi steel", 40},
        {".*", "gp5 resp pmk hustka_black baff_olive pano", 55, "steel ratnik fast ushanka miner_white tanker", 28}};
    private static void head(LivingEntity l) {
        RandomSource r = l.getRandom(); var suit = ForgeRegistries.ITEMS.getKey(l.getItemBySlot(EquipmentSlot.CHEST).getItem()); String id = l.getItemBySlot(EquipmentSlot.CHEST).isEmpty() || suit == null ? "" : suit.getPath(); boolean boss = l.getPersistentData().getString("raid_kind").equals("boss"); ItemStack m = ItemStack.EMPTY, h = ItemStack.EMPTY;
        if (!Looks.sealed(l)) for (Object[] q : HEAD) if (id.matches((String) q[0])) { m = pick(r, (String) q[1], (int) q[2]); h = pick(r, boss ? "heavy heavy_black" : (String) q[3], boss ? 90 : (int) q[4]); break; } if (Rules.clash(h, m)) m = ItemStack.EMPTY;
        l.getPersistentData().put(Worn.MASK, m.isEmpty() ? new net.minecraft.nbt.CompoundTag() : m.save(new net.minecraft.nbt.CompoundTag())); Worn.save(l, Worn.HELMET, h);
    }
    private static ItemStack pick(RandomSource r, String ids, int chance) { if (r.nextInt(100) >= chance) return ItemStack.EMPTY; String[] a = ids.split(" "); GearItem g = StalArmor.gear(a[r.nextInt(a.length)]); if (g == null) return ItemStack.EMPTY; ItemStack s = new ItemStack(g); if (s.isDamageableItem()) s.setDamageValue((int) (s.getMaxDamage() * (.15f + r.nextFloat() * .6f))); return s; }
    /** без оружия (торговцы, мирные) броню не выдаём; дадут пушку — спросим при следующей загрузке */
    private static boolean suited(LivingEntity l) { return !l.getMainHandItem().isEmpty(); }

    @SubscribeEvent(priority = EventPriority.HIGH) public void drops(LivingDropsEvent e) {
        LivingEntity l = e.getEntity(); if (l.level().isClientSide || !Worn.npc(l)) return; for (String k : new String[]{Worn.MASK, Worn.HELMET, Worn.RIG, Worn.BAG}) { ItemStack q = Worn.get(l, k); if (!q.isEmpty() && l.getRandom().nextInt(100) < (l.getPersistentData().getString("raid_kind").equals("boss") ? 60 : k.equals(Worn.MASK) ? 30 : k.equals(Worn.RIG) ? 15 : k.equals(Worn.BAG) ? 25 : 22)) e.getDrops().add(new ItemEntity(l.level(), l.getX(), l.getY() + .3, l.getZ(), q.copy())); }
        if (l.getRandom().nextInt(100) < 5) e.getDrops().add(new ItemEntity(l.level(), l.getX(), l.getY() + .3, l.getZ(), new ItemStack(StalArmor.FILTER.get())));
        ItemStack s = Worn.get(l); if (!(s.getItem() instanceof VestItem v)) return;
        RandomSource r = l.getRandom(); boolean boss = l.getPersistentData().getString("raid_kind").equals("boss"); List<ItemStack> out = new ArrayList<>();
        if (r.nextInt(100) < (boss ? Conf.wholeBoss : Conf.whole)) out.add(s.copy());
        else {
            // плиты целы не всегда: чем сильнее избит броник, тем реже
            List<ItemStack> p = new ArrayList<>(List.of(StalArmor.SHELL.get().of(v.v.id()), StalArmor.STRAPS.get().of(""))); if (r.nextFloat() < VestItem.whole(s) + .15f) p.add(StalArmor.PLATES.get().of("c" + v.v.cls()));
            int n = r.nextInt(100) < Conf.second ? 2 : 1; for (int i = 0; i < n && !p.isEmpty(); i++) out.add(p.remove(r.nextInt(p.size())));
        }
        for (ItemStack t : out) e.getDrops().add(new ItemEntity(l.level(), l.getX(), l.getY() + .3, l.getZ(), t));
    }
}
