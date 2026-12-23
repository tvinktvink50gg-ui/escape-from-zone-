import json,subprocess,sys,os; from concurrent.futures import ThreadPoolExecutor
def cli(*a):
    r=subprocess.run(['meshy',*a,'--output-schema','v1','--format','json','--no-update-check'],capture_output=True,text=True)
    try: return json.loads(r.stdout)
    except Exception: return dict(ok=False,error=r.stdout[-400:]+r.stderr[-400:])
Z=" Realistic photographic full body picture of one single creature from an abandoned radioactive exclusion zone in Eastern Europe, believable biology of a sick irradiated living being, clearly mutated but natural, muted natural colors, soft even studio light without hard shadows, plain light grey background, whole body in frame, nothing cropped. No spikes, no armor plates, no giant muscles, no fantasy, no sci-fi, no text."
QP=" Front three quarter view, standing calmly in neutral pose, all four legs straight and clearly separated from each other, head forward, mouth slightly open."
HP=" Front view, standing in A pose, arms away from the body, legs apart."
P={
'snork':"A former soldier who became a predator crawling on all fours: long strong arms with hands flat on the ground, bent powerful legs with bare long toed feet, back low and horizontal. His torn camouflage uniform and olive rubberized protective suit have shrunk and grown together with grey skin so fabric and flesh are one, the rubber hood has fused with the skull and covers the eyes, lower face bare with thin lips drawn back from teeth, calloused palms, long fingers, sores along seams of the cloth. No gas mask. Front three quarter view, standing on all fours, arms and legs clearly separated, head raised forward.",
'blind_dog':"A thin stray dog without eyes: smooth healed skin and scars where the eyes should be, slightly enlarged nose and big mobile ears, short dirty grey brown coat with bald patches, ribs visible, old burns."+QP,
'rat':"A huge sewer rat the size of a cat with true rat anatomy: long pointed snout, small round torn ears, whiskers, small black eyes, yellow incisors, hunched back, low body, pink clawed paws, long bare scaly tail. Greasy dark grey brown fur with bald patches, red sores and swollen lumps on the side."+QP,
'boar':"A big wild boar with coarse dark bristles and long mane on the back, bald burnt patches with scabs on the flank, one clouded eye, uneven overgrown yellow tusks, muddy legs with overgrown hooves."+QP,
'flesh':"A feral descendant of farm pigs: old plastic farm tag in the ear, asymmetrical swollen body, sagging folds of pale dirty skin with sparse bristles, big swollen drooping throat, one eye larger than the other, sores and veins, long overgrown hooves."+QP,
'wolf':"A large lean grey wolf with natural wolf anatomy, thick ragged grey brown winter coat, bald scarred patch on an enlarged back of the skull, pale milky eyes, torn ear, old burn scars on the shoulder, bushy tail."+QP,
'deer':"A tall red deer stag with too long thin legs, overgrown tangled antlers of uneven shape with moss, tumors on the neck, raw red skin around the mouth, patchy brown coat with bald spots, shaggy neck, clouded eyes."+QP,
'chimera':"A lynx that has grown to the size of a tiger: true big cat anatomy, tufted ears, short tail, very strong forelegs with large paws and long claws, patchy tawny grey spotted fur, one side of the muzzle has lost its skin and shows teeth, scars, pale yellow eyes, isolated on seamless plain light grey studio paper, nothing else in the picture."+QP,
'bloodsucker':"A tall lean ambush predator that used to be human: leathery skin with colour of wet bark, no hair, no nose, deep set small pale eyes, lower face stretched into a round muscular sucking mouth with small teeth and folds of skin, long arms with long clawed fingers, remains of trousers and a leather belt grown into the hips, bare feet."+HP,
'controller':"A former hospital patient with psychic abilities: heavily enlarged asymmetrical bald skull bulging backwards and to one side with thin translucent skin and swollen veins, tired calm face with pale eyes, long neck, thin body, faded stained hospital gown grown into the shoulders, worn trousers, leather restraint straps ingrown in the wrists, bare feet, isolated on seamless plain light grey studio paper, arms held away from the body."+HP,
'pseudogiant':"A worker who suffers from radiation gigantism and elephantiasis: enormous obese swollen man, soft oedema instead of muscles, no visible muscles, small deformed head sunk between massive sloping shoulders, thick swollen legs like pillars with hanging skin folds, long heavy swollen arms with big hands, huge sagging belly, folds of thick grey cracked skin, remains of blue worker overalls and a rope belt grown into the folds of skin, bare feet."+HP}
ST=json.load(open('state.json')) if os.path.exists('state.json') else {}
def save(): json.dump(ST,open('state.json','w'))
def art(k):
    s=ST.setdefault(k,{})
    if 'img' in s: return
    r=cli('text-to-image','create','--ai-model','nano-banana-pro','--prompt',P[k]+Z,'--aspect-ratio','1:1','--async')
    if not r.get('ok'): print(k,r.get('error')); return
    t=r['result']['submission']['task_id']; r=cli('text-to-image','wait',t,'--timeout','600'); d=cli('download','--resource','text-to-image','--task-id',t,'--kind','image','--output-dir','art_'+k); print(k,'рисунок',r.get('ok'),d.get('ok'),flush=True); s['img']=t; save()
def model(k):
    s=ST[k]; pose=[]
    if 'mod' not in s:
        r=cli('image-to-3d','create','--input-task-id',s['img'],'--model-type','standard','--should-texture','true','--enable-pbr','false','--target-formats','glb','--async','--data',json.dumps(dict(should_remesh=True,topology='triangle',target_polycount=14000)),*pose); print(k,'модель',r.get('ok'),str(r.get('error'))[:300],flush=True)
        if not r.get('ok'): return
        s['mod']=r['result']['submission']['task_id']; save()
    r=cli('image-to-3d','wait',s['mod'],'--timeout','1500'); q=cli('download','--resource','image-to-3d','--task-id',s['mod'],'--model-format','glb','--output',f'{k}.glb'); cli('download','--resource','image-to-3d','--task-id',s['mod'],'--asset','thumbnail.primary','--output',f'{k}.png'); print(k,'готово',r.get('ok'),q.get('ok'),flush=True)
if __name__=='__main__':
    f=dict(art=art,model=model)[sys.argv[1]]
    with ThreadPoolExecutor(6) as e: list(e.map(f,sys.argv[2:] or P))
    print(cli('balance')['result'])
