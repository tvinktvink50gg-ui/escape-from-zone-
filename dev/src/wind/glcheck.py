import ctypes as C, re, sys
egl=C.CDLL('libEGL.so.1'); gl=C.CDLL('libGL.so.1')
egl.eglGetProcAddress.restype=C.c_void_p
gpd=C.CFUNCTYPE(C.c_void_p,C.c_uint,C.c_void_p,C.c_void_p)(egl.eglGetProcAddress(b'eglGetPlatformDisplayEXT'))
dpy=gpd(0x31DD,None,None)
egl.eglInitialize.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p]
print('init',egl.eglInitialize(dpy,None,None))
egl.eglBindAPI(0x30A2)
cfg=C.c_void_p(); n=C.c_int()
egl.eglChooseConfig.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_int,C.c_void_p]
attr=(C.c_int*3)(0x3040,0x0008,0x3038)
egl.eglChooseConfig(dpy,attr,C.byref(cfg),1,C.byref(n))
ca=(C.c_int*7)(0x3098,3,0x30FB,3,0x30FD,1,0x3038)
egl.eglCreateContext.restype=C.c_void_p; egl.eglCreateContext.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p]
ctx=egl.eglCreateContext(dpy,cfg,None,ca); print('ctx',ctx)
egl.eglMakeCurrent.argtypes=[C.c_void_p,C.c_void_p,C.c_void_p,C.c_void_p]
print('cur',egl.eglMakeCurrent(dpy,None,None,ctx))
def P(name,res,*args):
    f=C.CFUNCTYPE(res,*args)(egl.eglGetProcAddress(name)); return f
glCreateShader=P(b'glCreateShader',C.c_uint,C.c_uint)
glShaderSource=P(b'glShaderSource',None,C.c_uint,C.c_int,C.POINTER(C.c_char_p),C.c_void_p)
glCompileShader=P(b'glCompileShader',None,C.c_uint)
glGetShaderiv=P(b'glGetShaderiv',None,C.c_uint,C.c_uint,C.POINTER(C.c_int))
glGetShaderInfoLog=P(b'glGetShaderInfoLog',None,C.c_uint,C.c_int,C.c_void_p,C.c_char_p)
base=sys.argv[1]
def load(rel):
    s=open(rel).read()
    return re.sub(r'#import <sodium:([^>]+)>',lambda m:load(base+'/assets/sodium/shaders/'+m.group(1)),s)
for defs in [['USE_VERTEX_COMPRESSION','VERT_POS_SCALE (1.0/2048.0)','VERT_POS_OFFSET (-8.0)','VERT_TEX_SCALE (1.0/32768.0)','USE_FOG','USE_FRAGMENT_DISCARD'],[ 'USE_FOG']]:
    src=load(sys.argv[2])
    lines=src.split('\n'); hdr=lines[0]; body='\n'.join(lines[1:])
    full=hdr+'\n'+''.join('#define %s\n'%d for d in defs)+body
    sh=glCreateShader(0x8B31); s=C.c_char_p(full.encode())
    glShaderSource(sh,1,C.byref(s),None); glCompileShader(sh)
    ok=C.c_int(); glGetShaderiv(sh,0x8B81,C.byref(ok)); buf=C.create_string_buffer(8000); glGetShaderInfoLog(sh,8000,None,buf)
    print(defs[0],'OK' if ok.value else 'FAIL',buf.value.decode()[:2000])
