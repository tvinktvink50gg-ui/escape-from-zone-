"""Анимация из .blend (ключи + драйверы с переменными-свойствами) → мировые матрицы узлов в системе glTF (Y вверх)."""
import sys, struct, math, numpy as np
sys.path.insert(0, '/root/w/blend')
import scene, anim
from convert import mat4, C4
ENV = {k: getattr(math, k) for k in ('sin', 'cos', 'tan', 'sqrt', 'pi', 'floor', 'ceil', 'exp', 'log', 'fabs', 'atan2', 'radians', 'degrees')}
ENV.update(min=min, max=max, abs=abs, pow=pow, round=round, int=int, float=float)

def drivers(b, o):
    if not o['adt']: return []
    b.after = 0; ab = b.deref(o['adt']); out = []
    dr = b.get(ab[5], 'AnimData', 'drivers'); p = struct.unpack('<Q', b.d[dr:dr + 8])[0]; seen = set()
    while p and p not in seen:
        seen.add(p); fb = b.deref(p)
        if not fb: break
        f = fb[5]; path = anim.cstr(b, b.get(f, 'FCurve', 'rna_path')); idx = b.get(f, 'FCurve', 'array_index')
        dp = b.get(f, 'FCurve', 'driver'); db = b.deref(dp) if dp else None; vs = []; ex = ''
        if db and db[0] == b'DATA':
            d = db[5]; ex = b.get(d, 'ChannelDriver', 'expression') or ''
            lb = b.get(d, 'ChannelDriver', 'variables'); q = struct.unpack('<Q', b.d[lb:lb + 8])[0]
            while q:
                vb = b.deref(q)
                if not vb: break
                v = vb[5]; tg = b.get(v, 'DriverVar', 'targets'); rp = b.get(tg, 'DriverTarget', 'rna_path')
                vs.append((b.get(v, 'DriverVar', 'name'), b.get(v, 'DriverVar', 'type'), b.get(tg, 'DriverTarget', 'id'), anim.cstr(b, rp) if rp else '', b.get(tg, 'DriverTarget', 'transChan')))
                q = struct.unpack('<Q', b.d[v:v + 8])[0]
        fc = anim.read_fcurve(b, fb)
        out.append((path, idx, ex, vs, fc))
        p = struct.unpack('<Q', b.d[f:f + 8])[0]
    return out

def bake(path, frames=None):
    b, obs, _ = scene.objects(path)
    sf, ef, fps = anim.scene_range(b)
    frames = frames or list(range(sf, ef + 1))
    ptr2 = {o['ptr']: n for n, o in obs.items()}
    acts = {n: anim.object_curves(b, o) for n, o in obs.items()}
    drv = {n: drivers(b, o) for n, o in obs.items()}
    cache = {}
    def prop(n, key, f, base):   # значение свойства/канала объекта n в кадре f
        ck = (n, key, f)
        if ck in cache: return cache[ck]
        cache[ck] = base
        path, idx = key; v = base
        for fc in acts[n]:
            if fc.path == path and fc.idx == idx: v = anim.fc_eval(fc, f)
        for p_, i_, ex, vs, fc in drv[n]:
            if p_ != path or i_ != idx: continue
            env = dict(ENV, frame=f)
            for vn, ty, tid, rp, tc in vs:
                tn = ptr2.get(tid, n)
                if rp.startswith('["'): env[vn] = prop(tn, (rp, 0), f, 0.0)
                else:
                    import re
                    m = re.match(r'(\w+)(?:\[(\d)\])?', rp or '')
                    env[vn] = chan(tn, m.group(1), int(m.group(2) or 0), f) if m else 0.0
            try:
                v = float(eval(ex, {'__builtins__': {}}, env)) if ex.strip() else (sum(env[x[0]] for x in vs) if vs else v)
            except Exception: pass
            if fc.keys and not (len(fc.keys) == 2 and np.allclose([k[0][1] for k in fc.keys], [[0, 0], [1, 1]])):
                v = anim.bez_eval(fc.keys, v)   # кривая драйвера как отображение (кроме тождественной 0→0, 1→1)
        cache[ck] = v; return v
    def chan(n, path, idx, f):
        o = obs[n]; base = {'location': o['loc'], 'rotation_euler': o['rot'], 'scale': o['size']}.get(path)
        return prop(n, (path, idx), f, float(base[idx]) if base is not None else 0.0)
    W = {}
    def world(n, f):
        if (n, f) in W: return W[(n, f)]
        o = obs[n]
        L = mat4(np.array([chan(n, 'location', i, f) for i in range(3)]), np.array([chan(n, 'rotation_euler', i, f) for i in range(3)]), np.array([chan(n, 'scale', i, f) for i in range(3)]))
        if o['parent'] and o['parent'] in ptr2: L = world(ptr2[o['parent']], f) @ np.array(o['parentinv']).reshape(4, 4).T @ L
        W[(n, f)] = L; return L
    out = {}
    for n in obs:
        Ms = [C4 @ world(n, f) @ np.linalg.inv(C4) for f in frames]
        out[n[2:]] = Ms
    return out, fps, len(frames)

if __name__ == '__main__':
    out, fps, nf = bake(sys.argv[1])
    for n, Ms in out.items():
        var = max(np.abs(M - Ms[0]).max() for M in Ms)
        if var > 1e-5: print(n, 'меняется', round(var, 3))
    print('fps', fps, 'кадров', nf)
