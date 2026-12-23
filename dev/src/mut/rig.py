"""glb из Meshy → выпрямить, упростить (3 уровня), скелет, веса (Blender: прогрев по монолитной копии) → <вид>.zmut + текстура 1024.
python3 rig.py вид ... ; суставы — в JOINTS: (x, y, z) по сетке view.py (y = подпись + .95, z = −подпись)."""
import sys, struct, os, numpy as np, cv2, bpy; from prep import straight; from scipy.spatial import cKDTree
OUT = os.environ.get('OUT', '/home/claude/w/mut/out'); os.makedirs(OUT, exist_ok=True)
H = dict(wolf=1.35, deer=2.5, blind_dog=1.15, chimera=1.95, flesh=1.3, boar=1.35, rat=.46, snork=1.15, bloodsucker=2.15, controller=1.95, pseudogiant=3.0)      # рост в блоках
GAM = dict(wolf=.80, deer=.78, chimera=.85, blind_dog=.84, snork=.82, bloodsucker=.74, controller=.95, pseudogiant=.78, flesh=.84, boar=.72, rat=.74)
SHIFT = dict(rat=.3); LOD = (5600, 2000, 700)
def quad(FL, FR, HL, HR, sh, hp, pelvis, spine, chest, neck, head, end, jaw, jend, tail):
    B = [('pelvis', None, pelvis, spine), ('spine', 'pelvis', spine, chest), ('chest', 'spine', chest, neck), ('neck', 'chest', neck, head), ('head', 'neck', head, end), ('jaw', 'head', jaw, jend)]
    for i in range(len(tail) - 1): B.append((f'tail{i}', 'pelvis' if i == 0 else f'tail{i-1}', tail[i], tail[i + 1]))
    for s, sx, F, Hh in (('L', 1, FL, HL), ('R', -1, FR, HR)):
        x = F[0]; B += [('fu' + s, 'chest', (sx * sh[0], sh[1], sh[2]), (x * .9, *F[1])), ('fl' + s, 'fu' + s, (x * .9, *F[1]), (x, *F[2])), ('ff' + s, 'fl' + s, (x, *F[2]), (x, *F[3]))]
        x = Hh[0]
        if len(Hh) == 4: B += [('hu' + s, 'pelvis', (sx * hp[0], hp[1], hp[2]), (x * .9, *Hh[1])), ('hl' + s, 'hu' + s, (x * .9, *Hh[1]), (x, *Hh[2])), ('hf' + s, 'hl' + s, (x, *Hh[2]), (x, *Hh[3]))]; continue
        B += [('hu' + s, 'pelvis', (sx * hp[0], hp[1], hp[2]), (x * .85, *Hh[1])), ('hl' + s, 'hu' + s, (x * .85, *Hh[1]), (x * .95, *Hh[2])), ('hh' + s, 'hl' + s, (x * .95, *Hh[2]), (x, *Hh[3])), ('hf' + s, 'hh' + s, (x, *Hh[3]), (x, *Hh[4]))]
    return B
def biped(pelvis, spine, chest, neck, head, end, arm, leg, jaw=None, jend=None, extra=()):
    B = [('pelvis', None, pelvis, spine), ('spine', 'pelvis', spine, chest), ('chest', 'spine', chest, neck), ('neck', 'chest', neck, head), ('head', 'neck', head, end)]
    if jaw: B.append(('jaw', 'head', jaw, jend))
    for s, sx in (('L', 1), ('R', -1)):
        a = [(sx * q[0], q[1], q[2]) for q in arm]; B += [('au' + s, 'chest', a[0], a[1]), ('al' + s, 'au' + s, a[1], a[2]), ('ah' + s, 'al' + s, a[2], a[3])]
        a = [(sx * q[0], q[1], q[2]) for q in leg]; n = ('hu', 'hl', 'hf') if len(a) == 4 else ('hu', 'hl', 'hh', 'hf'); B += [(n[i] + s, 'pelvis' if i == 0 else n[i - 1] + s, a[i], a[i + 1]) for i in range(len(n))]
    return B + list(extra)
q2 = lambda f, h: ((f[0], *f[1:]), (-f[0], *f[1:]), (h[0], *h[1:]), (-h[0], *h[1:]))
JOINTS = dict(
 wolf=quad((.14, (-.32, -.37), (-.78, -.46), (-.93, -.61)), (-.14, (-.32, -.29), (-.78, -.38), (-.93, -.53)), (.15, (-.35, .44), (-.62, .65), (-.87, .59), (-.93, .44)), (-.15, (-.35, .47), (-.62, .68), (-.87, .62), (-.93, .47)), (.13, -.02, -.42), (.12, .05, .47), (0, .12, .5), (0, .12, .15), (0, .1, -.25), (0, .2, -.55), (-.1, .3, -.80), (-.38, .1, -1.08), (-.15, .14, -.85), (-.33, .05, -1.0), [(0, .15, .68), (0, -.1, .79), (0, -.4, .82), (0, -.7, .86)]),
 deer=quad(*q2((.11, (-.28, -.37), (-.58, -.38), (-.92, -.47)), (.11, (-.28, .27), (-.45, .49), (-.88, .47), (-.94, .37))), (.1, -.05, -.4), (.1, .05, .35), (0, .12, .42), (0, .1, .1), (0, .05, -.28), (0, .12, -.55), (0, .38, -.80), (0, .3, -1.06), (0, .32, -.86), (0, .26, -1.02), [(0, .12, .5), (0, 0, .57)]),
 blind_dog=quad((.15, (-.35, -.42), (-.78, -.45), (-.93, -.61)), (-.15, (-.35, -.38), (-.78, -.42), (-.93, -.56)), (.19, (-.35, .43), (-.63, .67), (-.87, .59), (-.93, .45)), (-.19, (-.35, .46), (-.63, .70), (-.87, .62), (-.93, .48)), (.14, -.05, -.42), (.13, .05, .45), (0, .12, .48), (0, .1, .12), (0, .08, -.25), (0, .15, -.6), (-.08, .4, -.85), (-.36, .22, -1.15), (-.14, .25, -.9), (-.32, .14, -1.08), [(0, .22, .56), (0, 0, .70), (0, -.25, .75), (0, -.5, .86)]),
 boar=quad(*q2((.14, (-.5, -.38), (-.75, -.44), (-.93, -.58)), (.18, (-.48, .38), (-.62, .58), (-.86, .54), (-.93, .41))), (.16, -.2, -.42), (.16, -.15, .4), (0, -.05, .42), (0, -.05, .08), (0, -.05, -.28), (0, 0, -.6), (0, 0, -.82), (0, -.18, -1.12), (0, -.2, -.85), (0, -.36, -1.08), [(0, 0, .6), (0, -.1, .67), (0, -.25, .7)]),
 flesh=quad((.15, (-.5, -.35), (-.75, -.40), (-.92, -.53)), (-.15, (-.5, -.40), (-.75, -.45), (-.92, -.59)), (.15, (-.45, .43), (-.63, .60), (-.86, .56), (-.92, .43)), (-.15, (-.45, .38), (-.63, .54), (-.86, .50), (-.92, .36)), (.16, -.15, -.42), (.16, -.1, .42), (0, 0, .45), (0, 0, .1), (0, 0, -.28), (.03, .03, -.62), (.12, .1, -.85), (.52, -.08, -1.15), (.14, -.08, -.85), (.42, -.18, -1.05), [(0, 0, .66), (0, -.28, .66)]) + [('sac', 'neck', (.05, -.12, -.75), (.1, -.32, -.85))],
 rat=quad(*q2((.15, (-.75, -.40), (-.88, -.46), (-.92, -.60)), (.16, (-.76, -.08), (-.82, .1), (-.9, .02), (-.93, -.2))), (.13, -.6, -.36), (.14, -.6, .1), (0, -.55, .12), (0, -.5, -.08), (0, -.52, -.3), (0, -.52, -.5), (0, -.5, -.64), (0, -.62, -.9), (0, -.65, -.68), (0, -.70, -.82), [(0, -.75, .28), (0, -.87, .45), (0, -.9, .65), (0, -.9, .92)]),
 snork=quad(*q2((.28, (-.45, -.40), (-.80, -.58), (-.92, -.88)), (.19, (-.72, .30), (-.62, .86), (-.92, .80))), (.27, -.12, -.33), (.17, -.2, .36), (0, -.12, .38), (0, -.12, .08), (0, -.12, -.22), (0, -.05, -.42), (.03, .02, -.55), (.12, 0, -.9), (.06, -.1, -.64), (.12, -.2, -.85), []),
 chimera=quad((.12, (-.42, -.44), (-.78, -.46), (-.90, -.62)), (-.11, (-.42, -.55), (-.78, -.62), (-.90, -.78)), (.17, (-.3, .58), (-.45, .80), (-.87, .78), (-.94, .68)), (-.18, (-.35, .48), (-.5, .65), (-.85, .56), (-.94, .45)), (.16, -.08, -.45), (.13, 0, .55), (0, .05, .55), (0, .05, .2), (0, .02, -.2), (-.02, .1, -.55), (.08, .22, -.86), (.43, .12, -.94), (.18, .12, -.9), (.36, .04, -.93), [(0, .1, .72), (0, -.02, .76)]) + [('neck2', 'chest', (.08, .02, -.36), (.14, .3, -.36)), ('head2', 'neck2', (.14, .34, -.36), (.5, .3, -.35))],
 pseudogiant=quad(*q2((.60, (-.08, -.28), (-.66, -.42), (-.92, -.44)), (.45, (-.48, .24), (-.80, .58), (-.92, .28))), (.42, .45, -.2), (.3, -.18, .38), (0, -.1, .45), (0, .2, .2), (0, .45, -.1), (0, .45, -.4), (0, .4, -.55), (.08, .3, -.84), (.02, .2, -.6), (.06, .13, -.8), []),
 bloodsucker=biped((0, -.2, .12), (0, 0, .12), (0, .2, .12), (0, .38, .12), (0, .48, .12), (0, .9, .05), [(.33, .36, .15), (.5, .05, .12), (.62, -.18, .0), (.66, -.4, -.05)], [(.15, -.25, .14), (.17, -.55, .10), (.18, -.82, .18), (.2, -.92, -.05)], (0, .56, -.05), (0, .48, -.16)),
 controller=biped((0, -.25, .12), (0, -.05, .12), (0, .15, .12), (0, .33, .12), (0, .42, .12), (0, .85, .1), [(.33, .3, .17), (.47, .05, .14), (.6, -.15, .1), (.64, -.35, .08)], [(.15, -.4, .13), (.16, -.62, .10), (.17, -.85, .17), (.18, -.92, -.06)], (0, .48, 0), (0, .4, -.1)),
)
# шерсть: сколько пучков, длина (м) на спине, шее, хвосте, брюхе
FUR = dict(wolf=(420, .10, .17, .16, .09), boar=(420, .13, .16, .08, .06), deer=(300, .05, .15, .09, .07), chimera=(360, .06, .13, .06, .11), rat=(260, .05, .05, 0, .03), blind_dog=(200, .035, .05, .03, .02), flesh=(160, .035, .04, 0, .02))
def strands():                                         # полоса 1024×128: 8 рисунков пучка, корень — у левого края, цвет — серый (умножается на цвет кожи)
    r = np.random.default_rng(5); o = np.zeros((128 * 4, 1024 * 4, 4), np.uint8); o[..., :3] = 150
    for c in range(8):
        for i in range(64):
            y0 = r.uniform(.10, .90) * 512; L = r.uniform(.45, .98) * 500; b = r.uniform(-60, 60) + (y0 - 256) * .35; p = [(c * 512 + 4 + L * t, y0 + b * t * t) for t in np.linspace(0, 1, 9)]; g = int(r.uniform(120, 235))
            for j in range(8): t = j / 8; col = int(g * (.62 + .38 * t)); cv2.line(o, tuple(int(v) for v in p[j]), tuple(int(v) for v in p[j + 1]), (col, col, col, 255), max(2, int(round(15 * (1 - t) ** .8 + 2))), cv2.LINE_AA)
    a = o.astype(np.float32); al = a[..., 3:] / 255; q = cv2.resize(np.dstack([a[..., :3] * al, a[..., 3]]), (1024, 128), interpolation=cv2.INTER_AREA); A = q[..., 3:]; return np.dstack([np.where(A > 8, q[..., :3] / np.maximum(A / 255, .03), 150), np.clip(A * 1.5, 0, 255)]).clip(0, 255).astype(np.uint8)
def cards(k, f, w, D, names, s, im):
    if k not in FUR: w('i', 0); return
    V, L, UV, vn, o4, g4 = D; n, lb, ln, lt, lu = FUR[k]; r = np.random.default_rng(7); c = V[L].mean(1); dom = np.array(names)[o4[L[:, 0], 0]]; N = vn[L].mean(1); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-9; ar = np.linalg.norm(np.cross(V[L[:, 1]] - V[L[:, 0]], V[L[:, 2]] - V[L[:, 0]]), axis=1); ln_ = np.zeros(len(L))
    for i, d in enumerate(dom):
        if d in ('neck', 'neck2'): ln_[i] = ln * (.8 if N[i, 1] < -.2 else 1)
        elif d.startswith('tail'): ln_[i] = lt
        elif d in ('chest', 'spine', 'pelvis', 'fuL', 'fuR', 'huL', 'huR'): ln_[i] = lb if N[i, 1] > .25 else lu if N[i, 1] < -.35 else lb * .6
    p = ar * np.clip(ln_, 0, None) ** .5 * (ln_ > 0) * np.where(N[:, 1] > .3, 1.6, 1); pick = r.choice(len(L), n, p=p / p.sum()); img = cv2.cvtColor(im, cv2.COLOR_BGR2RGB); H_, W_ = img.shape[:2]; P_, N_, U_, C_, BI, BW = [], [], [], [], [], []
    for t in pick:
        a, b = sorted(r.random(2)); bc = np.array([a, b - a, 1 - b]); q = (V[L[t]] * bc[:, None]).sum(0); nn = N[t]; flow = np.array([r.normal(0, .12), -.35 if nn[1] < .5 else -.05, -1.]); 
        if dom[t].startswith('tail'): i = names.index(dom[t]); flow = np.array([0, -.9, -.3])
        flow -= nn * (flow @ nn); flow /= np.linalg.norm(flow) + 1e-9; up = .42 if k in ('boar', 'rat') else .26; d = flow * .92 + nn * up; d /= np.linalg.norm(d); side = np.cross(d, nn); side /= np.linalg.norm(side) + 1e-9; ang = r.normal(0, .5); side = side * np.cos(ang) + np.cross(d, side) * np.sin(ang); Lq = ln_[t] / s * r.uniform(.75, 1.2); wq = Lq * r.uniform(.42, .62); q = q - nn * .006; uv = (UV[t] * bc[:, None]).sum(0); x, y = int(uv[0] * W_) % W_, int(uv[1] * H_) % H_; col = np.median(img[max(0, y - 8):y + 9, max(0, x - 8):x + 9].reshape(-1, 3), 0).astype(np.float32) / 255; col = np.clip(col ** GAM[k] * 1.12, 0, 1) * 255; v = r.integers(8); u0, u1 = v / 8 + .002, (v + 1) / 8 - .002; v0, v1 = 1024 / 1152 + .004, .998
        if r.random() < .5: v0, v1 = v1, v0
        P_ += [q - side * wq / 2, q + d * Lq - side * wq / 2, q + d * Lq + side * wq / 2, q + side * wq / 2]; N_ += [nn] * 4; U_ += [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]; C_ += [col] * 4; j = L[t][bc.argmax()]; BI += [o4[j]] * 4; BW += [np.round(g4[j] * 255)] * 4
    w('i', len(P_)); f.write((np.array(P_) * s).astype('>f4').tobytes()); f.write(np.array(N_).astype('>f4').tobytes()); f.write(np.array(BI).astype('u1').tobytes()); f.write(np.array(BW).astype('u1').tobytes()); f.write(np.array(U_).astype('>f4').tobytes()); f.write(np.array(C_).astype('u1').tobytes())
def obj(P, F, name): me = bpy.data.meshes.new(name); me.from_pydata([tuple(p) for p in P], [], [tuple(f) for f in F]); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); return o
def act(o): bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
def heads(k, B, Q, G):                                 # химера: рысья голова не тянет косулю и наоборот
    if k != 'chimera': return G
    ix = {n: i for i, (n, *_) in enumerate(B)}; G = G.copy(); f = Q[:, 2] > .60; G[np.ix_(f, [ix['neck2'], ix['head2']])] = 0; e = f & (Q[:, 1] > 1.25); G[e] = 0; G[e, ix['head']] = 1; f = (Q[:, 2] < .585) & (Q[:, 1] > 1.12); G[np.ix_(f, [ix['neck'], ix['head'], ix['jaw']])] = 0; e = (Q[:, 2] < .60) & (Q[:, 1] > 1.28); G[e] = 0; G[e, ix['head2']] = 1; return G + 1e-9
def rig(k):
    bpy.ops.wm.read_factory_settings(use_empty=True); P, T, N, I, im = straight(k); z0 = SHIFT.get(k, 0); P[:, 2] -= z0; B = [(n, p, np.array([a[0], a[1] + .95, -a[2] - z0]), np.array([b[0], b[1] + .95, -b[2] - z0])) for n, p, a, b in JOINTS[k]]
    # общие вершины: развёртка — по углам
    _, first, inv = np.unique(np.round(P, 5), axis=0, return_index=True, return_inverse=True); inv = inv.ravel(); W = P[first]; F = inv[I]; ok = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 0] != F[:, 2]); F = F[ok]; I2 = I[ok]
    _, u = np.unique(np.sort(F, 1), axis=0, return_index=True); F = F[u]; I2 = I2[u]
    lods = []
    from scipy.sparse import coo_matrix; from scipy.sparse.csgraph import connected_components; cc = connected_components(coo_matrix((np.ones(len(F) * 2), (np.r_[F[:, 0], F[:, 1]], np.r_[F[:, 1], F[:, 2]])), (len(W), len(W))), directed=False)[1]; cs = np.bincount(cc[F[:, 0]])
    for li, n in enumerate(LOD):
        sel = cs[cc[F[:, 0]]] >= (1 if li == 0 else 60); F_, I_ = F[sel], I2[sel]; o = obj(W, F_, 'm'); uv = o.data.uv_layers.new(name='u'); uv.data.foreach_set('uv', T[I_].reshape(-1)); act(o); m = o.modifiers.new('d', 'DECIMATE'); m.ratio = min(1, n / len(F_)); m.use_collapse_triangulate = True; bpy.ops.object.modifier_apply(modifier='d'); me = o.data
        V = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', V); V = V.reshape(-1, 3); L = np.empty(len(me.loops), int); me.loops.foreach_get('vertex_index', L); UV = np.empty(len(me.loops) * 2); me.uv_layers[0].data.foreach_get('uv', UV); L = L.reshape(-1, 3); UV = UV.reshape(-1, 3, 2)
        fn = np.cross(V[L[:, 1]] - V[L[:, 0]], V[L[:, 2]] - V[L[:, 0]]); vn = np.zeros_like(V); [np.add.at(vn, L[:, i], fn) for i in range(3)]; vn /= np.linalg.norm(vn, axis=1)[:, None] + 1e-12; lods.append((V, L, UV, vn)); bpy.data.objects.remove(o)
    # монолитная копия и прогрев весов
    o = obj(W, F, 'proxy'); act(o); m = o.modifiers.new('r', 'REMESH'); m.mode = 'VOXEL'; m.voxel_size = .022; bpy.ops.object.modifier_apply(modifier='r'); m = o.modifiers.new('s', 'SMOOTH'); m.iterations = 2; bpy.ops.object.modifier_apply(modifier='s')
    # прогрев: −Δw + H·w = H·p, H = c/d² до ближайшей кости (решаем сами: Blender отказывается, если копия из нескольких кусков)
    nb = len(B); Q = np.empty(len(o.data.vertices) * 3); o.data.vertices.foreach_get('co', Q); Q = Q.reshape(-1, 3); E = np.empty(len(o.data.edges) * 2, int); o.data.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); n = len(Q)
    def seg(p, a, b): d = b - a; t = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - t[:, None] * d, axis=1)
    D = np.stack([seg(Q, a, b) for _, _, a, b in B], 1); near = D.argmin(1); d = np.maximum(D.min(1), .01); h = 2.2 / d ** 2; from scipy.sparse import coo_matrix, diags; from scipy.sparse.linalg import splu
    r = np.r_[E[:, 0], E[:, 1]]; c = np.r_[E[:, 1], E[:, 0]]; A = coo_matrix((np.ones(len(r)), (r, c)), (n, n)).tocsr(); Lp = (diags(np.asarray(A.sum(1)).ravel()) - A) / .022 ** 2 * .5; K = splu((Lp + diags(h)).tocsc()); G = np.stack([K.solve(h * (near == i)) for i in range(nb)], 1); print(k, 'копия', n)
    if k == 'deer': w = np.clip((Q[:, 1] - 1.42) / .06, 0, 1)[:, None]; e = np.eye(nb)[[n for n, *_ in B].index('head')]; G = G * (1 - w) + e * w          # рога — только за головой
    G = heads(k, B, Q, G)
    G /= G.sum(1)[:, None]; tree = cKDTree(Q); s = H[k] / P[:, 1].max(); vl = []
    with open(f'{OUT}/{k}.zmut', 'wb') as f:
        w = lambda fmt, *a: f.write(struct.pack('>' + fmt, *a)); st = lambda q: (w('H', len(q)), f.write(q.encode())); w('i', 0x5A4D5554); w('H', nb); names = [n for n, *_ in B]
        for n, p, a, b in B: st(n); w('h', names.index(p) if p else -1); w('6f', *(a * s), *(b * s))
        w('H', len(lods))
        for V, L, UV, vn in lods:
            d, i = tree.query(V, 4); q = 1 / (d + 1e-4); q /= q.sum(1)[:, None]; g = heads(k, B, V, (G[i] * q[..., None]).sum(1)); o4 = np.argsort(-g, 1)[:, :4]; g4 = np.take_along_axis(g, o4, 1); g4[g4 < .03] = 0; g4 /= g4.sum(1)[:, None]
            fur_w = (V, L, UV, vn, o4, g4) if not vl else fur_w
            w('i', len(V)); f.write((V * s).astype('>f4').tobytes()); f.write(vn.astype('>f4').tobytes()); f.write(o4.astype('u1').tobytes()); f.write(np.round(g4 * 255).astype('u1').tobytes()); w('i', len(L)); f.write(L.astype('>u2').tobytes()); f.write((UV * [1, 1024 / 1152 if k in FUR else 1]).astype('>f4').tobytes()); vl.append((len(V), len(L)))
        cards(k, f, w, fur_w, names, s, im)
    t = cv2.resize(im, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32) / 255; g = t.mean(2, keepdims=True); t = np.clip(g + (t - g) * .92, 0, 1) ** GAM[k]; t = np.dstack([(t * 255).astype(np.uint8), np.full((1024, 1024), 255, np.uint8)]); cv2.imwrite(f'{OUT}/{k}.png', np.vstack([t, strands()]) if k in FUR else t); print(k, vl, 'масштаб', round(s, 3), os.path.getsize(f'{OUT}/{k}.zmut') // 1024, 'КБ', flush=True)
if __name__ == '__main__':
    for k in sys.argv[1:] or JOINTS: rig(k)
