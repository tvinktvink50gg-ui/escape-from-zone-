import os,re,subprocess,sys
# собирается ли шейдер мира вместе с фонарями stalrefit и ветром; аргумент — папка распакованного embeddium
S=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))+'/'; G=S+'graf/'
E=(sys.argv[1] if len(sys.argv)>1 else '/tmp/emb')+'/assets/'
P=open(G+'src/ru/tvink/stalgraf/Patch.java').read(); SP=open(S+'refit/'+subprocess.getoutput(f"cd {S}refit && find . -name Spot.java")).read()
tb=lambda t,n:re.search(n+r' = """\n(.*?)"""',t,re.S).group(1)
VERT=tb(P,'VERT'); FR=tb(SP,'FRAG'); air=open(G+'res/assets/stalgraf/shaders/air.glsl').read(); noi=open(G+'res/assets/stalgraf/shaders/noise.glsl').read(); wor=open(G+'res/assets/stalgraf/shaders/world.glsl').read()
def sw(s,a,b):
    assert a in s,a; return s.replace(a,b,1)
def graf(s,v):
    if v:
        s=sw(s,"void main() {",noi+air+VERT+"\nvoid main() {"); m=s.index("void main() {"); h,b=s[:m],s[m:]; b=sw(b,"_vert_init();","_vert_init();\n sg_vert();"); b=sw(b,"gl_Position =","sg_Pos = position; sg_air();\n gl_Position ="); return h+b
    s=sw(s,"void main() {",noi+air+wor+"\nvoid main() {"); m=s.rindex("void main() {"); h,b=s[:m],s[m:]
    b=sw(b,"texture(u_BlockTex, v_TexCoord, v_MaterialMipBias)","sg_base(v_TexCoord, v_MaterialMipBias)")
    b=sw(b,"v_FragDistance, u_FogColor, u_FogStart, u_FogEnd);","(sg_On.x > 0.5 ? -1.0e9 : v_FragDistance), u_FogColor, u_FogStart, u_FogEnd);\n fragColor = sg_final(fragColor, v_FragDistance);"); return h+b
def spot(s,v):
    if v:
        a="v_Color = _vert_color *"; assert a in s and "out vec4 v_Color;" in s and "vec4(position, 1.0)" in s
        return s.replace("out vec4 v_Color;","out vec4 v_Color;\nout vec4 v_StalRaw;\nout vec3 v_StalPos;").replace(a,"v_StalRaw = _vert_color; v_StalPos = position;\n "+a)
    a="#ifdef USE_VANILLA_COLOR_FORMAT"; z="fragColor = _linearFog("; assert a in s and z in s and "in vec4 v_Color;" in s
    return s.replace("in vec4 v_Color;","in vec4 v_StalRaw;\nin vec3 v_StalPos;\nin vec4 v_Color;").replace("void main() {",FR+"\nvoid main() {").replace(a,"vec3 stalBase = diffuseColor.rgb * v_StalRaw.rgb;\n"+a,1).replace(z,"#ifndef USE_VANILLA_COLOR_FORMAT\n stalBase *= v_StalRaw.a;\n#endif\n if (st_N > 0) diffuseColor.rgb += stalBase * stal_spot(v_StalPos);\n "+z)
def imp(s): return re.sub(r'#import <(\w+):(.*?)>',lambda m:imp(open(E+m[1]+'/shaders/'+m[2]).read()),s)
ok=0
for w in ('emb','wind'):
  V=open(E+'sodium/shaders/blocks/block_layer_opaque.vsh' if w=='emb' else S+'wind/shader/block_layer_opaque.vsh').read(); F=open(E+'sodium/shaders/blocks/block_layer_opaque.fsh').read()
  for order in ((graf,),(spot,graf),(graf,spot)):
    for comp in (1,0):
      for d in ('','#define USE_FRAGMENT_DISCARD\n'):
        fs=[]
        for v,t,x in ((1,V,'vert'),(0,F,'frag')):
            for o in order: t=o(t,v)
            t=imp(t); n=t.index('\n')+1
            dd='#define USE_FOG\n#define USE_FOG_SMOOTH\n'+('#define USE_VERTEX_COMPRESSION\n' if comp else '#define USE_VANILLA_COLOR_FORMAT\n')+'#define VERT_POS_SCALE 0.00048828125\n#define VERT_POS_OFFSET -8.0\n#define VERT_TEX_SCALE 0.000030517578125\n'+d
            p='/tmp/glt.'+x; open(p,'w').write(t[:n]+dd+t[n:]); fs.append(p)
        r=subprocess.run(['glslangValidator','-l',*fs],capture_output=True,text=True); bad='ERROR' in r.stdout
        print(w,[o.__name__ for o in order],comp,bool(d),'BAD' if bad else 'ok'); 
        if bad: print(r.stdout[:900])
