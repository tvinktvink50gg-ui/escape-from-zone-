package ru.tvink.stalmut.client;

import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.resources.ResourceLocation;
import net.minecraftforge.client.event.*;
import net.minecraftforge.common.MinecraftForge;
import net.minecraftforge.eventbus.api.IEventBus;
import ru.tvink.stalmut.*;
import ru.tvink.stalmut.anim.Rig;

public final class MutClient {
    static final Map<Kind, Rig> RIGS = new EnumMap<>(Kind.class); static final Set<Kind> BAD = EnumSet.noneOf(Kind.class);
    public static Rig rig(Kind k) { Rig r = RIGS.get(k); if (r != null || BAD.contains(k)) return r; try (var in = Minecraft.getInstance().getResourceManager().open(new ResourceLocation(StalMut.MODID, "zmut/" + k.id + ".zmut"))) { RIGS.put(k, r = Rig.load(in)); } catch (Exception e) { BAD.add(k); StalMut.LOG.error("[мутанты] модель " + k.id, e); } return r; }
    public static void init(IEventBus b) {
        b.addListener((EntityRenderersEvent.RegisterRenderers e) -> { StalMut.TYPES.forEach((k, t) -> e.registerEntityRenderer(t.get(), c -> new MutRenderer(c, k))); e.registerEntityRenderer(StalMut.SHOT.get(), ShotRenderer::new); });
        b.addListener((RegisterGuiOverlaysEvent e) -> e.registerBelowAll("psi", Effects::overlay)); b.addListener((RegisterClientReloadListenersEvent e) -> e.registerReloadListener((net.minecraft.server.packs.resources.ResourceManagerReloadListener) m -> { RIGS.clear(); BAD.clear(); })); MinecraftForge.EVENT_BUS.register(Effects.class);
    }
}
