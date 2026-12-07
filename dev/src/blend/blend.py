"""Минимальный читатель .blend (новый заголовок BLENDER17-01): SDNA, блоки, структуры."""
import struct

class Blend:
    def __init__(self, path):
        d = self.d = open(path, 'rb').read()
        assert d[:7] == b'BLENDER'
        o = 17
        self.blocks = []
        while o < len(d):
            code = d[o:o + 4]
            sdna, old, ln, nr = struct.unpack('<iQqq', d[o + 4:o + 32])
            self.blocks.append((code, sdna, old, ln, nr, o + 32))
            o += 32 + ln
            if code == b'ENDB': break
        self.by_ptr = {}
        for b in self.blocks: self.by_ptr.setdefault(b[2], []).append(b)
        self.after = 0
        self._sdna()

    def _sdna(self):
        blk = [b for b in self.blocks if b[0] == b'DNA1'][0]
        d = self.d; o = blk[5]; base = blk[5]
        assert d[o:o + 4] == b'SDNA'; o += 4
        def align(x): return base + ((x - base + 3) & ~3)
        assert d[o:o + 4] == b'NAME'; o += 4
        n, = struct.unpack('<i', d[o:o + 4]); o += 4
        names = []
        for _ in range(n):
            e = d.index(b'\0', o); names.append(d[o:e].decode()); o = e + 1
        o = align(o); assert d[o:o + 4] == b'TYPE', d[o:o + 4]; o += 4
        n, = struct.unpack('<i', d[o:o + 4]); o += 4
        types = []
        for _ in range(n):
            e = d.index(b'\0', o); types.append(d[o:e].decode()); o = e + 1
        o = align(o); assert d[o:o + 4] == b'TLEN'; o += 4
        tlen = list(struct.unpack('<%dh' % n, d[o:o + 2 * n])); o = align(o + 2 * n)
        assert d[o:o + 4] == b'STRC'; o += 4
        n, = struct.unpack('<i', d[o:o + 4]); o += 4
        structs = []
        for _ in range(n):
            t, nf = struct.unpack('<hh', d[o:o + 4]); o += 4
            f = []
            for _ in range(nf):
                ft, fn = struct.unpack('<hh', d[o:o + 4]); o += 4
                f.append((types[ft], names[fn]))
            structs.append((types[t], f))
        self.names, self.types, self.tlen, self.structs = names, types, tlen, structs
        self.tsize = dict(zip(types, tlen))
        # смещения полей
        self.layout = {}
        for sname, fields in structs:
            off = 0; lay = {}
            for ft, fn in fields:
                ptr = fn.startswith('*') or fn.startswith('(*')
                base = fn.lstrip('*').split('[')[0].replace('(', '').replace(')', '')
                cnt = 1
                for part in fn.split('[')[1:]: cnt *= int(part.rstrip(']'))
                size = (8 if ptr else self.tsize[ft]) * cnt
                lay[base] = (off, ft, ptr, cnt, fn)
                off += size
            self.layout[sname] = lay

    def struct_of(self, blk):
        return self.structs[blk[1]][0]

    def get(self, blk_off, sname, field, idx=0):
        off, ft, ptr, cnt, fn = self.layout[sname][field]
        o = blk_off + off
        if ptr: return struct.unpack('<Q', self.d[o + 8 * idx:o + 8 * idx + 8])[0]
        fmt = {'int': 'i', 'short': 'h', 'char': 'b', 'float': 'f', 'double': 'd', 'uchar': 'B', 'int64_t': 'q', 'uint64_t': 'Q', 'int8_t': 'b', 'uint8_t': 'B', 'int16_t': 'h', 'int32_t': 'i', 'uint32_t': 'I', 'ushort': 'H'}.get(ft)
        if fmt is None: return o   # вложенная структура — вернуть смещение
        if cnt == 1: return struct.unpack('<' + fmt, self.d[o:o + struct.calcsize(fmt)])[0]
        if ft == 'char': return self.d[o:o + cnt].split(b'\0')[0].decode('utf-8', 'replace')
        return struct.unpack('<%d%s' % (cnt, fmt), self.d[o:o + cnt * struct.calcsize(fmt)])

    def deref(self, ptr):
        l = self.by_ptr.get(ptr)
        if not l: return None
        for b in l:
            if b[5] >= self.after: return b
        return l[0]

    def data(self, ptr):
        b = self.deref(ptr)
        return None if b is None else self.d[b[5]:b[5] + b[3]]

    def of_code(self, code):
        return [b for b in self.blocks if b[0] == code]
