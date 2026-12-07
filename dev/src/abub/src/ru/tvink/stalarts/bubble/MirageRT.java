package ru.tvink.stalarts.bubble;

import com.mojang.blaze3d.systems.RenderSystem;
import com.mojang.blaze3d.vertex.DefaultVertexFormat;
import com.mojang.blaze3d.vertex.VertexFormat;
import net.minecraft.client.renderer.RenderType;
import net.minecraft.resources.ResourceLocation;

/**
 * «Зеркало марева» внутри кольца «Слюды»: прозрачная часть меша рисуется не обычной текстурой,
 * а своим типом рендера — перед отрисовкой пакета экран копируется в FBO, шейдер преломляет его.
 * Подключено вместо RenderType.entityTranslucent в ArtMeshRenderer.
 */
public final class MirageRT extends RenderType {
    private static RenderType TYPE;
    private MirageRT() { super("stalarts_mirage_dummy", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 256, false, false, () -> {}, () -> {}); }

    private static RenderType make(CompositeState st) {
        try {   // RenderType.create закрыт в ванилле: зовём через SRG-имя
            java.lang.reflect.Method m = net.minecraftforge.fml.util.ObfuscationReflectionHelper.findMethod(RenderType.class, "m_173215_",
                    String.class, VertexFormat.class, VertexFormat.Mode.class, int.class, boolean.class, boolean.class, CompositeState.class);
            return (RenderType) m.invoke(null, "stalarts_mirage", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 4096, true, false, st);
        } catch (Exception e) { org.slf4j.LoggerFactory.getLogger("stalarts").error("mirage rendertype", e); return null; }
    }

    public static RenderType pick(ResourceLocation rl) {
        if (rl != null && rl.getPath().contains("mica_albedo") && BubbleClient.MIRAGE != null) {
            if (TYPE == null) TYPE = make(CompositeState.builder()
                            .setShaderState(new ShaderStateShard(() -> BubbleClient.MIRAGE))
                            .setTextureState(new EmptyTextureStateShard(() -> {
                                BubbleClient.capture(net.minecraft.client.Minecraft.getInstance().getMainRenderTarget());
                                RenderSystem.setShaderTexture(0, BubbleClient.CAP.getColorTextureId());
                            }, () -> {}))
                            .setTransparencyState(NO_TRANSPARENCY).setCullState(NO_CULL)
                            .setLightmapState(LIGHTMAP).setOverlayState(OVERLAY).setWriteMaskState(COLOR_WRITE)
                            .createCompositeState(false));
            if (TYPE != null) return TYPE;
        }
        return RenderType.entityTranslucent(rl);
    }
}
