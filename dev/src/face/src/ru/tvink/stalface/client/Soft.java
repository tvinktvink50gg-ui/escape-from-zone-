package ru.tvink.stalface.client;

import com.mojang.blaze3d.platform.NativeImage;
import net.minecraft.client.renderer.texture.DynamicTexture;

/** картинка с уменьшенными копиями: вдали кожа не рябит */
    final class Soft extends DynamicTexture {
        Soft(NativeImage im) { super(im); }
        @Override public void upload() {
            NativeImage im = getPixels(); if (im == null) return; int n = 4; com.mojang.blaze3d.platform.TextureUtil.prepareImage(getId(), n, im.getWidth(), im.getHeight()); bind(); NativeImage a = im;
            for (int l = 0; l <= n; l++) { a.upload(l, 0, 0, 0, 0, a.getWidth(), a.getHeight(), true, true, true, false); if (l == n) break; NativeImage b = new NativeImage(Math.max(1, a.getWidth() / 2), Math.max(1, a.getHeight() / 2), false); for (int y = 0; y < b.getHeight(); y++) for (int x = 0; x < b.getWidth(); x++) b.setPixelRGBA(x, y, avg(a.getPixelRGBA(x * 2, y * 2), a.getPixelRGBA(x * 2 + 1, y * 2), a.getPixelRGBA(x * 2, y * 2 + 1), a.getPixelRGBA(x * 2 + 1, y * 2 + 1))); if (a != im) a.close(); a = b; }
            if (a != im) a.close(); setFilter(false, true);
        }
        private static int avg(int a, int b, int c, int d) { int r = 0; for (int s = 0; s < 32; s += 8) r |= (((a >>> s & 255) + (b >>> s & 255) + (c >>> s & 255) + (d >>> s & 255) + 2) / 4) << s; return r; }
    }
