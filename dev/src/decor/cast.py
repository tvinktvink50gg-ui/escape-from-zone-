"""Слепок персонажа: тот же человек, что в игре (stalface + stalarmor), в нужной позе → треугольники с цветом. Из него people.py делает трупы и статуи.
Берёт npc/preview/Stage.java (поза NpcPose, одежда, броня, лицо) и вместо картинки пишет треугольники. cast(сцена) → P (k,3,3) в метрах мастерской, N, цвет в каждой точке картинки через sample().
Ключи сцены — как у Stage; ещё свои позы: root=x,y,z,rx,ry,rz (шея; точки модели, градусы), arm0/arm1/leg0/leg1=rx,ry,rz,сгиб, head=rx,ry,rz."""
import os, re, subprocess, struct, numpy as np, cv2, hashlib
H = os.path.dirname(os.path.abspath(__file__)); SRC = os.path.join(H, '..'); W = '/tmp/cast_cls'; K = .9375 * 1.05 / 16 / 1.12
LIB = os.environ.get('LIB', '/home/claude/srv/libs')
HOOK = '''
    static ArrayList<float[]> OUT_ = new ArrayList<>(); static List<String> NAMES = new ArrayList<>(); static IdentityHashMap<Object, Integer> ID = new IdentityHashMap<>(); static boolean FREE;
    static void tri(Vector3f[] p, float[] uv, Vector3f[] n, Tex t, int col, float r, float g, float b, boolean soft) { if (t == null) return; float[] o = new float[28]; o[0] = ID.get(t); o[1] = r; o[2] = g; o[3] = b; for (int i = 0; i < 3; i++) { o[4 + i * 8] = p[i].x; o[5 + i * 8] = p[i].y; o[6 + i * 8] = p[i].z; o[7 + i * 8] = n[i].x; o[8 + i * 8] = n[i].y; o[9 + i * 8] = n[i].z; o[10 + i * 8] = uv[i * 2]; o[11 + i * 8] = uv[i * 2 + 1]; } OUT_.add(o); }
    static float[] nums(String s) { String[] q = s.split(","); float[] r = new float[q.length]; for (int i = 0; i < r.length; i++) r[i] = Float.parseFloat(q[i]); return r; }
    static Matrix4f rot(Matrix4f m, float[] a, int o) { return m.rotateY((float) Math.toRadians(a[o + 1])).rotateX((float) Math.toRadians(a[o])).rotateZ((float) Math.toRadians(a[o + 2])); }
    static void over(Map<String, String> a) {
        if (!a.containsKey("root")) return; FREE = true; float[] r = nums(a.get("root")); Matrix4f B = rot(new Matrix4f().translate(r[0], r[1], r[2]), r, 3); M[1] = B; PELV = a.containsKey("hips") ? rot(new Matrix4f(B).translate(0, 11.2f, 0), nums(a.get("hips")), 0).translate(0, -11.2f, 0) : B; M[0] = rot(new Matrix4f(B), a.containsKey("head") ? nums(a.get("head")) : new float[3], 0);
        for (int i = 0; i < 2; i++) { float s = i == 0 ? -1 : 1; float[] q = nums(a.getOrDefault("arm" + i, "0,0,0,8")); M[2 + i] = rot(new Matrix4f(B).translate(s * 4.9f, 1.7f, 0), q, 0); bend[i == 0 ? 2 : 3] = 0; bend[2 + i] = (float) Math.toRadians(q[3]); q = nums(a.getOrDefault("leg" + i, "0,0,0,3")); M[4 + i] = rot(new Matrix4f(PELV).translate(s * 1.95f, 11.2f, 0), q, 0); bend[4 + i] = (float) Math.toRadians(q[3]); for (int k : new int[]{13, 15, 35, 37}) bend[k + i] = 0; if (q.length > 4) bend[13 + i] = (float) Math.toRadians(q[4]); }
    }
'''
def _build():
    j = open(f'{SRC}/npc/preview/Stage.java').read(); s = j.replace('public class Stage', 'public class Cast')
    i = s.index('    static void tri(Vector3f[] p'); k = s.index('    static int cl(float v)'); s = s[:i] + HOOK + s[k:]
    a = 'return new Tex(w, h, q); }); }'; assert a in s; s = s.replace(a, 'Tex z_ = new Tex(w, h, q); ID.put(z_, NAMES.size()); NAMES.add(f); return z_; }); }')
    a = 'boolean fine = f(a, "hands", 1) > 0'; assert a in s; s = s.replace(a, 'over(a); boolean fine = f(a, "hands", 1) > 0')
    i = s.index('        V = new Matrix4f()'); s = s[:i] + '        V = new Matrix4f();' + s[s.index('\n', s.index('for (int i = -3; i < 3; i++)', i)):]
    a = 'if (s == 1) d1.x = -d1.x;'; assert a in s; s = s.replace(a, a + ' if (FREE) d1 = new Vector3f(d0);')
    i = s.index('int n = (int) f(a, "n", 1); float cyc'); s = s[:i] + '''OUT_.clear(); FREE = false; draw(pose(a, 0), a, 0); try (var d = new DataOutputStream(new BufferedOutputStream(new FileOutputStream(s[3] + "/" + h[0].trim() + ".soup")))) { d.writeInt(OUT_.size()); for (float[] o : OUT_) for (float z : o) d.writeFloat(z); }
        }
        Files.write(Path.of(s[3], "names.txt"), NAMES);
    }
}
'''
    os.makedirs(W, exist_ok=True); open(W + '/Cast.java', 'w').write(s); h = hashlib.md5(s.encode()).hexdigest(); env = dict(os.environ, JAVA_TOOL_OPTIONS='', _JAVA_OPTIONS='')
    cp = subprocess.getoutput(f"find -L {LIB} -name 'joml-1.10.5.jar' -o -name 'gson-2.10*.jar'").split(); cp = ':'.join(q for q in cp if q.endswith('.jar'))
    if not os.path.exists(f'{W}/{h}'):
        A = [f'{SRC}/npc/src/ru/tvink/stalnpc/ai/client/{n}.java' for n in ('NpcPose', 'Man', 'Holds', 'GunShape')] + [f'{SRC}/face/src/ru/tvink/stalface/client/Snood.java', W + '/Cast.java']; r = subprocess.run(['javac', '-nowarn', '-encoding', 'UTF-8', '-cp', cp, '-d', W, *A], capture_output=True, text=True, env=env); assert r.returncode == 0, r.stderr[-2500:]; open(f'{W}/{h}', 'w').close()
    return cp, env
TX = {}
def tex(f):
    if f not in TX: TX[f] = cv2.cvtColor(cv2.imread(f, cv2.IMREAD_UNCHANGED if f.endswith('.png') else cv2.IMREAD_COLOR), cv2.COLOR_BGRA2RGBA if f.endswith('.png') and cv2.imread(f, cv2.IMREAD_UNCHANGED).shape[2] == 4 else cv2.COLOR_BGR2RGB).astype(np.float32) / 255
    return TX[f]
def cast(scenes):
    """{имя: 'ключ=значение …'} → {имя: dict(P, N, UV, T, C)}"""
    cp, env = _build(); d = '/tmp/cast_out'; os.makedirs(d, exist_ok=True); open(d + '/s.txt', 'w').write('\n'.join(f'{k} ; {v}' for k, v in scenes.items())); r = subprocess.run(['java', '-Xmx1500m', '-Djava.awt.headless=true', '-cp', f'{cp}:{W}:{SRC}/npc/res', 'Cast', SRC, '/tmp', d + '/s.txt', d], capture_output=True, text=True, env=env); assert r.returncode == 0, r.stderr[-2500:]
    nm = open(d + '/names.txt').read().split('\n'); R_ = {}
    for k in scenes:
        b = open(f'{d}/{k}.soup', 'rb').read(); n = struct.unpack('>i', b[:4])[0]; a = np.frombuffer(b[4:], '>f4').reshape(n, 28).astype(float); q = a[:, 4:].reshape(n, 3, 8); m = lambda v: np.stack([v[..., 0], v[..., 2], -v[..., 1]], -1); P = m(q[..., :3] - [0, 24, 0]) * K; N = m(q[..., 3:6]); N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
        f = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); ok = np.linalg.norm(f, axis=1) > 1e-10; P, N, a, q, f = P[ok], N[ok], a[ok], q[ok], f[ok]; fl = (f * N.mean(1)).sum(1) < 0; P[fl] = P[fl][:, ::-1]; N[fl] = N[fl][:, ::-1]; U = q[..., 6:].copy(); U[fl] = U[fl][:, ::-1]; R_[k] = dict(P=P, N=N, U=U, T=a[:, 0].astype(int), C=a[:, 1:4], names=nm)
    return R_
def sample(s, n=500000, seed=1):
    """облако точек с цветом по поверхности слепка (прозрачное выброшено)"""
    r = np.random.default_rng(seed); ar = np.linalg.norm(np.cross(s['P'][:, 1] - s['P'][:, 0], s['P'][:, 2] - s['P'][:, 0]), axis=1); i = r.choice(len(ar), n, p=ar / ar.sum()); u, v = r.random(n), r.random(n); z = u + v > 1; u[z], v[z] = 1 - u[z], 1 - v[z]; w = np.stack([1 - u - v, u, v], 1); P = (s['P'][i] * w[..., None]).sum(1); N = (s['N'][i] * w[..., None]).sum(1); U = (s['U'][i] * w[..., None]).sum(1) % 1.; C = np.ones((n, 4), np.float32)
    for t in np.unique(s['T'][i]): k = s['T'][i] == t; im = tex(s['names'][t]); h, w_ = im.shape[:2]; c = im[np.minimum((U[k, 1] * h).astype(int), h - 1), np.minimum((U[k, 0] * w_).astype(int), w_ - 1)]; C[k, :c.shape[1]] = c
    C[:, :3] *= s['C'][i]; k = C[:, 3] > .45; return P[k], N[k], np.clip(C[k, :3], 0, 1).astype(np.float32), s['T'][i][k]
if __name__ == '__main__':
    import sys; r = cast({'a': 'wear=olive face=3 die=1 seed=2', 'b': 'wear=worker helmet=miner_orange root=0,0,0,0,0,0 arm0=-160,0,10,20 arm1=-40,0,0,90'}); [print(k, v['P'].shape, v['P'].reshape(-1, 3).min(0).round(2), v['P'].reshape(-1, 3).max(0).round(2)) for k, v in r.items()]; print(len(r['a']['names']))
