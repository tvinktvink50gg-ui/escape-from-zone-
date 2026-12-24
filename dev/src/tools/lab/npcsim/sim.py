"""Симуляция: задания игре + запись экрана + раскадровка.
sim.py run <имя> <сек записи> — задание jobs/<имя>.json, запись rec/<имя>.mp4, журнал rec/<имя>.txt
sim.py strip <имя> <с> <до> <шаг> <столбцов> [ширина] [x,y,w,h] — раскадровка в rec/<имя>_s.jpg"""
import sys,os,json,time,subprocess,shutil,glob
S='/home/claude/sim'; G='/tmp/mc/game'; os.makedirs(S+'/rec',exist_ok=True); LOG=G+'/logs/latest.log'
def fps(): 
    try: return open(G+'/stalcam/out/state.txt').read().replace('\n',' ')
    except Exception: return ''
if sys.argv[1]=='run':
    n,sec=sys.argv[2],int(sys.argv[3]); st=os.path.getsize(LOG)
    p=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','x11grab','-framerate','20','-draw_mouse','0','-video_size','854x480','-i',':9','-t',str(sec),'-c:v','libx264','-preset','ultrafast','-crf','23',f'{S}/rec/{n}.mp4'])
    open(G+'/stalcam/in/'+n+'.tmp','w').write(open(f'{S}/jobs/{n}.json').read()); os.replace(G+'/stalcam/in/'+n+'.tmp',G+'/stalcam/in/'+n+'.json')
    t0=time.time(); p.wait()
    b=open(LOG,'rb').read()[st:].decode('utf8','replace'); open(f'{S}/rec/{n}.txt','w').write(b)
    print(n,'готово',round(time.time()-t0),fps(), 'исключений:',b.count('Exception'))
else:
    n,a,b,st,c=sys.argv[2],float(sys.argv[3]),float(sys.argv[4]),float(sys.argv[5]),int(sys.argv[6]); w=int(sys.argv[7]) if len(sys.argv)>7 else 480
    cr='crop=%s:%s:%s:%s,'%tuple(sys.argv[8].split(',')[i] for i in (2,3,0,1)) if len(sys.argv)>8 else ''
    r=-(-int((b-a)/st+.999)//c)
    subprocess.run(['ffmpeg','-loglevel','error','-y','-ss',str(a),'-to',str(b),'-i',f'{S}/rec/{n}.mp4','-vf',f'{cr}fps=1/{st},scale={w}:-2,tile={c}x{r}','-frames:v','1','-q:v','3',f'{S}/rec/{n}_s.jpg']); print(f'{S}/rec/{n}_s.jpg')
