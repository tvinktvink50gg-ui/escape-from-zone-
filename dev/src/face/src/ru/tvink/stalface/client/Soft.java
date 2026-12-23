package ru.tvink.stalface.client;

import com.mojang.blaze3d.platform.NativeImage;

/** картинка с уменьшенными копиями: вдали кожа не рябит */
    final class Soft extends net.minecraft.client.renderer.texture.AbstractTexture {
        /** картинка уходит на видеокарту, в памяти не остаётся */
        Soft(NativeImage im) {
            int n = 4; com.mojang.blaze3d.platform.TextureUtil.prepareImage(getId(), n, im.getWidth(), im.getHeight()); bind(); NativeImage a = im;
            for (int l = 0; l <= n; l++) { a.upload(l, 0, 0, 0, 0, a.getWidth(), a.getHeight(), true, true, true, false); NativeImage b = null; if (l < n) { b = new NativeImage(Math.max(1, a.getWidth() / 2), Math.max(1, a.getHeight() / 2), false); for (int y = 0; y < b.getHeight(); y++) for (int x = 0; x < b.getWidth(); x++) b.setPixelRGBA(x, y, avg(a.getPixelRGBA(x * 2, y * 2), a.getPixelRGBA(x * 2 + 1, y * 2), a.getPixelRGBA(x * 2, y * 2 + 1), a.getPixelRGBA(x * 2 + 1, y * 2 + 1))); } a.close(); a = b; }
            setFilter(false, true);
        }
        @Override public void load(net.minecraft.server.packs.resources.ResourceManager r) {}
        private static int avg(int a, int b, int c, int d) { int r = 0; for (int s = 0; s < 32; s += 8) r |= (((a >>> s & 255) + (b >>> s & 255) + (c >>> s & 255) + (d >>> s & 255) + 2) / 4) << s; return r; }
    }
