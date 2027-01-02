package ru.tvink.stalgraf;

import com.mojang.blaze3d.systems.RenderSystem;
import org.joml.Matrix4f;
import org.lwjgl.opengl.*;

/** Небо одним треугольником: рассеивание, солнце за дымкой, два слоя облаков, ночью звёзды и луна */
final class Sky {
    private static Gl g; private static boolean bad;
    static void draw(Matrix4f view, Matrix4f proj) {
        if (bad) return; try {
            if (g == null) g = new Gl("sky"); RenderSystem.disableDepthTest(); RenderSystem.depthMask(false); RenderSystem.disableBlend(); RenderSystem.disableCull(); g.begin(); Air a = Air.A;
            g.mat("Inv", new Matrix4f(proj).mul(view).invert()); GL20.glUniform4f(g.u("T"), a.time, a.over, a.rain, Cfg.clouds()); GL20.glUniform4f(g.u("P"), a.cx, a.cz, a.day, a.moon); GL11.glDrawArrays(GL11.GL_TRIANGLES, 0, 3); g.end();
        } catch (Throwable t) { bad = true; StalGraf.LOG.error("Картинка Зоны: небо", t); }
    }
}
