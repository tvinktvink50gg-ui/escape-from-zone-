# zoom.py <имя> <столбцов> <обрезка WxH+X+Y> "подпись|…" — то же, что sheet, но крупно
import sys,subprocess,time,os
D='/home/claude/cli/game/config/stalarms-dev.properties'; name,cols,crop=sys.argv[1],int(sys.argv[2]),sys.argv[3]; fs=[]
env=dict(os.environ,DISPLAY=':9'); base=os.environ.get('BASE','')
for i,a in enumerate(sys.argv[4:]):
    lab,kv=a.split('|'); open(D,'w').write('\n'.join((base+';'+kv).split(';'))+'\n'); time.sleep(1.5)
    f=f'/tmp/zm_{i}.jpg'; subprocess.run(['import','-window','root','-crop',crop,'+repage',f],env=env)
    subprocess.run(['convert',f,'-pointsize','22','-fill','yellow','-annotate','+8+24',lab,f]); fs.append(f)
os.remove(D); subprocess.run(['montage',*fs,'-tile',f'{cols}x','-geometry','+3+3',f'/tmp/{name}.jpg'])
