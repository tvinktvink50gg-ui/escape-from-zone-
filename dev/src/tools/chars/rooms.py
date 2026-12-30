import struct,gzip
def s(x): b=x.encode(); return struct.pack('>H',len(b))+b
def pos(x,y,z): v=((x&0x3FFFFFF)<<38)|((z&0x3FFFFFF)<<12)|(y&0xFFF); return v-(1<<64) if v>>63 else v
def room(p,k,n): return b'\4'+s('p')+struct.pack('>q',pos(*p))+b'\x08'+s('n')+s(n)+b'\x08'+s('k')+s(k)+b'\x08'+s('c')+s('')+b'\x01'+s('a')+b'\0'+b'\x0c'+s('o')+struct.pack('>i3q',3,*[-(1<<63)]*3)+b'\0'
R=[((54,180,66),'k1','Железная'),((60,180,66),'k2','Двойная'),((66,180,66),'k3','Карта'),((70,180,66),'k1','Доски')]
b=b'\x0a'+s('')+b'\x0a'+s('data')+b'\x09'+s('l')+b'\x0a'+struct.pack('>i',len(R))+b''.join(room(*r) for r in R)+b'\0'+b'\x03'+s('DataVersion')+struct.pack('>i',3465)+b'\0'
open('/home/claude/cli/gamec/saves/chars/data/stalloot_rooms.dat','wb').write(gzip.compress(b))
