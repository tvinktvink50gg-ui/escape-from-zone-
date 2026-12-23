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
    private static final String OWN = "bastion|karkas|exo.*|ssp.*|polyn|sx.*|juggernaut|sci_guard_3|ghillie|ozk|milchem";

    @SubscribeEvent public void join(EntityJoinLevelEvent e) {
        if (e.getLevel().isClientSide || !(e.getEntity() instanceof LivingEntity l) || !Worn.npc(l) || Worn.asked(l) || !suited(l)) return;
        String kind = l.getPersistentData().getString("raid_kind"); Conf.Set c = Conf.NPC.getOrDefault(kind.isEmpty() ? "world" : kind, Conf.NPC.get("world")); RandomSource r = l.getRandom();
        var suit = ForgeRegistries.ITEMS.getKey(l.getItemBySlot(EquipmentSlot.CHEST).getItem()); ItemStack s = ItemStack.EMPTY;
        if (c != null && !c.vests().isEmpty() && r.nextInt(100) < c.chance() && (suit == null || !suit.getPath().matches(OWN))) { VestItem v = StalArmor.byId(c.vests().get(r.nextInt(c.vests().size()))); if (v != null) { s = new ItemStack(v); s.setDamageValue((int) (v.v.hp() * r.nextFloat() * (kind.equals("boss") ? .1f : .45f))); } }
        Worn.save(l, s);
    }
    /** без оружия (торговцы, мирные) броню не выдаём; дадут пушку — спросим при следующей загрузке */
    private static boolean suited(LivingEntity l) { return !l.getMainHandItem().isEmpty(); }

    @SubscribeEvent(priority = EventPriority.HIGH) public void drops(LivingDropsEvent e) {
        LivingEntity l = e.getEntity(); if (l.level().isClientSide || !Worn.npc(l)) return; ItemStack s = Worn.get(l); if (!(s.getItem() instanceof VestItem v)) return;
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
