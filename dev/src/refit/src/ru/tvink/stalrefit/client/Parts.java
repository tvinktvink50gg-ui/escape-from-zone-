package ru.tvink.stalrefit.client;

import com.tacz.guns.client.model.BedrockAttachmentModel;
import com.tacz.guns.client.model.bedrock.BedrockPart;
import com.tacz.guns.client.particle.ThirdPersonMuzzleParticleManager;
import net.minecraft.client.Minecraft;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.item.ItemDisplayContext;
import net.minecraft.world.item.ItemStack;
import ru.tvink.stalrefit.Lamp;

public final class Parts {
    public static boolean beam = true;
    public static void state(BedrockAttachmentModel m, ItemStack gun, ItemDisplayContext t) {
        boolean g = gun != null && !gun.isEmpty(); int mode = g ? Lamp.mode(gun) : 0; beam = (mode & 2) != 0;
        BedrockPart lit = m.getNode("lamp_illuminated"); if (lit != null) lit.visible = (mode & 1) != 0;
        BedrockPart open = m.getNode("open"); if (open == null) return;
        LivingEntity e = t.firstPerson() ? Minecraft.getInstance().player : t == ItemDisplayContext.THIRD_PERSON_RIGHT_HAND ? ThirdPersonMuzzleParticleManager.currentEntity : null; boolean down = e != null && e.getPose() == Pose.SWIMMING && !e.isInWater();
        show(open, down); show(m.getNode("folded"), !down);
    }
    /** загрузчик сеток у деталей видимость кости не спрашивает — прячем размером */
    private static void show(BedrockPart p, boolean on) { if (p != null) p.xScale = p.yScale = p.zScale = on ? 1 : 1e-4f; }
}
