package ru.tvink.stalrefit.client;

import com.mojang.blaze3d.systems.RenderSystem;
import net.minecraft.client.Camera;
import net.minecraft.client.Minecraft;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.util.Mth;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.level.ClipContext;
import net.minecraft.world.phys.HitResult;
import net.minecraft.world.phys.Vec3;
import org.joml.Vector3f;
import org.lwjgl.opengl.GL11;
import org.lwjgl.opengl.GL13;
import org.lwjgl.opengl.GL20;
import org.lwjgl.opengl.GL30;
import org.lwjgl.system.MemoryUtil;
import ru.tvink.stalrefit.Lamp;

import java.nio.FloatBuffer;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Свет фонаря. Шейдеру мира (Embeddium) добавлен конус: он считается по точке и по грани, поэтому пятно круглое, с мягким краем, и двигается без рывков —
 * куски мира при этом не перестраиваются. Тень — грубая карта глубины луча (K×K отрезков до ближайшего блока раз в тик): за углом и за дверью темно.
 * Существам, вещам и частицам свет прибавляется к обычному (level). Со сборкой шейдеров мир рисует она — там конуса нет, остаются существа и вещи.
 */
public final class Spot {
    static final boolean DEBUG = Boolean.getBoolean("stalrefit.debug"); static final int N = 4, K = 24; static final float WIDE = 1.3f;
    static final class L {
        final int id; Lamp.Spec s; Vec3 pos, dir; float t;                              // кадр
        Vec3 o = Vec3.ZERO, f = new Vec3(0, 0, 1), r = new Vec3(1, 0, 0), u = new Vec3(0, 1, 0); final float[] raw = new float[K * K], far = new float[K * K]; boolean map; int slot;      // карта глубины — на прошлый тик
        L(int id) { this.id = id; }
    }
    static final Map<Integer, L> ALL = new HashMap<>(); static List<L> now = List.of(); private static int tex; private static boolean dirty;

    static Vec3 origin(AbstractClientPlayer p, float pt, Vec3 look) {
        Vec3 e = p.getEyePosition(pt); boolean self = p == Minecraft.getInstance().player && Minecraft.getInstance().options.getCameraType().isFirstPerson();
        Vec3 up = p.getUpVector(pt), right = look.cross(up); return e.add(look.scale(self ? .25 : .7)).add(right.scale(self ? .12 : .2)).add(up.scale(self ? -.12 : -.22));
    }
    /** раз в кадр: где фонари */
    static void frame(float pt) {
        Minecraft mc = Minecraft.getInstance(); ClientLevel w = mc.level; if (w == null || mc.player == null) { now = List.of(); ALL.clear(); return; }
        Vec3 cam = mc.gameRenderer.getMainCamera().getPosition(); List<L> on = new ArrayList<>();
        for (AbstractClientPlayer p : w.players()) {
            if (p.isSpectator() || p.isDeadOrDying() || p.isSleeping()) continue; ItemStack g = p.getMainHandItem(); if (g.isEmpty() || !Lamp.lit(g)) continue; double d = p.distanceToSqr(cam); if (d > 96 * 96) continue;
            L l = ALL.computeIfAbsent(p.getId(), L::new); l.s = Lamp.light(g); Vec3 v = p.getViewVector(pt); l.dir = v; l.pos = origin(p, pt, v); l.t = (float) d; on.add(l);
        }
        if (on.size() > 1) { on.sort(Comparator.comparingDouble(a -> a.t)); if (on.size() > N) on = new ArrayList<>(on.subList(0, N)); }
        for (int i = 0; i < on.size(); i++) if (on.get(i).slot != i) { on.get(i).slot = i; dirty = true; } now = on; if (on.isEmpty() && !ALL.isEmpty()) ALL.clear();
    }
    /** раз в тик: на что натыкаются отрезки луча */
    static void tick() {
        Minecraft mc = Minecraft.getInstance(); ClientLevel w = mc.level; if (w == null || now.isEmpty()) return;
        long t0 = DEBUG ? System.nanoTime() : 0;
        for (L l : now) {
            if (l.slot > 0 && (w.getGameTime() + l.slot & 1) == 0) continue; Entity e = w.getEntity(l.id); if (e == null) continue;
            Vec3 f = l.dir, r = Math.abs(f.y) > .99 ? new Vec3(1, 0, 0) : f.cross(new Vec3(0, 1, 0)).normalize(), u = r.cross(f); double t = Math.tan(Math.toRadians(l.s.outer())) * WIDE; float R = l.s.range(); Vec3 o = l.pos;
            for (int y = 0; y < K; y++) for (int x = 0; x < K; x++) {
                double a = ((x + .5) / K * 2 - 1) * t, b = ((y + .5) / K * 2 - 1) * t; Vec3 d = f.add(r.scale(a)).add(u.scale(b)).normalize();
                HitResult h = w.clip(new ClipContext(o, o.add(d.scale(R)), ClipContext.Block.VISUAL, ClipContext.Fluid.NONE, e)); l.raw[y * K + x] = h.getType() == HitResult.Type.MISS ? R + 4 : (float) h.getLocation().distanceTo(o);
            }
            for (int y = 0; y < K; y++) for (int x = 0; x < K; x++) { float m = 0; for (int j = -1; j < 2; j++) for (int i = -1; i < 2; i++) m = Math.max(m, l.raw[Mth.clamp(y + j, 0, K - 1) * K + Mth.clamp(x + i, 0, K - 1)]); l.far[y * K + x] = m; }
            l.o = o; l.f = f; l.r = r; l.u = u; l.map = true; dirty = true;
        }
        if (DEBUG && w.getGameTime() % 100 == 0) System.out.println("[stalrefit] lamp map ms " + (System.nanoTime() - t0) / 1e6);
    }
    private static float shade(L l, Vec3 p) {
        if (!l.map) return 1; Vec3 m = p.subtract(l.o); double z = m.dot(l.f); if (z < .05) return 1; double t = Math.tan(Math.toRadians(l.s.outer())) * WIDE * z; int x = (int) ((m.dot(l.r) / t * .5 + .5) * K), y = (int) ((m.dot(l.u) / t * .5 + .5) * K);
        if (x < 0 || y < 0 || x >= K || y >= K) return 1; return m.length() > l.far[y * K + x] + .8 ? 0 : 1;
    }
    /** сколько света в точке (0…1); своё пятно для мира считает шейдер так же */
    static float at(Vec3 p, int skip) {
        float b = 0; for (L l : now) { if (l.id == skip) continue; Vec3 d = p.subtract(l.pos); double n = d.length(); if (n > l.s.range()) continue; double c = n < .6 ? 1 : d.dot(l.dir) / n, co = Math.cos(Math.toRadians(l.s.outer() + 25 / Math.max(1, n))), ci = Math.cos(Math.toRadians(l.s.inner())); if (c <= co) continue;
            float k = (float) Mth.clamp((c - co) / (ci - co), 0, 1); k = k * k * (3 - 2 * k); b = Math.max(b, k * l.s.power() * .5f * fall((float) n, l.s.range()) * shade(l, p)); } return Math.min(1, b);
    }
    static float fall(float d, float r) { float e = 1 - d / r; return 1f / (1 + d * d / (r * r * .11f)) * Math.min(1, e * 3); }
    /** руки и пушка самого стрелка: отсвет от того, на что он светит */
    private static float bounce(int id) { for (L l : now) if (l.id == id && l.map) { float d = l.raw[K / 2 * K + K / 2]; return .10f + .32f * Math.max(0, 1 - d / 12); } return 0; }
    public static int light(int packed, Vec3 p, int skip) { if (now.isEmpty()) return packed; int b = Math.round(Math.max(at(p, skip), bounce(skip)) * 15 * 16); return b > (packed & 0xFFFF) ? packed & 0xFFFF0000 | Math.min(240, b) : packed; }

    // ---------- шейдер мира ----------
    /** добавить конус в шейдер Embeddium; не узнали текст — оставить как есть */
    public static String patch(String path, String s) {
        try {
            if (path.endsWith("block_layer_opaque.vsh")) {
                String a = "v_Color = _vert_color *"; if (!s.contains(a) || !s.contains("out vec4 v_Color;") || !s.contains("vec4(position, 1.0)")) return s;
                return s.replace("out vec4 v_Color;", "out vec4 v_Color;\nout vec4 v_StalRaw;\nout vec3 v_StalPos;").replace(a, "v_StalRaw = _vert_color; v_StalPos = position;\n    " + a);
            }
            if (path.endsWith("block_layer_opaque.fsh")) {
                String a = "#ifdef USE_VANILLA_COLOR_FORMAT", z = "fragColor = _linearFog("; if (!s.contains(a) || !s.contains(z) || !s.contains("in vec4 v_Color;")) return s;
                return s.replace("in vec4 v_Color;", "in vec4 v_StalRaw;\nin vec3 v_StalPos;\nin vec4 v_Color;").replace("void main() {", FRAG + "\nvoid main() {").replaceFirst(a, "vec3 stalBase = diffuseColor.rgb * v_StalRaw.rgb;\n" + a).replace(z, "#ifndef USE_VANILLA_COLOR_FORMAT\n    stalBase *= v_StalRaw.a;\n#endif\n    if (st_N > 0) diffuseColor.rgb += stalBase * stal_spot(v_StalPos);\n    " + z);
            }
        } catch (Throwable ignored) {} return s;
    }
    static final String FRAG = """
        uniform int st_N;
        uniform vec4 st_P[4];   // место (от камеры), дальность
        uniform vec4 st_D[4];   // куда, косинус края
        uniform vec4 st_C[4];   // цвет, косинус яркого пятна
        uniform vec4 st_O[4];   // карта глубины: откуда, ширина
        uniform vec3 st_F[4];
        uniform vec3 st_R[4];
        uniform vec3 st_U[4];
        uniform sampler2D st_Map;
        vec3 stal_spot(vec3 p) {
            vec3 sum = vec3(0.0), n = cross(dFdx(p), dFdy(p)); float nl = length(n); n = nl > 1e-9 ? n / nl : vec3(0.0, 1.0, 0.0);
            for (int i = 0; i < 4; i++) {
                if (i >= st_N) break;
                vec3 d = p - st_P[i].xyz; float l = length(d), r = st_P[i].w; if (l > r) continue;
                vec3 q = d / max(l, 1e-3); sum += st_C[i].rgb * 0.014 / (1.0 + l * l * 0.03);                                                    // отсвет от стен
                float c = dot(q, st_D[i].xyz), co = st_D[i].w, ci = st_C[i].w; if (c < co) continue;
                float k = clamp((c - co) / (ci - co), 0.0, 1.0), hot = smoothstep(ci - (1.0 - ci) * 1.2, 1.0, c); k = pow(k, 1.3) * 0.55 + hot * 0.60;
                k *= 1.0 + 0.035 * sin(acos(clamp(c, -1.0, 1.0)) * 70.0) * (1.0 - hot);                       // отражатель: слабые кольца
                k *= 1.0 / (1.0 + l * l / (r * r * 0.11)) * min(1.0, (1.0 - l / r) * 3.0) * (0.50 + 0.50 * abs(dot(n, q)));
                if (st_O[i].w > 0.0) {
                    vec3 m = p - st_O[i].xyz; float z = dot(m, st_F[i]); vec2 t = vec2(dot(m, st_R[i]), dot(m, st_U[i])) / max(z * st_O[i].w, 1e-4) * 0.5 + 0.5;
                    if (z > 0.05 && t.x > 0.0 && t.y > 0.0 && t.x < 1.0 && t.y < 1.0) { t = clamp(t, vec2(0.5 / 24.0), vec2(23.5 / 24.0)); float f = texture(st_Map, vec2((t.x + float(i)) * 0.25, t.y)).r; k *= 1.0 - smoothstep(f + 0.25, f + 0.9, length(m)); }
                }
                sum += st_C[i].rgb * k;
            }
            return 1.25 * (1.0 - exp(-sum / 1.25));                                                        // вблизи не выжигает
        }
        """;
    private static final Map<Integer, int[]> LOC = new HashMap<>(); private static final String[] NAMES = {"st_N", "st_P", "st_D", "st_C", "st_O", "st_F", "st_R", "st_U", "st_Map"}; private static final float[] v4 = new float[16], v3 = new float[12];
    private static void u4(int loc, java.util.function.BiConsumer<L, float[]> f) { float[] q = new float[4]; for (int i = 0; i < now.size() && i < N; i++) { f.accept(now.get(i), q); System.arraycopy(q, 0, v4, i * 4, 4); } GL20.glUniform4fv(loc, v4); }
    private static void u3(int loc, java.util.function.Function<L, Vec3> f) { for (int i = 0; i < now.size() && i < N; i++) { Vec3 v = f.apply(now.get(i)); v3[i * 3] = (float) v.x; v3[i * 3 + 1] = (float) v.y; v3[i * 3 + 2] = (float) v.z; } GL20.glUniform3fv(loc, v3); }
    private static void put(float[] q, Vec3 v, float w) { q[0] = (float) v.x; q[1] = (float) v.y; q[2] = (float) v.z; q[3] = w; }
    /** программа мира только что включена: передать фонари */
    public static void upload() {
        int prog = GL11.glGetInteger(GL20.GL_CURRENT_PROGRAM); if (prog == 0) return; int[] c = LOC.computeIfAbsent(prog, k -> { int[] a = new int[NAMES.length]; for (int i = 0; i < a.length; i++) a[i] = GL20.glGetUniformLocation(k, NAMES[i]); return a; }); if (c[0] < 0) return;
        GL20.glUniform1i(c[0], Math.min(N, now.size())); if (now.isEmpty()) return; Vec3 cam = Minecraft.getInstance().gameRenderer.getMainCamera().getPosition();
        u4(c[1], (l, q) -> put(q, l.pos.subtract(cam), l.s.range())); u4(c[2], (l, q) -> put(q, l.dir, (float) Math.cos(Math.toRadians(l.s.outer())))); u4(c[3], (l, q) -> { q[0] = l.s.r() * l.s.power(); q[1] = l.s.g() * l.s.power(); q[2] = l.s.b() * l.s.power(); q[3] = (float) Math.cos(Math.toRadians(l.s.inner())); });
        u4(c[4], (l, q) -> put(q, l.o.subtract(cam), l.map ? (float) Math.tan(Math.toRadians(l.s.outer())) * WIDE : 0)); u3(c[5], l -> l.f); u3(c[6], l -> l.r); u3(c[7], l -> l.u);
        int act = GL11.glGetInteger(GL13.GL_ACTIVE_TEXTURE); GL13.glActiveTexture(GL13.GL_TEXTURE0 + 13);
        if (tex == 0) { tex = GL11.glGenTextures(); GL11.glBindTexture(3553, tex); GL11.glTexParameteri(3553, 10241, 9729); GL11.glTexParameteri(3553, 10240, 9729); GL11.glTexParameteri(3553, 10242, 33071); GL11.glTexParameteri(3553, 10243, 33071); store(); GL11.glTexImage2D(3553, 0, GL30.GL_R32F, K * N, K, 0, GL11.GL_RED, GL11.GL_FLOAT, (FloatBuffer) null); dirty = true; } else GL11.glBindTexture(3553, tex);
        if (dirty) { dirty = false; store(); FloatBuffer b = MemoryUtil.memAllocFloat(K * K); for (L l : now) if (l.map) { b.clear(); b.put(l.far).flip(); GL11.glTexSubImage2D(3553, 0, l.slot * K, 0, K, K, GL11.GL_RED, GL11.GL_FLOAT, b); } MemoryUtil.memFree(b); }
        GL20.glUniform1i(c[8], 13); GL13.glActiveTexture(act);
    }
    /** игра оставляет свои отступы строк — для своей картинки ставим обычные */
    private static void store() { RenderSystem.pixelStore(3317, 4); RenderSystem.pixelStore(3314, 0); RenderSystem.pixelStore(3315, 0); RenderSystem.pixelStore(3316, 0); org.lwjgl.opengl.GL15.glBindBuffer(35052, 0); }
    /** программы пересозданы (перезагрузка ресурсов) */
    public static void forget() { LOC.clear(); }
}
