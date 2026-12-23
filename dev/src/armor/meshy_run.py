import json,subprocess,sys,os; from concurrent.futures import ThreadPoolExecutor
def cli(*a):
    r=subprocess.run(['meshy',*a,'--output-schema','v1','--format','json','--no-update-check'],capture_output=True,text=True)
    try: return json.loads(r.stdout)
    except Exception: return dict(ok=False,error=r.stdout[-400:]+r.stderr[-400:])
Z=" Empty garment alone, worn by nobody, no person, no mannequin, no head, no arms, but standing upright in worn shape as if around an invisible torso, front three quarter view, whole object in frame, realistic photographic product shot, worn dirty used fabric with stitching, straps and scratches, soft even studio light without hard shadows, seamless plain light grey background, no text, no logos, no flags."
P={
'kora':"A thin light concealable soft body armor vest in faded black nylon, simple flat front and back panels, wide shoulder straps, side velcro straps, no pouches.",
'carrier':"A minimalist modern plate carrier in olive green cordura with laser cut MOLLE webbing, hard plate front and back, thin shoulder straps, slim cummerbund, three rifle magazine pouches on the belly.",
'assault':"A heavy army assault body armor in ranger green: thick plate vest with high neck collar, rounded shoulder guards, groin protector flap, wide armored cummerbund, magazine pouches, grenade pouch and radio pouch.",
'old':"An old soviet era army flak vest in faded khaki canvas, rows of overlapping square fabric pockets with plates inside, wide shoulder straps, buckles on the sides, torn edges.",
'scrap':"A homemade stalker body armor: brown leather vest with riveted scrap steel plates, chain links, a piece of road sign metal, rope and duct tape, leather belts, rusty.",
'rig':"A light armored chest rig in coyote brown: small plate bag on the chest, many magazine pouches, medical pouch with a plain strap, dump pouch, wide padded shoulder harness with crossed back straps.",
'sapper':"An extra heavy bomb disposal style torso armor in dark olive: massive thick segmented front plate, very high armored collar, thick layered shoulder and upper arm guards, long segmented belly and groin plates."}
CR='A military airdrop supply crate on a pallet: rugged olive drab composite container with steel corner frames, ribbed walls, big latches, cargo straps and netting over the lid, folded parachute harness rings on top, orange smoke canister clipped to the side, scratches and mud, closed lid, front three quarter view, whole object in frame, realistic photographic product shot, soft even studio light without hard shadows, seamless plain light grey background, no text, no logos.'
P['crate']=CR
ST=json.load(open('state.json')) if os.path.exists('state.json') else {}
def save(): json.dump(ST,open('state.json','w'))
def art(k):
    s=ST.setdefault(k,{})
    if 'img' in s: return
    r=cli('text-to-image','create','--ai-model','nano-banana-2','--prompt',P[k]+('' if k=='crate' else Z),'--aspect-ratio','1:1','--async')
    if not r.get('ok'): print(k,r.get('error')); return
    t=r['result']['submission']['task_id']; s['img']=t; save(); r=cli('text-to-image','wait',t,'--timeout','600'); d=cli('download','--resource','text-to-image','--task-id',t,'--kind','image','--output-dir','art_'+k); print(k,r.get('ok'),d.get('ok'),flush=True)
def model(k):
    s=ST[k]
    if 'mod' not in s:
        r=cli('image-to-3d','create','--input-task-id',s['img'],'--model-type','standard','--should-texture','true','--enable-pbr','false','--target-formats','glb','--async','--data',json.dumps(dict(should_remesh=True,topology='triangle',target_polycount=9000))); print(k,r.get('ok'),str(r.get('error'))[:300],flush=True)
        if not r.get('ok'): return
        s['mod']=r['result']['submission']['task_id']; save()
    r=cli('image-to-3d','wait',s['mod'],'--timeout','1500'); q=cli('download','--resource','image-to-3d','--task-id',s['mod'],'--model-format','glb','--output',f'{k}.glb'); print(k,'готово',r.get('ok'),q.get('ok'),flush=True)
if __name__=='__main__':
    with ThreadPoolExecutor(4) as e: list(e.map(dict(art=art,model=model)[sys.argv[1]],sys.argv[2:] or P))
    print(cli('balance')['result'])
