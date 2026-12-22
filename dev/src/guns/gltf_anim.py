"""Анимации из glTF (скелет FPS-рук с оружием) → движение частей оружия и цели для наших рук.
Руки модели не используются: берём только где по кадрам оказываются кости оружия и ладони."""
import json, numpy as np, os, base64

def _q2m(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])

def _slerp(a, b, u):
    d = np.dot(a, b)
    if d < 0: b = -b; d = -d
    if d > 0.9995: q = a + (b - a) * u; return q / np.linalg.norm(q)
    th = np.arccos(d); return (np.sin((1 - u) * th) * a + np.sin(u * th) * b) / np.sin(th)

class Rig:
    def __init__(s, path):
        s.g = g = json.load(open(path)); d = os.path.dirname(path)
        s.bufs = [open(os.path.join(d, b['uri']), 'rb').read() for b in g['buffers']]
        s.N = g['nodes']; s.parent = {}
        for i, n in enumerate(s.N):
            for c in n.get('children', []): s.parent[c] = i
        s.name = {n.get('name', str(i)): i for i, n in enumerate(s.N)}
        s.clips = {a['name'].split('|')[-1]: a for a in g['animations']}
    def acc(s, k):
        a = s.g['accessors'][k]; bv = s.g['bufferViews'][a['bufferView']]
        n = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}[a['type']]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        off = bv.get('byteOffset', 0) + a.get('byteOffset', 0)
        st = bv.get('byteStride', 0); sz = np.dtype(dt).itemsize * n
        if st and st != sz:                                          # вершины вперемешку (stride)
            raw = np.frombuffer(s.bufs[bv['buffer']], np.uint8, st * (a['count'] - 1) + sz, off)
            return np.lib.stride_tricks.as_strided(raw, (a['count'], sz), (st, 1)).copy().view(dt).astype(float)
        return np.frombuffer(s.bufs[bv['buffer']], dt, a['count'] * n, off).reshape(a['count'], n).astype(float)
    def rest(s, i):
        n = s.N[i]
        if 'matrix' in n: return np.array(n['matrix']).reshape(4, 4).T
        return n.get('translation', [0, 0, 0]), n.get('rotation', [0, 0, 0, 1]), n.get('scale', [1, 1, 1])
    def length(s, clip):
        a = s.clips[clip]; return max(s.acc(sm['input']).max() for sm in a['samplers'])
    def local(s, clip, t):
        """локальные TRS всех узлов в момент t (None — без анимации)"""
        L = {}
        for i in range(len(s.N)):
            r = s.rest(i); L[i] = None if isinstance(r, np.ndarray) else [np.array(r[0], float), np.array(r[1], float), np.array(r[2], float)]
            if L[i] is None: L[i] = r
        if clip:
            a = s.clips[clip]
            for c in a['channels']:
                sm = a['samplers'][c['sampler']]; ti = s.acc(sm['input'])[:, 0]; v = s.acc(sm['output'])
                if sm.get('interpolation') == 'CUBICSPLINE': v = v[1::3]
                k = int(np.clip(np.searchsorted(ti, t) - 1, 0, len(ti) - 1)); k2 = min(k + 1, len(ti) - 1)
                u = 0 if k2 == k else np.clip((t - ti[k]) / (ti[k2] - ti[k]), 0, 1)
                p = c['target']['path']; j = c['target']['node']
                if isinstance(L[j], np.ndarray): continue
                if p == 'rotation': L[j][1] = _slerp(v[k], v[k2], u)
                elif p == 'translation': L[j][0] = v[k] + (v[k2] - v[k]) * u
                elif p == 'scale': L[j][2] = v[k] + (v[k2] - v[k]) * u
        return L
    def world(s, clip, t):
        L = s.local(clip, t); W = {}
        def m(i):
            if i in W: return W[i]
            l = L[i]
            if isinstance(l, np.ndarray): M = l
            else:
                M = np.eye(4); M[:3, :3] = _q2m(l[1]) * l[2]; M[:3, 3] = l[0]
            W[i] = (m(s.parent[i]) @ M) if i in s.parent else M
            return W[i]
        for i in range(len(s.N)): m(i)
        return W

# ---------- перенос в TACZ ----------
import math
FL = np.diag([1.0, -1.0, 1.0])

def _euler(Rb):
    """поворот в системе костей (bedrock, y вверх) → углы канала TACZ (R = Rz·Ry·Rx в системе MC, y вниз), градусы"""
    R = FL @ Rb @ FL
    ry = math.asin(max(-1, min(1, -R[2, 0]))); rx = math.atan2(R[2, 1], R[2, 2]); rz = math.atan2(R[1, 0], R[0, 0])
    return [math.degrees(rx), math.degrees(ry), math.degrees(rz)]

def _bone_ch(D, piv):
    """жёсткое движение D (4×4, система костей) кости с опорой piv → (rotation, position) канала"""
    Rb = D[:3, :3]; tb = D[:3, 3]; piv = np.asarray(piv, float)
    return _euler(Rb), (tb - piv + Rb @ piv).tolist()

def _ortho(M):
    u, _, vt = np.linalg.svd(M[:3, :3]); R = u @ vt; out = np.eye(4); out[:3, :3] = R; out[:3, 3] = M[:3, 3]; return out

class Port:
    """rig — Rig glTF; G — пушка (G.xf_lin, G.xf_off: статичный glTF → меш; кости = меш с x наоборот);
    body/parts — имена суставов; idle — (клип, t) позы покоя модели"""
    def __init__(s, rig, G, body, palms, idle=('Fire_single', 0.0)):
        s.r = rig; s.G = G; n = rig.name
        sk = rig.g['skins'][0]; J = sk['joints']; IBM = rig.acc(sk['inverseBindMatrices']).reshape(-1, 4, 4).transpose(0, 2, 1)
        mesh_node = [i for i, x in enumerate(rig.N) if 'mesh' in x and 'skin' in x][0]
        Mn = rig.world(None, 0)[mesh_node]
        s.b = n[body]; Q = IBM[J.index(s.b)] @ np.linalg.inv(Mn)
        T = np.eye(4); T[:3, :3] = np.diag([-1.0, 1, 1]) @ G.xf_lin; T[:3, 3] = np.diag([-1.0, 1, 1]) @ G.xf_off
        s.Z = T @ np.linalg.inv(Q); s.Zi = np.linalg.inv(s.Z)
        s.Zn = s.Z[:3, :3] / np.cbrt(abs(np.linalg.det(s.Z[:3, :3])))
        s.palms = {k: n[v] for k, v in palms.items()}
        s.Wi = rig.world(*idle)
        s.Bi = np.linalg.inv(s.Wi[s.b])
    def at(s, clip, t):
        W = s.r.world(clip, t); Binv = np.linalg.inv(W[s.b]); out = {'W': W, 'Binv': Binv}
        out['root'] = _ortho(s.Z @ s.Bi @ W[s.b] @ s.Zi)
        return out
    def part(s, f, joint):
        j = s.r.name[joint]; Rt = f['Binv'] @ f['W'][j]; Ri = s.Bi @ s.Wi[j]
        return _ortho(s.Z @ Rt @ np.linalg.inv(Ri) @ s.Zi)
    def hand(s, f, side):
        """смещение ладони модели от её позы покоя (в системе костей пушки) и поворот кисти"""
        j = s.palms[side]
        Ht = f['Binv'] @ f['W'][j]; Hi = s.Bi @ s.Wi[j]
        dp = (s.Z @ np.r_[Ht[:3, 3], 1])[:3] - (s.Z @ np.r_[Hi[:3, 3], 1])[:3]
        Rr = Ht[:3, :3] @ np.linalg.inv(Hi[:3, :3]); Rr = _ortho(np.c_[np.r_[Rr, [[0, 0, 0]]], [0, 0, 0, 1]])[:3, :3]
        return dp, s.Zn @ Rr @ np.linalg.inv(s.Zn)

def port_clip(P, clip, Hd, step=0.1, pstep=1 / 30, parts=(), hands=True, length=None, t0=0.0, z0=True, z1=True):
    """клип glTF → анимация TACZ. parts: [(сустав, кость TACZ)]. Руки — наши: кисть = поза покоя + смещение ладони модели."""
    import anim_gen, handpose
    from val_anim import ch
    G = P.G; L = (length or P.r.length(clip)) - t0
    pts = sorted(set([round(x, 4) for x in np.arange(0, L, pstep)] + [round(L, 4)]))
    B = {}
    rr, rp = [], []
    for t in pts:
        f = P.at(clip, t + t0); r_, p_ = _bone_ch(f['root'], G.bones['root']['pivot']); rr.append((t, r_)); rp.append((t, p_))
    if z0: rr[0] = (0, [0, 0, 0]); rp[0] = (0, [0, 0, 0])
    if z1: rr[-1] = (L, [0, 0, 0]); rp[-1] = (L, [0, 0, 0])
    B['root'] = {'rotation': ch(rr), 'position': ch(rp)}
    for joint, bone in parts:
        kr, kp = [], []
        for t in pts:
            f = P.at(clip, t + t0); r_, p_ = _bone_ch(P.part(f, joint), G.bones[bone]['pivot']); kr.append((t, r_)); kp.append((t, p_))
        kr[0] = (0, [0, 0, 0]); kp[0] = (0, [0, 0, 0]); kr[-1] = (L, [0, 0, 0]); kp[-1] = (L, [0, 0, 0])
        if max(abs(np.array(v)).max() for _, v in kr + kp) > 0.02: B[bone] = {'rotation': ch(kr, False), 'position': ch(kp, False)}
    h = G.hand
    for side, key in (('left', 'l'), ('right', 'r')):
        n = side + 'hand'
        if not hands: B[n] = anim_gen._pose_ch([(0, h[key + 'p']), (L, h[key + 'p'])]); continue
        base = np.array(h[key + '_hand'], float); sh = np.array(h[key + '_sh'], float)
        palm0 = np.array([-0.3, 0.95, 0.0]) if side == 'left' else np.array([1.0, 0, 0]); palm0 /= np.linalg.norm(palm0)
        x = h[key + 'x']; keys = [(0, h[key + 'p'])] if z0 else []
        ts = [round(t, 4) for t in np.arange(0 if not z0 else step, L - 1e-6 if z1 else L + 1e-6, step)]
        for t in ts:
            f = P.at(clip, t + t0); dp, Rr = P.hand(f, side)
            if np.linalg.norm(dp) < 0.15: keys.append((t, h[key + 'p'])); x = h[key + 'x']; continue
            pose, x = handpose.key_pose(G, side, base + dp * Hd, sh, Rr @ palm0, x)
            keys.append((t, pose))
        if z1: keys.append((L, h[key + 'p']))
        B[n] = anim_gen._pose_ch(keys)
    A = {'loop': False, 'animation_length': round(L, 4), 'bones': B}
    return anim_gen.pin_shoulders(G, A, step=step)

def apply(G, path, spec):
    """spec: body, palms {'left','right'}, parts [(сустав, кость)], clips {имя TACZ: клип glTF или (клип, t0, конец)}"""
    rig = Rig(path); P = Port(rig, G, spec['body'], spec['palms'], spec.get('idle', ('Fire_single', 0.0)))
    for name, c in spec['clips'].items():
        clip, t0, end = (c, 0.0, None) if isinstance(c, str) else c
        A = port_clip(P, clip, spec.get('hand_k', 1.0), parts=spec.get('parts', ()), t0=t0, length=end, pstep=spec.get('pstep', 1 / 15),
                      hands=name not in spec.get('no_hands', ()), z0=name != 'draw', z1=name != 'put_away')
        G.anims[name] = A
        if name.startswith(('reload', 'inspect')): G.anims[name + '_xmag'] = A
        if name == 'switch_auto': G.anims['switch_semi'] = A
