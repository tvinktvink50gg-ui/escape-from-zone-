package ru.tvink.stalnpc;

import de.maxhenkel.corpse.corelib.death.Death;
import de.maxhenkel.corpse.entities.CorpseEntity;
import net.minecraft.core.NonNullList;
import net.minecraft.world.entity.EquipmentSlot;
import net.minecraft.world.entity.item.ItemEntity;
import net.minecraft.world.item.ItemStack;

import java.util.Collection;
import java.util.UUID;

/** Отдельный класс: грузится, только если установлен Corpse. */
final class CorpseHook {
    private CorpseHook() {}

    static boolean spawn(NpcEntity npc, Collection<ItemEntity> drops) {
        NonNullList<ItemStack> main = NonNullList.withSize(36, ItemStack.EMPTY);
        NonNullList<ItemStack> armor = NonNullList.withSize(4, ItemStack.EMPTY);
        NonNullList<ItemStack> off = NonNullList.withSize(1, ItemStack.EMPTY);
        NonNullList<ItemStack> equip = NonNullList.withSize(EquipmentSlot.values().length, ItemStack.EMPTY);
        NonNullList<ItemStack> extra = NonNullList.create();
        for (EquipmentSlot s : EquipmentSlot.values()) equip.set(s.ordinal(), npc.getItemBySlot(s).copy());
        // всё, что выпало (оружие, броня, патроны, лут), кладём в тело
        int i = 0;
        for (ItemEntity it : drops) {
            ItemStack st = it.getItem().copy();
            if (st.isEmpty()) continue;
            if (i < main.size()) main.set(i++, st); else extra.add(st);
        }
        // пустое тело тоже остаётся: мод Corpse сам уберёт его через полминуты
        Death death = new Death.Builder(UUID.randomUUID(), UUID.randomUUID())
                .playerName(npc.getName().getString())
                .mainInventory(main).armorInventory(armor).offHandInventory(off).additionalItems(extra).equipment(equip)
                .timestamp(System.currentTimeMillis()).experience(0)
                .posX(npc.getX()).posY(npc.getY()).posZ(npc.getZ())
                .dimension(npc.level().dimension().location().toString()).model((byte) 0).build();
        CorpseEntity c = new CorpseEntity(npc.level());
        try { java.lang.reflect.Field f = CorpseEntity.class.getDeclaredField("death"); f.setAccessible(true); f.set(c, death); } catch (ReflectiveOperationException e) { return false; }   // setDeath есть только на клиенте: на сервере его вырезает Forge
        c.setCorpseUUID(new UUID(0x534E504300000000L | (npc.getUUID().hashCode() & 0x7FFFFFFFL) << 1 | (npc.effectiveSlim() ? 1 : 0), npc.effectiveSkin().hashCode() & 0xFFFFFFFFL));   // скин для CorpseSkin
        c.setCorpseModel((byte) 127);
        c.setCorpseName(npc.getName().getString());
        c.setEquipment(equip);
        c.setPos(npc.getX(), npc.getY(), npc.getZ());
        c.setYRot(npc.getYRot());
        return npc.level().addFreshEntity(c);
    }
}
