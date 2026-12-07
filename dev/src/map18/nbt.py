import struct,gzip
def _s(s): b=s.encode(); return struct.pack('>H',len(b))+b
class L(list):
    def __init__(s,t,v): super().__init__(v); s.t=t
def tag(v):
    if isinstance(v,bool): return 1
    if isinstance(v,int): return 3
    if isinstance(v,float): return 6
    if isinstance(v,str): return 8
    if isinstance(v,L): return 9
    if isinstance(v,dict): return 10
    raise TypeError(v)
def pay(v):
    t=tag(v)
    if t==1: return struct.pack('>b',int(v))
    if t==3: return struct.pack('>i',v)
    if t==6: return struct.pack('>d',v)
    if t==8: return _s(v)
    if t==9: return struct.pack('>bi',v.t,len(v))+b''.join(pay(x) for x in v)
    if t==10: return b''.join(struct.pack('>b',tag(x))+_s(k)+pay(x) for k,x in v.items())+b'\0'
def save(path,root):
    with gzip.open(path,'wb') as f: f.write(b'\x0a'+_s('')+pay(root))
