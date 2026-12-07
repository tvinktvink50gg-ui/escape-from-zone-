package ru.tvink.stalinterior.client;

import net.minecraft.client.renderer.block.BlockModelShaper;
import net.minecraft.client.resources.model.BakedModel;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraftforge.api.distmarker.Dist;
import net.minecraftforge.client.event.ModelEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import net.minecraftforge.fml.common.Mod;
import ru.tvink.stalinterior.Reg;

import java.util.Map;

@Mod.EventBusSubscriber(modid = "stalinterior", bus = Mod.EventBusSubscriber.Bus.MOD, value = Dist.CLIENT)
public final class ClientInit {
    private ClientInit() {}

    @SubscribeEvent
    public static void renderers(net.minecraftforge.client.event.EntityRenderersEvent.RegisterRenderers e) {
        e.registerEntityRenderer(ru.tvink.stalinterior.Reg.DECOR.get(), DecorRenderer::new);
        e.registerBlockEntityRenderer(ru.tvink.stalinterior.Reg.DOOR_BE.get(), ZDoorRenderer::new);
    }

    /** Первый запуск сборки: все категории звука 50%. Потом игрок меняет их сам — сохраняется как обычно.
     *  Музыка Minecraft выключена всегда, её ползунок скрыт. */
    @SubscribeEvent
    public static void firstRun(net.minecraftforge.fml.event.lifecycle.FMLClientSetupEvent e) {
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(ClientInit::noMusic);
        net.minecraftforge.common.MinecraftForge.EVENT_BUS.addListener(ClientInit::hideMusicSlider);
        e.enqueueWork(() -> {
            try {
                net.minecraft.client.Minecraft mc = net.minecraft.client.Minecraft.getInstance();
                java.nio.file.Path flag = net.minecraftforge.fml.loading.FMLPaths.CONFIGDIR.get().resolve("stalzone-volume-init-v2.txt");
                if (!java.nio.file.Files.exists(flag)) {
                    for (net.minecraft.sounds.SoundSource src : net.minecraft.sounds.SoundSource.values())
                        if (src != net.minecraft.sounds.SoundSource.MUSIC) mc.options.getSoundSourceOptionInstance(src).set(0.5);
                    java.nio.file.Files.writeString(flag, "Громкость сборки выставлена на 50% при первом запуске. Удалите файл, чтобы сбросить снова.\n");
                }
                mc.options.getSoundSourceOptionInstance(net.minecraft.sounds.SoundSource.MUSIC).set(0.0);
                mc.options.save();
            } catch (Exception ex) { org.slf4j.LoggerFactory.getLogger("stalinterior").warn("volume init", ex); }
        });
    }

    /** исключения: звуки, которые берут наши мутанты и двери */
    static boolean KEEP(String p) {
        return p.startsWith("entity.hoglin.") || p.startsWith("entity.ravager.") || p.startsWith("entity.warden.roar")
                || p.equals("entity.zombie.attack_iron_door") || p.equals("entity.player.attack.knockback")
                || p.startsWith("block.wooden_door.") || p.startsWith("block.iron_door.") || p.startsWith("entity.enderman.teleport");
    }

    static void noMusic(net.minecraftforge.client.event.sound.PlaySoundEvent e) {
        if (e.getSound() == null) return;
        if (e.getSound().getSource() == net.minecraft.sounds.SoundSource.MUSIC) { e.setSound(null); return; }
        // все стандартные звуки Minecraft выключены (свои звуки модов играют)
        net.minecraft.resources.ResourceLocation id = e.getSound().getLocation();
        if (id.getNamespace().equals("minecraft") && !KEEP(id.getPath())) e.setSound(null);
    }

    static void hideMusicSlider(net.minecraftforge.client.event.ScreenEvent.Init.Post e) {
        if (!(e.getScreen() instanceof net.minecraft.client.gui.screens.SoundOptionsScreen)) return;
        net.minecraft.client.OptionInstance<Double> music = net.minecraft.client.Minecraft.getInstance().options.getSoundSourceOptionInstance(net.minecraft.sounds.SoundSource.MUSIC);
        for (net.minecraft.client.gui.components.events.GuiEventListener l : e.getListenersList())
            if (l instanceof net.minecraft.client.gui.components.OptionsList list) {
                net.minecraft.client.gui.components.AbstractWidget w = list.findOption(music);
                if (w != null) { w.visible = false; w.active = false; }
            }
    }

    @SubscribeEvent
    public static void bake(ModelEvent.ModifyBakingResult e) {
        Map<ResourceLocation, BakedModel> models = e.getModels();
        for (Block b : new Block[]{Reg.THIN_WALL.get(), Reg.OFFSET.get()})
            for (BlockState s : b.getStateDefinition().getPossibleStates()) {
                ResourceLocation k = BlockModelShaper.stateToModelLocation(s);
                BakedModel old = models.get(k);
                if (old != null) models.put(k, new MimicModel(old));
            }
    }
}
