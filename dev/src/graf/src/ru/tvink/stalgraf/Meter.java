package ru.tvink.stalgraf;

import net.minecraft.client.Minecraft;
import net.minecraft.network.chat.Component;
import net.minecraftforge.event.TickEvent;
import net.minecraftforge.eventbus.api.SubscribeEvent;
import org.lwjgl.opengl.*;

/** /graf test — сколько стоит картинка: 5 секунд с ней, 5 без неё; время кадра на видеокарте и целиком. Стоять на месте. */
public final class Meter {
    private static final int N = 8; private static int[] q; private static int w, stage; private static long until, from, last; private static boolean was, now; private static final double[] gpu = new double[2], all = new double[2]; private static final int[] ng = new int[2], na = new int[2];
    static int start() { if (stage != 0) return 0; was = Cfg.off; for (int i = 0; i < 2; i++) { gpu[i] = all[i] = 0; ng[i] = na[i] = 0; } say("Картинка Зоны: меряю, 15 секунд стой на месте"); go(1); return 1; }
    private static void go(int s) { stage = s; StalGraf.Client.all(s == 1); long t = System.nanoTime(); from = t + 3_500_000_000L; until = from + 4_000_000_000L; }
    private static void say(String s) { Minecraft.getInstance().gui.getChat().addMessage(Component.literal(s)); StalGraf.LOG.info(s); }
    private static boolean timer() { var c = GL.getCapabilities(); return c.GL_ARB_timer_query || c.OpenGL33; }
    @SubscribeEvent public static void frame(TickEvent.RenderTickEvent e) {
        if (stage == 0) return; long t = System.nanoTime(); int s = stage - 1;
        if (timer()) { if (q == null) { q = new int[N * 2]; GL15.glGenQueries(q); w = 0; } int i = w % N * 2;
            if (e.phase == TickEvent.Phase.START) { if (w >= N) { long a = ARBTimerQuery.glGetQueryObjecti64(q[i], GL15.GL_QUERY_RESULT), b = ARBTimerQuery.glGetQueryObjecti64(q[i + 1], GL15.GL_QUERY_RESULT); if (t > from + 300_000_000L) { gpu[s] += (b - a) / 1e6; ng[s]++; } } ARBTimerQuery.glQueryCounter(q[i], ARBTimerQuery.GL_TIMESTAMP); now = true; }
            else if (now) { ARBTimerQuery.glQueryCounter(q[i + 1], ARBTimerQuery.GL_TIMESTAMP); w++; now = false; } }
        if (e.phase != TickEvent.Phase.START) return; if (t > from && last > from) { all[s] += (t - last) / 1e6; na[s]++; } last = t; if (t < until) return;
        if (stage == 1) { go(2); return; } stage = 0; w = 0; StalGraf.Client.all(!was); double a = gpu[0] / Math.max(1, ng[0]), b = gpu[1] / Math.max(1, ng[1]), c = all[0] / Math.max(1, na[0]), d = all[1] / Math.max(1, na[1]);
        say(String.format("Картинка Зоны: видеокарта %.1f мс на кадр, без неё %.1f; кадров в секунду %.0f, без неё %.0f", a, b, 1000 / Math.max(c, .01), 1000 / Math.max(d, .01)));
    }
}
