package ru.tvink.stalloot.client;

import com.mojang.blaze3d.platform.*;
import com.mojang.blaze3d.vertex.*;
import java.util.*;
import net.minecraft.client.Minecraft;
import net.minecraft.client.renderer.*;
import net.minecraft.client.renderer.texture.AbstractTexture;
import net.minecraft.resources.ResourceLocation;
import net.minecraft.server.packs.resources.ResourceManager;
import org.lwjgl.opengl.*;
import ru.tvink.stalloot.LootMod;

/** Большая картинка с уменьшенными копиями (mipmap): издалека не рябит */
final class GateTex extends AbstractTexture {
    final ResourceLocation src; GateTex(ResourceLocation s) { src = s; }
    @Override public void load(ResourceManager m) throws java.io.IOException {
        try (var in = m.open(src); NativeImage i = NativeImage.read(in)) { TextureUtil.prepareImage(getId(), 4, i.getWidth(), i.getHeight()); i.upload(0, 0, 0, false); bind(); GL30.glGenerateMipmap(GL11.GL_TEXTURE_2D); GL11.glTexParameterf(GL11.GL_TEXTURE_2D, GL14.GL_TEXTURE_LOD_BIAS, -.4f); }
    }
    static final Map<String, RenderType> ALL = new HashMap<>();
    static RenderType type(String id) { return ALL.computeIfAbsent(id, k -> { ResourceLocation n = new ResourceLocation(LootMod.ID, "gate_tex/" + k); Minecraft.getInstance().getTextureManager().register(n, new GateTex(new ResourceLocation(LootMod.ID, "textures/gate/" + k + ".png"))); return T.make(n); }); }
    static final class T extends RenderType {
        private T() { super("", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 0, false, false, () -> { }, () -> { }); }
        static RenderType make(ResourceLocation t) { return create("stalloot_gate", DefaultVertexFormat.NEW_ENTITY, VertexFormat.Mode.QUADS, 1 << 18, true, false, CompositeState.builder().setShaderState(RENDERTYPE_ENTITY_SOLID_SHADER).setTextureState(new TextureStateShard(t, true, true)).setTransparencyState(NO_TRANSPARENCY).setLightmapState(LIGHTMAP).setOverlayState(OVERLAY).createCompositeState(true)); }
    }
}
