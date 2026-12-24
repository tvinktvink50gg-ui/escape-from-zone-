import org.joml.*;
import ru.tvink.stalnpc.ai.client.NpcPose;
import javax.imageio.ImageIO;
import java.awt.*;
import java.awt.image.BufferedImage;
import java.io.*;
import java.nio.file.*;
import java.util.*;
import java.util.List;
import java.util.function.Consumer;
import java.lang.Math;

/** Картинка поз НПС без игры: java Preview <body.bin> <skin.png> <папка с *.quads> <выход.png> [набор]. Рисует тем же NpcPose, что и мод. */
public class Preview {
    static List<Object[]> CH = new ArrayList<>(); static BufferedImage SKIN;
    static final int W = 300, H = 330; static float SC = 8.6f;
    static float[] zb; static int[] px;
    public static void main(String[] a) throws Exception {
        try (DataInputStream in = new DataInputStream(new BufferedInputStream(new FileInputStream(a[0])))) {
            in.readInt(); int n = in.readInt();
            for (int i = 0; i < n; i++) { int b = in.readByte(), k = in.readByte(), c = in.readInt(); float[] v = new float[c * 8]; for (int j = 0; j < v.length; j++) v[j] = in.readFloat(); if (b >= 2) v = NpcPose.split(b, v); CH.add(new Object[]{b, k, v}); }
        }
        SKIN = ImageIO.read(new File(a[1]));
        Map<String, float[]> guns = new HashMap<>();
        for (File f : new File(a[2]).listFiles()) if (f.getName().endsWith(".quads")) { StringTokenizer t = new StringTokenizer(Files.readString(f.toPath())); float[] q = new float[t.countTokens()]; for (int i = 0; i < q.length; i++) q[i] = Float.parseFloat(t.nextToken()); guns.put(f.getName().replace(".quads", ""), q); }
        String set = a.length > 4 ? a[4] : "poses";
        List<Object[]> L = new ArrayList<>();
        if (set.equals("poses")) {
            add(L, "патруль, стоит", "ak47", p -> { p.state = 0; }, 0, 1);
            add(L, "патруль, идёт", "ak47", p -> { p.state = 0; p.speed = 0.095f; }, 0, 1.05f);
            add(L, "настороже", "ak47", p -> { p.state = 1; p.speed = 0.09f; }, 0, 1.2f);
            add(L, "бежит", "ak47", p -> { p.state = 1; p.speed = 0.27f; }, 0, 1.07f);
            add(L, "бежит пригнувшись", "ak47", p -> { p.state = 1; p.speed = 0.25f; p.flags = 2; }, 0, 1.2f);
            add(L, "целится", "ak47", p -> { p.state = 2; }, 0, 1);
            add(L, "целится, шаг", "ak47", p -> { p.state = 2; p.speed = 0.07f; p.moveYaw = 1.2f; }, 0, 1.1f);
            add(L, "огонь на бегу", "ak47", p -> { p.state = 2; p.flags = 2; p.speed = 0.2f; p.moveYaw = 1.1f; }, 0, 1.15f);
            add(L, "огонь гуськом", "ak47", p -> { p.state = 2; p.crouch = true; p.speed = 0.125f; p.moveYaw = 1.2f; }, 0, 1.1f);
            add(L, "на колене", "ak47", p -> { p.state = 2; p.crouch = true; }, 0, 1);
            add(L, "за укрытием", "ak47", p -> { p.state = 1; p.crouch = true; }, 0, 1);
            add(L, "пригнувшись идёт", "ak47", p -> { p.state = 1; p.crouch = true; p.speed = 0.08f; }, 0, 1.1f);
            add(L, "выглянул влево", "ak47", p -> { p.state = 2; p.flags = 4; }, 0, 1);
            add(L, "выглянул вправо", "ak47", p -> { p.state = 2; p.flags = 8; }, 0, 1);
            add(L, "не глядя", "ak47", p -> { p.state = 2; p.flags = 16; }, 0, 1);
            add(L, "перезарядка", "ak47", p -> { p.state = 3; }, 0, 0.55f);
            add(L, "перевязка", "ak47", p -> { p.state = 4; p.crouch = true; }, 0, 1);
            add(L, "сдаётся", "ak47", p -> { p.state = 5; }, 0, 1);
            add(L, "у костра", "ak47", p -> { p.state = 6; }, 0, 1.5f);
            add(L, "замах гранатой", "ak47", p -> { p.state = 8; }, 0, 0.38f);
            add(L, "бросок", "ak47", p -> { p.state = 8; }, 0, 0.56f);
            add(L, "пистолет, целится", "glock_17", p -> { p.state = 2; p.pistol = true; }, 0, 1);
            add(L, "пистолет, патруль", "glock_17", p -> { p.state = 0; p.pistol = true; p.speed = .09f; }, 0, 1);
            add(L, "длинное, патруль", "ak47", p -> { p.state = 0; p.longGun = true; p.support = 9; }, 0, 1);
            add(L, "без оружия, идёт", null, p -> { p.speed = 0.09f; }, 0, 1.05f);
            add(L, "без оружия, бежит", null, p -> { p.speed = 0.27f; }, 0, 1.05f);
            add(L, "ПП, вверх", "hk_mp5a5", p -> { p.state = 2; p.headPitch = -0.5f; p.headYaw = 0.5f; p.support = 6; }, 0, 1);
        } else if (set.equals("fire")) {
            add(L, "настороже", "ak47", p -> { p.state = 1; }, 0, 1);
            add(L, "целится", "ak47", p -> { p.state = 2; }, 0, 1);
            add(L, "огонь на шаге", "ak47", p -> { p.state = 2; p.speed = 0.1f; }, 0, 1.1f);
            add(L, "на колене", "ak47", p -> { p.state = 2; p.crouch = true; }, 0, 1);
            add(L, "выглянул влево", "ak47", p -> { p.state = 2; p.flags = 4; }, 0, 1);
            add(L, "выглянул вправо", "ak47", p -> { p.state = 2; p.flags = 8; }, 0, 1);
            add(L, "СВД", "svd", p -> { p.state = 2; p.longGun = true; p.support = 9; }, 0, 1);
            add(L, "MP5", "hk_mp5a5", p -> { p.state = 2; p.support = 6; }, 0, 1);
            add(L, "пистолет", "glock_17", p -> { p.state = 2; p.pistol = true; }, 0, 1);
            add(L, "не глядя", "ak47", p -> { p.state = 2; p.flags = 16; }, 0, 1);
        } else if (set.equals("idle")) {
            String[] nm = { "", "осмотр оружия", "маска", "лямка", "шея", "часы", "греет руки", "дремлет", "ест" };
            for (int i = 1; i <= 8; i++) { int k = i; add(L, nm[i], "ak47", p -> { p.state = k > 5 ? 6 : 0; p.force = k; }, 0, k == 8 ? 1.15f : 1.6f); }
            add(L, "обыск", "ak47", p -> { p.state = 9; p.crouch = true; }, 0, 1.3f);
            add(L, "привал", "ak47", p -> { p.state = 1; p.flags = 64; p.crouch = true; }, 0, 1.3f);
            add(L, "убит 0,2 с", "ak47", p -> { p.state = 2; p.dead = 0.2f; }, 0, 0.6f);
            add(L, "убит 0,9 с", "ak47", p -> { p.dead = 0.9f; }, 0, 0.6f);
            add(L, "разгон", "ak47", p -> { p.state = 1; p.speed = 0.27f; }, 0, 0.18f);
            add(L, "переступает", "ak47", p -> { p.state = 0; p.turn = 0.05f; }, 0, 0.45f);
        } else for (int i = 0; i < 16; i++) { int k = i; boolean r = i >= 8; add(L, (r ? "бег " : "шаг ") + (i % 8), "ak47", p -> { p.state = r ? 1 : 0; p.speed = r ? 0.27f : 0.095f; }, 0, 1 + (i % 8) * (r ? 3f / 5.4f : 1.35f / 1.9f) / 8); }
        int cols = 6, rows = (L.size() + cols - 1) / cols, vw = W * 2;
        cols = 4; rows = (L.size() + cols - 1) / cols;
        BufferedImage out = new BufferedImage(cols * vw, rows * H, BufferedImage.TYPE_INT_RGB);
        for (int i = 0; i < L.size(); i++) {
            Object[] o = L.get(i);
            NpcPose p = new NpcPose(); p.gun = o[1] != null; @SuppressWarnings("unchecked") Consumer<NpcPose> c = (Consumer<NpcPose>) o[2];
            int st; c.accept(p); st = p.state;
            float tu = p.turn; if (p.speed > 0 && (float) o[3] < 0.3f) { float sp = p.speed; p.speed = 0; p.update(1 / 60f); p.speed = sp; }
            for (float t = 0; t < (float) o[3]; t += 1 / 60f) { p.turn = tu; p.update(1 / 60f); }
            for (int v = 0; v < 2; v++) {
                BufferedImage im = draw(p, o[1] == null ? null : guns.get(o[1]), v == 0 ? (set.equals("fire") ? 12 : 35) : 90);
                Graphics2D g = out.createGraphics(); g.drawImage(im, (i % cols) * vw + v * W, (i / cols) * H, null);
                g.setColor(Color.BLACK); g.setFont(new Font("SansSerif", 1, 17)); if (v == 0) g.drawString((String) o[0], (i % cols) * vw + 8, (i / cols) * H + 20); g.dispose();
            }
        }
        ImageIO.write(out, "png", new File(a[3]));
    }
    static void add(List<Object[]> l, String n, String gun, Consumer<NpcPose> c, int x, float t) { l.add(new Object[]{n, gun, c, t}); }

    static BufferedImage draw(NpcPose p, float[] gun, float yaw) {
        BufferedImage im = new BufferedImage(W, H, BufferedImage.TYPE_INT_RGB); px = new int[W * H]; Arrays.fill(px, 0xC9D2DA); zb = new float[W * H]; Arrays.fill(zb, 1e9f);
        Matrix4f V = new Matrix4f().translate(W / 2f, H * 0.33f, 0).scale(SC).rotateX((float) Math.toRadians(-8)).rotateY((float) Math.toRadians(yaw));
        float[] fl = {-14, 24.05f, -14, 14, 24.05f, -14, 14, 24.05f, 14, -14, 24.05f, 14}; quad(V, fl, null, 0xA3ACB4, 0);
        for (int pass = 0; pass < 2; pass++) for (Object[] c : CH) {
            int b = (int) c[0], k = (int) c[1]; if ((k == 3) != (pass == 1)) continue;
            Matrix4f M = new Matrix4f(V).mul(p.matrix(b)); float[] v = (float[]) c[2]; float[] q = new float[12], uv = new float[8], t = new float[6];
            for (int i = 0; i < v.length; i += 32) {
                for (int j = 0; j < 4; j++) {
                    for (int x = 0; x < 3; x++) { t[x] = v[i + j * 8 + x] * 16; t[x + 3] = v[i + j * 8 + 3 + x]; }
                    if (b >= 2) NpcPose.bendPoint(b, p.bend[b], t, 0);
                    System.arraycopy(t, 0, q, j * 3, 3); uv[j * 2] = v[i + j * 8 + 6]; uv[j * 2 + 1] = v[i + j * 8 + 7];
                }
                quad(M, q, uv, 0, 0);
            }
        }
        if (gun != null) { Matrix4f M = new Matrix4f(V).mul(p.gunM); float[] q = new float[12]; for (int i = 0; i + 12 <= gun.length; i += 12) { System.arraycopy(gun, i, q, 0, 12); quad(M, q, null, 0x3A3C40, 0); } }
        im.setRGB(0, 0, W, H, px, 0, W); return im;
    }
    static void quad(Matrix4f M, float[] q, float[] uv, int col, int z) {
        Vector3f[] s = new Vector3f[4]; for (int i = 0; i < 4; i++) s[i] = M.transformPosition(new Vector3f(q[i * 3], q[i * 3 + 1], q[i * 3 + 2]));
        Vector3f n = new Vector3f(s[1]).sub(s[0]).cross(new Vector3f(s[2]).sub(s[0])); if (n.length() < 1e-6) n = new Vector3f(s[2]).sub(s[0]).cross(new Vector3f(s[3]).sub(s[0])); n.normalize(); if (n.z > 0) n.negate();
        float lt = 0.55f + 0.45f * Math.max(0, n.dot(new Vector3f(-0.35f, -0.75f, -0.56f).normalize()));
        tri(s[0], s[1], s[2], uv, 0, 1, 2, col, lt); tri(s[0], s[2], s[3], uv, 0, 2, 3, col, lt);
    }
    static void tri(Vector3f a, Vector3f b, Vector3f c, float[] uv, int i, int j, int k, int col, float lt) {
        float d = (b.y - c.y) * (a.x - c.x) + (c.x - b.x) * (a.y - c.y); if (Math.abs(d) < 1e-5) return;
        int x0 = (int) Math.max(0, Math.min(a.x, Math.min(b.x, c.x))), x1 = (int) Math.min(W - 1, Math.max(a.x, Math.max(b.x, c.x)) + 1), y0 = (int) Math.max(0, Math.min(a.y, Math.min(b.y, c.y))), y1 = (int) Math.min(H - 1, Math.max(a.y, Math.max(b.y, c.y)) + 1);
        for (int y = y0; y <= y1; y++) for (int x = x0; x <= x1; x++) {
            float u = ((b.y - c.y) * (x - c.x) + (c.x - b.x) * (y - c.y)) / d, v = ((c.y - a.y) * (x - c.x) + (a.x - c.x) * (y - c.y)) / d, w = 1 - u - v;
            if (u < -1e-3 || v < -1e-3 || w < -1e-3) continue;
            float zz = u * a.z + v * b.z + w * c.z; int o = y * W + x; if (zz >= zb[o]) continue;
            int co = col;
            if (uv != null) { int tx = (int) ((u * uv[i * 2] + v * uv[j * 2] + w * uv[k * 2]) * SKIN.getWidth()), ty = (int) ((u * uv[i * 2 + 1] + v * uv[j * 2 + 1] + w * uv[k * 2 + 1]) * SKIN.getHeight()); co = SKIN.getRGB(Math.min(SKIN.getWidth() - 1, Math.max(0, tx)), Math.min(SKIN.getHeight() - 1, Math.max(0, ty))); if ((co >>> 24) < 30) continue; }
            zb[o] = zz; px[o] = ((int) ((co >> 16 & 255) * lt) << 16) | ((int) ((co >> 8 & 255) * lt) << 8) | (int) ((co & 255) * lt);
        }
    }
}
