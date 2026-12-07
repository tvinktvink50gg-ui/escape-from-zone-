import ctypes, sys
z = ctypes.CDLL('/usr/lib/x86_64-linux-gnu/libzstd.so.1')
z.ZSTD_createDStream.restype = ctypes.c_void_p
z.ZSTD_decompressStream.argtypes = [ctypes.c_void_p, ctypes.c_void_p, ctypes.c_void_p]
z.ZSTD_decompressStream.restype = ctypes.c_size_t
z.ZSTD_isError.argtypes = [ctypes.c_size_t]
class Buf(ctypes.Structure):
    _fields_ = [('src', ctypes.c_void_p), ('size', ctypes.c_size_t), ('pos', ctypes.c_size_t)]
def unz(data):
    ds = z.ZSTD_createDStream(); z.ZSTD_initDStream(ctypes.c_void_p(ds))
    src = ctypes.create_string_buffer(data, len(data)); out = bytearray()
    ib = Buf(ctypes.cast(src, ctypes.c_void_p), len(data), 0)
    ob_mem = ctypes.create_string_buffer(1 << 20)
    while ib.pos < ib.size:
        ob = Buf(ctypes.cast(ob_mem, ctypes.c_void_p), 1 << 20, 0)
        r = z.ZSTD_decompressStream(ctypes.c_void_p(ds), ctypes.byref(ob), ctypes.byref(ib))
        if z.ZSTD_isError(r): raise RuntimeError('zstd')
        out += ob_mem.raw[:ob.pos]
        if r == 0 and ib.pos >= ib.size: break
    return bytes(out)
for f, o in zip(sys.argv[1::2], sys.argv[2::2]):
    d = unz(open(f, 'rb').read()); open(o, 'wb').write(d); print(o, len(d), d[:12])
