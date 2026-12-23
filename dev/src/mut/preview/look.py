"""Просмотр поз без игры: python3 look.py <вид> <СТИЛЬ> [набор] → /tmp/pose_<вид>.jpg"""
import sys, subprocess, numpy as np, cv2, os, struct; D = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [D + '/../../guns/tools', D + '/../../guns']; import packview as pv
ST = dict(wolf='DOG', blind_dog='DOG', deer='DEER', chimera='CAT', flesh='PIG', boar='PIG', tushkan='HOP', snork='CRAWL', rat='DOG', bloodsucker='MAN', controller='MAN', pseudogiant='GIANT'); J = '/home/claude/srv/libraries/org/joml/joml/1.10.5/joml-1.10.5.jar'
def dump(k, fr, z=None):
    os.makedirs('/tmp/mutcls', exist_ok=True); s = D + '/../src/ru/tvink/stalmut/anim/'; subprocess.run(['javac', '-nowarn', '-d', '/tmp/mutcls', '-cp', J, s + 'Rig.java', s + 'Pose.java', D + '/Dump.java'], check=True, stderr=subprocess.DEVNULL if 0 else None, env={**os.environ, 'JAVA_TOOL_OPTIONS': ''})
    subprocess.run(['java', '-cp', '/tmp/mutcls:' + J, 'Dump', z or f'/home/claude/w/mut/out/{k}.zmut', ST[k], '/tmp/dump.bin', ';'.join(','.join(map(str, f)) for f in fr)], check=True, env={**os.environ, 'JAVA_TOOL_OPTIONS': ''}); b = open('/tmp/dump.bin', 'rb').read(); n, t = struct.unpack('>ii', b[:8]); return np.frombuffer(b, '>f4', n * t * 24, 8).astype(np.float32).reshape(n, t * 3, 8)
def shot(X, tex, eye, W=330, H=270, c=(0, .5, 0), D_=6., fov=26, floor=True):
    e = np.array(eye, float); e /= np.linalg.norm(e); c = np.array(c, float); L = X[:, :].copy(); S = pv.render(L, tex, c + e * D_, c, fov, W, H); return S
A = 'speed phase action act dead air'.split()
SETS = dict(walk=[(1, p / 8, 0, 0, 0, 0) for p in range(8)], run=[(2, p / 8, 0, 0, 0, 0) for p in range(8)], act=[(0, 0, a, t, 0, 0) for a, t in ((0, 0), (1, 4.5), (1, 8), (2, 5.5), (2, 9), (4, 10), (5, 12), (5, 16))], act2=[(0, 0, a, t, 0, 0) for a, t in ((6, 13), (6, 17), (7, 20), (8, 20), (9, 8), (10, 8), (11, 15), (12, 12))], act3=[(0, 0, 13, 20, 0, 0), (0, 0, 14, 10, 0, 0), (0, 0, 15, 7, 0, 0), (0, 0, 15, 11, 0, 0), (0, 0, 0, 0, .3, 0), (0, 0, 0, 0, .6, 0), (0, 0, 0, 0, 1, 0), (0, 0, 9, 9, 0, 1)])
if __name__ == '__main__':
    k = sys.argv[1]; tex = cv2.imread(f'/home/claude/w/mut/out/{k}.png', -1); tex = tex if tex.shape[0] == 1024 else cv2.resize(tex, (1024, 1024)); rows = []
    for s in (sys.argv[2].split(',') if len(sys.argv) > 2 else SETS):
        X = dump(k, SETS[s]); h = np.ptp(dump(k, [(0, 0, 0, 0, 0, 0)])[0][:, 1]) if not rows else h; w = max(h, 1.0 * np.abs(X[0][:, 2]).max() * 1.6); q = [shot(x, tex, (1, .12, .28) if s != 'act2' or 1 else (1, .3, 1), c=(0, h * .5, 0), D_=w * 4.2, fov=22) for x in X]
        for i, f in enumerate(q): cv2.putText(f, s + ' ' + ' '.join(map(str, SETS[s][i])), (4, 12), 0, .36, (0, 0, 200), 1); y = int(270 / 2 + (h * .5) / (w * 4.2 * np.tan(np.radians(11))) * 135); cv2.line(f, (0, y), (330, y), (0, 160, 0), 1)
        rows.append(np.hstack(q[:4])); rows.append(np.hstack(q[4:]))
    cv2.imwrite(f'/tmp/pose_{k}.jpg', np.vstack(rows)); print('ok')
