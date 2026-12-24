package ru.tvink.stalnpc.ai.client;

import java.util.*;

/** Подбор мест оружия (NpcPose.HOLD, STANCE): случайный спуск, цена — проходы сквозь тело + недотянутые кисти + отличие от задуманного наклона. java …Fit <номер|все> */
public class Fit {
    static final String[][] G = {{"ak47", "8"}, {"hk_mp5a5", "6"}, {"ai_awp", "9"}, {"m870", "8.5"}, {"pkm", "9"}}, L = {{"ai_awp", "9"}, {"m870", "8.5"}, {"pkm", "9"}}, S = {{"ak47", "8"}, {"hk_mp5a5", "6"}}, P = {{"glock_17", "0"}};
    static void set(NpcPose p, int i) {
        p.state = 0; p.flags = 0; p.crouch = false; p.speed = 0; p.headPitch = 0; p.force = 0;
        switch (i) { case 3, 4 -> p.state = 1; case 5, 6 -> { p.state = 1; p.speed = .27f; } case 7, 8 -> { p.state = 1; p.crouch = true; } case 9 -> { p.state = 6; p.crouch = true; } case 10 -> p.force = 1; case 11 -> { p.state = 9; p.crouch = true; } case 12, 13 -> p.state = 2; case 14 -> { p.state = 2; p.flags = 16; } case 15 -> p.state = 3; case 16 -> p.state = 8; case 17 -> { p.state = 4; p.crouch = true; } case 18 -> p.state = 5; }
    }
    static float cost(int i, float[] want, boolean show) throws Exception {
        String[][] g = i == 0 ? S : i == 1 ? L : i == 2 || i == 4 || i == 6 || i == 8 || i == 13 ? P : G; float c = 0;
        for (String[] a : g) { boolean pi = g == P, lg = a[0].equals("ai_awp") || a[0].equals("m870") || a[0].equals("pkm"); GunShape sh = GunShape.of(a[0], pi, lg);
            for (int v = 0; v < (i == 12 || i == 13 ? 5 : i == 5 || i == 6 ? 6 : 1); v++) {
                NpcPose p = new NpcPose(); p.human(false); p.gun = true; p.pistol = pi; p.longGun = lg; p.gunId = a[0]; p.support = Float.parseFloat(a[1]); p.seed = 3; set(p, i);
                if (i == 12 || i == 13) { p.headPitch = v == 1 ? .45f : v == 2 ? -.45f : 0; p.crouch = v == 3; p.speed = v == 4 ? .1f : 0; } p.update(5); for (int k = 0; k < (i == 5 || i == 6 ? 6 + v * 3 : v == 4 ? 12 : i == 10 ? 40 : 2); k++) p.update(1 / 60f);
                float[] r = Clip0.one(p, sh, pi); float q = (v == 0 ? 1 : .4f) * (2 * r[0] + 2 * r[1] + 1.2f * r[2] + .8f * Math.max(0, r[3] - .3f) + .8f * Math.max(0, r[4] - 1.7f) + 3 * Math.max(0, r[5] - .3f) + (i == 14 || i == 18 ? 0 : 2f) * Math.max(0, r[6] - .5f) + 1.5f * r[7] + .9f * Math.max(0, r[8] - .4f));
                c += q / g.length; if (show && v == 0) System.out.printf("    %-9s голова %.1f грудь %.1f нога %.1f | рука: голова %.1f грудь %.1f | кисти %.1f %.1f | пол %.1f | приклад/рука %.1f%n", a[0], r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7], r[8]); } }
        float[] h = NpcPose.HOLD[i]; c += .10f * Math.abs(h[3] - want[3]) / 5 + .12f * Math.abs(h[4] - want[4]) / 5 + .05f * Math.abs(h[5] - want[5]) / 5; for (int k = 0; k < 3; k++) c += .06f * Math.abs(h[k] - want[k]);
        if (i == 12 || i == 13) { c += 9 * (Math.abs(h[3]) + Math.abs(h[4]) + Math.abs(h[5])); c += .5f * Math.max(0, Math.abs(h[1] + 1.8f) - 1.3f); }
        if (i == 12) { float[] s = NpcPose.STANCE; c += .03f * Math.max(0, s[0] - 14) + .5f * Math.max(0, s[2] - .9f) + .5f * Math.max(0, -s[2]) + .06f * Math.abs(s[3] + 5) + .15f * Math.max(0, Math.abs(s[4]) - 1.2f) + .15f * Math.max(0, Math.abs(s[5]) - .8f); }
        if (i == 12) c += 2 * Math.max(0, h[0] + 3.5f) + 2 * Math.max(0, h[2] + 5.5f); if (i == 14) c += 2 * Math.max(0, h[1] + 6) + .5f * Math.max(0, h[0] + 5); if (i == 9) c += 1.5f * Math.max(0, 5.5f - h[1]); if (i == 18) c += 2 * Math.max(0, h[1] + 4) + Math.max(0, h[0] + 7);
        return c;
    }
    public static void main(String[] a) throws Exception { System.setOut(new java.io.PrintStream(System.out, true, "UTF-8")); Random R = new Random(5);
        for (int i = 0; i < NpcPose.HOLD.length; i++) { if (a.length > 0 && !Arrays.asList(a).contains("" + i)) continue; float[] want = NpcPose.HOLD[i].clone(); float[] h = NpcPose.HOLD[i], st = NpcPose.STANCE; float best = cost(i, want, false), first = best; float[] top = h.clone(), ts = st.clone();
            for (int run = 0; run < 6; run++) { if (run > 0 && run < 4) { for (int k = 0; k < 6; k++) h[k] = want[k] + (float) R.nextGaussian() * (k < 3 ? 3 : i == 12 || i == 13 ? 0 : 25); } else { System.arraycopy(top, 0, h, 0, 6); System.arraycopy(ts, 0, st, 0, 6); } float cur = cost(i, want, false);
                for (int n = 0; n < 2500; n++) { float sc = (float) Math.pow(.05, n / 2500.0); float[] o = h.clone(), os = st.clone(); int k = R.nextInt(6); h[k] += (float) R.nextGaussian() * sc * (k < 3 ? 2 : i == 12 || i == 13 ? 0 : 18); if (R.nextInt(3) == 0) { k = R.nextInt(3); h[k] += (float) R.nextGaussian() * sc * 2; } if (i == 12 && R.nextInt(3) == 0) { int m = new int[]{0, 2, 3, 4, 5}[R.nextInt(5)]; st[m] += (float) R.nextGaussian() * sc * (m == 2 ? .5f : m > 3 ? .8f : 8); }
                    float c = cost(i, want, false); if (c <= cur) cur = c; else { System.arraycopy(o, 0, h, 0, 6); System.arraycopy(os, 0, st, 0, 6); } }
                if (cur < best) { best = cur; top = h.clone(); ts = st.clone(); } }
            System.arraycopy(top, 0, h, 0, 6); System.arraycopy(ts, 0, st, 0, 6); System.out.printf(Locale.ROOT, "%d: %.2f → %.2f  {%.1ff, %.1ff, %.1ff, %.0f, %.0f, %.0f}%s%n", i, first, best, h[0], h[1], h[2], h[3], h[4], h[5], i == 12 ? String.format(Locale.ROOT, "  STANCE %.0f %.0f %.1f %.0f %.2f %.2f", st[0], st[1], st[2], st[3], st[4], st[5]) : ""); cost(i, want, true); }
    }
}
