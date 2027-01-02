package ru.tvink.stalgraf;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.util.Mth;
import net.minecraft.world.level.LightLayer;
import net.minecraft.world.level.levelgen.Heightmap;
import org.joml.Matrix4f;
import org.lwjgl.opengl.*;
import org.lwjgl.system.MemoryUtil;

import java.nio.FloatBuffer;

/** Частицы на видеокарте: место, полёт и вращение каждой — формула от номера и времени (dust.vsh), процессор тратит одну команду. Крыши и землю они знают по карте высот 128×128 вокруг игрока. */
final class Dust {
    private static final int S = 128; private static Gl g; private static boolean bad; private static int tex, row; private static FloatBuffer buf; private static ClientLevel was; private static float lamp = 1;
    static void draw(Matrix4f view, Matrix4f proj) {
        if (bad) return; try {
            Minecraft mc = Minecraft.getInstance(); ClientLevel w = mc.level; if (w == null || mc.player == null) return; if (g == null) g = new Gl("dust"); Air a = Air.A; RenderSystem.enableDepthTest(); RenderSystem.depthFunc(515); RenderSystem.depthMask(false); RenderSystem.disableCull(); RenderSystem.enableBlend(); RenderSystem.blendFuncSeparate(770, 771, 1, 771);
            var at = mc.gameRenderer.getMainCamera().getBlockPosition(); float l = Math.max(w.getBrightness(LightLayer.BLOCK, at) / 15f, w.getBrightness(LightLayer.SKY, at) / 15f * Math.max(.05f, a.day)); lamp += (l - lamp) * .08f;
            g.begin(); int act = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE); GL13.glActiveTexture(GL13.GL_TEXTURE0 + 11); map(w, mc.player.getBlockX(), mc.player.getBlockZ()); GL20.glUniform1i(g.u("Map"), 11); GL13.glActiveTexture(act);
            g.mat("Mvp", new Matrix4f(proj).mul(view)); GL20.glUniform4f(g.u("Cam"), a.cx, a.camY, a.cz, a.time); float k = Math.min(2, Cfg.particles()); float gust = .6f + .4f * Mth.sin(a.time * .13f) + a.rain; GL20.glUniform4f(g.u("Wind"), .94f * gust, .34f * gust, a.rain, lamp); GL20.glUniform4f(g.u("Env"), a.day, a.mist, a.over, a.on ? 1 : 0);
            int motes = a.rain > .5f ? 0 : (int) (1400 * k), leaves = (int) (110 * k), fog = (int) (70 * k); GL20.glUniform3i(g.u("Kind"), motes, motes + leaves, 0); GL31.glDrawArraysInstanced(GL11.GL_TRIANGLES, 0, 6, motes + leaves + fog); g.end();
        } catch (Throwable t) { bad = true; StalGraf.LOG.error("Картинка Зоны: частицы", t); }
    }
    /** восемь рядов карты за кадр; после телепорта — вся сразу */
    private static void map(ClientLevel w, int px, int pz) {
        boolean all = tex == 0 || was != w; if (tex == 0) { tex = GL11.glGenTextures(); GL11.glBindTexture(3553, tex); for (int[] q : new int[][]{{10241, 9728}, {10240, 9728}, {10242, 10497}, {10243, 10497}}) GL11.glTexParameteri(3553, q[0], q[1]); Tex.plain(); GL11.glTexImage2D(3553, 0, GL30.GL_R32F, S, S, 0, GL11.GL_RED, GL11.GL_FLOAT, (FloatBuffer) null); buf = MemoryUtil.memAllocFloat(S); } else GL11.glBindTexture(3553, tex);
        was = w; Tex.plain(); int n = all ? S : 4; for (int i = 0; i < n; i++) { row = row + 1 & S - 1; int z = pz - S / 2 + Math.floorMod(row - (pz - S / 2), S); buf.clear(); for (int c = 0; c < S; c++) { int x = px - S / 2 + Math.floorMod(c - (px - S / 2), S); buf.put(w.getHeight(Heightmap.Types.MOTION_BLOCKING, x, z)); } buf.flip(); GL11.glTexSubImage2D(3553, 0, 0, row, S, 1, GL11.GL_RED, GL11.GL_FLOAT, buf); }
    }
}
