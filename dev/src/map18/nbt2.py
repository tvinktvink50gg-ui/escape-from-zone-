import struct, gzip, zlib
class Byte(int): pass
class Short(int): pass
class Long(int): pass
class LongArr(list): pass
class IntArr(list): pass
class L(list):
    def __init__(s, t, v=()): super().__init__(v); s.t = t
def _s(s): b = s.encode(); return struct.pack('>H', len(b)) + b
def tag(v):
    if isinstance(v, bool): return 1
    if isinstance(v, Byte): return 1
    if isinstance(v, Short): return 2
    if isinstance(v, Long): return 4
    if isinstance(v, int): return 3
    if isinstance(v, float): return 6
    if isinstance(v, str): return 8
    if isinstance(v, LongArr): return 12
    if isinstance(v, IntArr): return 11
    if isinstance(v, L): return 9
    if isinstance(v, dict): return 10
    raise TypeError(type(v))
def pay(v):
    t = tag(v)
    if t == 1: return struct.pack('>b', int(v))
    if t == 2: return struct.pack('>h', v)
    if t == 3: return struct.pack('>i', v)
    if t == 4: return struct.pack('>q', v)
    if t == 6: return struct.pack('>d', v)
    if t == 8: return _s(v)
    if t == 12: return struct.pack('>i', len(v)) + struct.pack('>%dq' % len(v), *v)
    if t == 11: return struct.pack('>i', len(v)) + struct.pack('>%di' % len(v), *v)
    if t == 9: return struct.pack('>bi', v.t if len(v) else 0, len(v)) + b''.join(pay(x) for x in v)
    if t == 10: return b''.join(struct.pack('>b', tag(x)) + _s(k) + pay(x) for k, x in v.items()) + b'\0'
def dumps(root): return b'\x0a' + _s('') + pay(root)

# ---- чтение (для level.dat) ----
def _rs(b, i):
    n = struct.unpack('>H', b[i:i+2])[0]; return b[i+2:i+2+n].decode('utf-8', 'replace'), i+2+n
def _rp(b, i, t):
    if t == 1: return Byte(struct.unpack('>b', b[i:i+1])[0]), i+1
    if t == 2: return Short(struct.unpack('>h', b[i:i+2])[0]), i+2
    if t == 3: return struct.unpack('>i', b[i:i+4])[0], i+4
    if t == 4: return Long(struct.unpack('>q', b[i:i+8])[0]), i+8
    if t == 5: return ('F', struct.unpack('>f', b[i:i+4])[0]), i+4
    if t == 6: return struct.unpack('>d', b[i:i+8])[0], i+8
    if t == 7:
        n = struct.unpack('>i', b[i:i+4])[0]; return ('BA', b[i+4:i+4+n]), i+4+n
    if t == 8: return _rs(b, i)
    if t == 9:
        et, n = struct.unpack('>bi', b[i:i+5]); i += 5; out = L(et)
        for _ in range(n): v, i = _rp(b, i, et); out.append(v)
        return out, i
    if t == 10:
        d = {}
        while True:
            tt = b[i]; i += 1
            if tt == 0: return d, i
            k, i = _rs(b, i); v, i = _rp(b, i, tt); d[k] = v
    if t == 11:
        n = struct.unpack('>i', b[i:i+4])[0]; return IntArr(struct.unpack('>%di' % n, b[i+4:i+4+4*n])), i+4+4*n
    if t == 12:
        n = struct.unpack('>i', b[i:i+4])[0]; return LongArr(struct.unpack('>%dq' % n, b[i+4:i+4+8*n])), i+4+8*n
    raise ValueError(t)
def loads(b):
    assert b[0] == 10; _, i = _rs(b, 1); v, _ = _rp(b, i, 10); return v
# поддержка float/bytearray при записи
_old_tag, _old_pay = tag, pay
def tag(v):
    if isinstance(v, tuple) and v[0] == 'F': return 5
    if isinstance(v, tuple) and v[0] == 'BA': return 7
    return _old_tag(v)
def pay(v):
    if isinstance(v, tuple) and v[0] == 'F': return struct.pack('>f', v[1])
    if isinstance(v, tuple) and v[0] == 'BA': return struct.pack('>i', len(v[1])) + v[1]
    t = tag(v)
    if t == 9: return struct.pack('>bi', v.t if len(v) else 0, len(v)) + b''.join(pay(x) for x in v)
    if t == 10: return b''.join(struct.pack('>b', tag(x)) + _s(k) + pay(x) for k, x in v.items()) + b'\0'
    return _old_pay(v)
def dumps(root): return b'\x0a' + _s('') + pay(root)
