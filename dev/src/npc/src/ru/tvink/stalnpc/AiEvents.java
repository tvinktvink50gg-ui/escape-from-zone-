package ru.tvink.stalnpc;

import net.minecraft.world.entity.EntityDimensions;
import net.minecraft.world.entity.Pose;
import net.minecraftforge.event.entity.EntityEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;

/** Присевший НПС ниже — за укрытием в него сложнее попасть. */
@Mod.EventBusSubscriber(modid = "stalnpc")
public final class AiEvents {
    private AiEvents() {}

    @SubscribeEvent
    public static void size(EntityEvent.Size e) {
        if (e.getEntity() instanceof NpcEntity && e.getPose() == Pose.CROUCHING) {
            EntityDimensions d = e.getOldSize();
            e.setNewSize(EntityDimensions.scalable(d.width, 1.35f));
            e.setNewEyeHeight(1.15f);
        }
    }
}
