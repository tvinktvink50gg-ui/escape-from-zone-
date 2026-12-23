import gzip,struct,sys
def rd(b):
    o=[0]
    def u(f,n): v=struct.unpack('>'+f,b[o[0]:o[0]+n])[0]; o[0]+=n; return v
    def s(): n=u('H',2); v=b[o[0]:o[0]+n].decode('utf8','replace'); o[0]+=n; return v
    def p(t):
        if t==1: return u('b',1)
        if t==2: return u('h',2)
        if t==3: return u('i',4)
        if t==4: return u('q',8)
        if t==5: return u('f',4)
        if t==6: return u('d',8)
        if t==7: n=u('i',4); o[0]+=n; return b[o[0]-n:o[0]]
        if t==8: return s()
        if t==9: k=u('b',1); n=u('i',4); return [p(k) for _ in range(n)]
        if t==10:
            d={}
            while 1:
                k=u('b',1)
                if k==0: return d
                n=s(); d[n]=p(k)
        if t==11: return [u('i',4) for _ in range(u('i',4))]
        if t==12: return [u('q',8) for _ in range(u('i',4))]
    t=u('b',1); s(); return p(t)
def pos(v): v&=(1<<64)-1; f=lambda x,n: x-(1<<n) if x>>(n-1) else x; return f(v>>38,26),f(v&0xfff,12),f((v>>12)&0x3ffffff,26)
def load(f): return rd(gzip.open(f).read())
