package ru.tvink.stalface.client;

import com.mojang.blaze3d.platform.NativeImage;

/** картинка с уменьшенными копиями: вдали кожа не рябит */
    final class Soft extends net.minecraft.client.renderer.texture.AbstractTexture {
        /** картинка уходит на видеокарту, в памяти не остаётся */
        Soft(NativeImage im) { this(im, false); }
        /** repeat — повторяется без швов; на слабом ПК крупные картинки вдвое меньше */
        Soft(NativeImage im, boolean repeat) {
            if (LOW && im.getWidth() > 1024 && !repeat) im = half(im); int n = repeat ? 7 : 5; com.mojang.blaze3d.platform.TextureUtil.prepareImage(getId(), n, im.getWidth(), im.getHeight()); bind(); NativeImage a = im;
            for (int l = 0; l <= n; l++) { a.upload(l, 0, 0, 0, 0, a.getWidth(), a.getHeight(), true, true, true, false); if (l < n) a = half(a); else a.close(); }
            setFilter(false, true); if (repeat) { org.lwjgl.opengl.GL11.glTexParameteri(3553, 10242, 10497); org.lwjgl.opengl.GL11.glTexParameteri(3553, 10243, 10497); setFilter(true, true); }
            float max = ANISO; if (max > 1) org.lwjgl.opengl.GL11.glTexParameterf(3553, 0x84FE, max);
        }
        private static final boolean LOW = Boolean.getBoolean("zone.lowpc"); private static final float ANISO = org.lwjgl.opengl.GL.getCapabilities().GL_EXT_texture_filter_anisotropic ? Math.min(LOW ? 2 : 8, org.lwjgl.opengl.GL11.glGetFloat(0x84FF)) : 1;
        private static NativeImage half(NativeImage a) { NativeImage b = new NativeImage(Math.max(1, a.getWidth() / 2), Math.max(1, a.getHeight() / 2), false); for (int y = 0; y < b.getHeight(); y++) for (int x = 0; x < b.getWidth(); x++) b.setPixelRGBA(x, y, avg(a.getPixelRGBA(x * 2, y * 2), a.getPixelRGBA(x * 2 + 1, y * 2), a.getPixelRGBA(x * 2, y * 2 + 1), a.getPixelRGBA(x * 2 + 1, y * 2 + 1))); a.close(); return b; }
        @Override public void load(net.minecraft.server.packs.resources.ResourceManager r) {}
        private static int avg(int a, int b, int c, int d) { int r = 0; for (int s = 0; s < 32; s += 8) r |= (((a >>> s & 255) + (b >>> s & 255) + (c >>> s & 255) + (d >>> s & 255) + 2) / 4) << s; return r; }
    }
