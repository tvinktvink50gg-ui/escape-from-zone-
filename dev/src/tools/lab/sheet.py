# sheet.py <имя> <столбцов> "подпись|ключ=зн;ключ=зн" … — кадры застывших состояний stalarms (config/stalarms-dev.properties) → /tmp/<имя>.jpg
import sys,subprocess,time,os
D='/home/claude/cli/game/config/stalarms-dev.properties'; name,cols=sys.argv[1],int(sys.argv[2]); fs=[]
env=dict(os.environ,DISPLAY=':9')
base=os.environ.get('BASE','')
for i,a in enumerate(sys.argv[3:]):
    lab,kv=a.split('|'); open(D,'w').write('\n'.join((base+';'+kv).split(';'))+'\n'); time.sleep(1.5)
    f=f'/tmp/sh_{i}.jpg'; subprocess.run(['import','-window','root','-resize','640x','-gravity','South',f],env=env)
    subprocess.run(['convert',f,'-gravity','NorthWest','-pointsize','22','-fill','yellow','-stroke','black','-annotate','+8+30',lab,f]); fs.append(f)
os.remove(D)
subprocess.run(['montage',*fs,'-tile',f'{cols}x','-geometry','480x+3+3',f'/tmp/{name}.jpg'])
