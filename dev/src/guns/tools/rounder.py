"""Угловатая деталь → скруглённая: треугольники → поле расстояний → сглаживание → сетка без лишних граней.
Плоскости остаются плоскими, рёбра получают радиус; годится для замкнутых кусков (незамкнутые вернёт как были)."""
import os, ctypes, subprocess, numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes
HERE = os.path.dirname(os.path.abspath(__file__)); SO = '/tmp/sdfmesh.so'
if not os.path.exists(SO) or os.path.getmtime(SO) < os.path.getmtime(HERE + '/sdfmesh.c'): subprocess.run(['gcc', '-O3', '-march=native', '-ffast-math', '-fopenmp', '-shared', '-fPIC', '-o', SO, HERE + '/sdfmesh.c', '-lm'], check=True)
L = ctypes.CDLL(SO)
def area(T): return np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1).sum() / 2
def volume(T): return float((T[:, 0] * np.cross(T[:, 1], T[:, 2])).sum() / 6)
def shell(T, lim=.015):
    """из двойных граней (лицо + изнанка) оставить те, что смотрят наружу: сторона, у которой больше открытого неба"""
    import uplift as U
    n = len(T); f = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); l = np.linalg.norm(f, axis=1); T = T[l > 1e-9]; f = f[l > 1e-9] / l[l > 1e-9][:, None]; n = len(T)
    U.openness(np.eye(3), np.zeros((3, 3)), np.zeros((3, 2)), np.zeros(1), 1); v = lambda s: U.openness(T[:, ::s].reshape(-1, 3), np.repeat(f * s, 3, 0), np.zeros((n * 3, 2)), np.zeros(n), n); a, b = v(1), v(-1); T = T[(a > b) & (a > lim)]
    p, w = np.unique(np.round(T.reshape(-1, 3), 3), axis=0, return_inverse=True); return T[np.unique(np.sort(w.ravel().reshape(-1, 3), axis=1), axis=0, return_index=True)[1]]
def field(T, h, band=7):
    T = np.ascontiguousarray(T, np.float32); lo = T.reshape(-1, 3).min(0) - h * (band + 1.37); N = np.ceil((T.reshape(-1, 3).max(0) + h * (band + 1) - lo) / h).astype(np.int32) + 1; F = np.empty(N, np.float32); lo = lo.astype(np.float32)
    L.sdf(T.ctypes.data_as(ctypes.c_void_p), len(T), lo.ctypes.data_as(ctypes.c_void_p), ctypes.c_float(h), N.ctypes.data_as(ctypes.c_void_p), band, F.ctypes.data_as(ctypes.c_void_p)); return F, lo
def slim(P, I, err, n=0):
    from meshoptimizer.simplifier import lib
    z, v = ctypes.c_size_t, ctypes.c_void_p; f = lib.meshopt_simplify; f.restype = z; f.argtypes = [v, v, z, v, z, z, z, ctypes.c_float, ctypes.c_uint, v]; P = np.ascontiguousarray(P, np.float32); ix = np.ascontiguousarray(I.ravel(), np.uint32); d = np.zeros_like(ix)
    k = f(d.ctypes.data, ix.ctypes.data, len(ix), P.ctypes.data, len(P), 12, n * 3, err / float(np.ptp(P, 0).max()), 0, None); return P[d[:k].reshape(-1, 3)].astype(float)
def mesh(F, lo, h, err=.006):
    V, I, _, _ = marching_cubes(F, 0.); return slim(V * h + lo, I[:, ::-1], err) if volume((V * h)[I[:, ::-1]]) > 0 else slim(V * h + lo, I, err)
def soft(T, r=.06, h=.03, err=.006):
    """r — сглаживание рёбер в единицах модели (1 ед. ≈ 20 мм)"""
    F, lo = field(T, h); return mesh(gaussian_filter(F, r / h), lo, h, err)
