# поверхность одежды (camo) из готовой сетки игры → w/gear/bodysurf.npz (вместо ext.py, без MakeHuman)
import struct,numpy as np
b=open('/home/claude/gz/dev/src/face/pkg/assets/stalface/body/camo.bin','rb').read(); m,n,c,s,g=struct.unpack('>iiiii',b[:20])
A=np.frombuffer(b,'>f4',(c)*14,20).reshape(-1,14).astype(np.float32); B=np.frombuffer(b,'>f4',(s)*14,20+c*14*4).reshape(-1,14).astype(np.float32); A=np.vstack([A,B])
V=A[:,:3]*16; N=A[:,5:8]; W=np.zeros((len(A),6),np.float32); i=np.arange(len(A)); W[i,A[:,9].astype(int)]+=1-A[:,10]; W[i,A[:,8].astype(int)]+=A[:,10]
np.savez('/home/claude/w/gear/bodysurf.npz',V=V,N=N,W=W)
k=np.zeros((213,240,240),np.float16)+9; np.savez_compressed('/home/claude/w/gear/env.npz',d=k,info=np.zeros((15,6,3)))
