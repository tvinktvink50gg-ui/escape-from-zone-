import json,os,subprocess,sys
G='/tmp/mc/game'; L=G+'/libraries'
v=json.load(open(G+'/v.json')); f=json.load(open(G+'/versions/1.20.1-forge-47.1.106/1.20.1-forge-47.1.106.json'))
cp=[]; seen=set()
for l in f['libraries']+v['libraries']:
    n=l['name'].split(':'); k=(n[0],n[1],n[3] if len(n)>3 else '')
    if 'natives-' in k[2] and k[2]!='natives-linux': continue
    if any(r.get('action')=='allow' and 'os' in r and r['os'].get('name')!='linux' for r in l.get('rules',[])): continue
    if k in seen: continue
    p=L+'/'+l['downloads']['artifact']['path']
    if os.path.exists(p): cp.append(p); seen.add(k)
    else: print('нет',p)
cp.append(G+'/versions/1.20.1/1.20.1.jar')
s=lambda x:x.replace('${library_directory}',L).replace('${classpath_separator}',':').replace('${version_name}','1.20.1')
jvm=[s(x) for x in f['arguments']['jvm']]
a=['/usr/lib/jvm/java-17-openjdk-amd64/bin/java','-Xmx2700m','-XX:+UseSerialGC','-Dstalnpc.clip=true',*jvm,'-cp',':'.join(cp),f['mainClass'],*f['arguments']['game'],'--version','x','--gameDir',G,'--assetsDir',G+'/assets','--assetIndex','5','--username','Tester','--uuid','00000000000000000000000000000001','--accessToken','0','--userType','legacy','--width','854','--height','480']
e=dict(os.environ); e.pop('JAVA_TOOL_OPTIONS',None); e.pop('_JAVA_OPTIONS',None); e['LIBGL_ALWAYS_SOFTWARE']='1'; e['MESA_GL_VERSION_OVERRIDE']='4.5COMPAT'
os.chdir(G); e['DISPLAY']=':9'; e['MESA_GL_VERSION_OVERRIDE']='4.5COMPAT'; e['MALLOC_ARENA_MAX']='2'; e['LP_NUM_THREADS']='2'; os.execvpe(a[0],a,e)
