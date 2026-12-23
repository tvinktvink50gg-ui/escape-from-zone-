package ru.tvink.stalnpc;

import net.minecraftforge.event.entity.living.LivingDropsEvent;
import net.minecraftforge.eventbus.api.EventPriority;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.ModList;
import net.minecraftforge.fml.common.Mod;

/** После смерти НПС остаётся тело (мод Corpse) со всем его снаряжением и лутом. */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class NpcCorpses {
    private NpcCorpses() {}

    @SubscribeEvent(priority = EventPriority.LOW)
    public static void drops(LivingDropsEvent e) {
        if (!(e.getEntity() instanceof NpcEntity npc) || npc.level().isClientSide || !ModList.get().isLoaded("corpse")) return;
        try {
            if (CorpseHook.spawn(npc, e.getDrops())) e.setCanceled(true);
        } catch (Throwable t) {
            com.mojang.logging.LogUtils.getLogger().warn("[НПС] тело не получилось, обычный дроп", t);
        }
    }
}
