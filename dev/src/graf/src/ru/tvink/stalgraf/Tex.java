package ru.tvink.stalgraf;

import org.lwjgl.opengl.*;
import org.lwjgl.system.MemoryUtil;

import javax.imageio.ImageIO;
import java.awt.image.*;
import java.nio.ByteBuffer;
import java.util.concurrent.CompletableFuture;

/** Слои земли: два массива картинок на видеокарте (цвет 1024, нормаль с высотой 512). В атлас игры не входят. */
final class Tex {
    static final String[] L = {"grass", "moss", "leaves", "coarse", "mud", "gravel", "clay", "dark", "rock"}; private static final CompletableFuture<?>[] JOB = new CompletableFuture<?>[L.length * 2]; private static final byte[][] PX = new byte[L.length * 2][]; private static int c, n; static boolean bad;
    static void load() { for (int i = 0; i < JOB.length; i++) { int k = i; JOB[i] = CompletableFuture.runAsync(() -> PX[k] = read(L[k / 2] + (k % 2 == 0 ? "_c" : "_n"))); } }
    private static byte[] read(String f) {
        try (var in = Tex.class.getResourceAsStream("/assets/stalgraf/tex/" + f + ".jpg")) {
            BufferedImage a = ImageIO.read(in), b = a; if (a.getType() != BufferedImage.TYPE_3BYTE_BGR) { b = new BufferedImage(a.getWidth(), a.getHeight(), BufferedImage.TYPE_3BYTE_BGR); b.createGraphics().drawImage(a, 0, 0, null); }
            byte[] s = ((DataBufferByte) b.getRaster().getDataBuffer()).getData(), o = new byte[s.length]; for (int i = 0; i < s.length; i += 3) { o[i] = s[i + 2]; o[i + 1] = s[i + 1]; o[i + 2] = s[i]; } return o;
        } catch (Throwable t) { StalGraf.LOG.error("Картинка Зоны: нет текстуры {}", f, t); bad = true; return null; }
    }
    /** привязать к ячейкам 11 и 12 */
    static void bind() {
        if (bad) return; if (c == 0) { CompletableFuture.allOf(JOB).join(); if (bad) return; c = make(1024, 0); n = make(512, 1); java.util.Arrays.fill(PX, null); }
        GL13.glActiveTexture(GL13.GL_TEXTURE0 + 11); GL11.glBindTexture(GL30.GL_TEXTURE_2D_ARRAY, c); GL13.glActiveTexture(GL13.GL_TEXTURE0 + 12); GL11.glBindTexture(GL30.GL_TEXTURE_2D_ARRAY, n);
    }
    private static int make(int s, int o) {
        int t = GL11.glGenTextures(), g = GL30.GL_TEXTURE_2D_ARRAY; GL11.glBindTexture(g, t); GL11.glTexParameteri(g, 10241, 9987); GL11.glTexParameteri(g, 10240, 9729); GL11.glTexParameteri(g, 10242, 10497); GL11.glTexParameteri(g, 10243, 10497); if (GL.getCapabilities().GL_EXT_texture_filter_anisotropic) GL11.glTexParameterf(g, 0x84FE, 4);
        plain(); GL12.glTexImage3D(g, 0, GL11.GL_RGB8, s, s, L.length, 0, GL11.GL_RGB, GL11.GL_UNSIGNED_BYTE, (ByteBuffer) null); ByteBuffer b = MemoryUtil.memAlloc(s * s * 3); for (int i = 0; i < L.length; i++) { b.clear(); b.put(PX[i * 2 + o]).flip(); GL12.glTexSubImage3D(g, 0, 0, 0, i, s, s, 1, GL11.GL_RGB, GL11.GL_UNSIGNED_BYTE, b); } MemoryUtil.memFree(b); GL30.glGenerateMipmap(g); return t;
    }
    /** игра оставляет свои отступы строк — для своей картинки ставим обычные */
    static void plain() { com.mojang.blaze3d.systems.RenderSystem.pixelStore(3317, 1); com.mojang.blaze3d.systems.RenderSystem.pixelStore(3314, 0); com.mojang.blaze3d.systems.RenderSystem.pixelStore(3315, 0); com.mojang.blaze3d.systems.RenderSystem.pixelStore(3316, 0); GL15.glBindBuffer(35052, 0); }
}
