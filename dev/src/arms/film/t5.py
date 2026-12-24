from perform import *; import glob
gr=Grips(); arm=Arm('telnik')
for p in sorted(glob.glob('/tmp/perf/*.rest')):
    g=os.path.basename(p)[:-5]
    try: s=Perf(g,grips=gr,arm=arm)
    except Exception as e: print(g,'!!',e); continue
    for an in ('reload_tactical','reload_empty','bolt','reload_intro','reload_intro_empty','reload_loop','reload_loop_2','reload_end','switch_auto'):
        if an not in s.G.an: continue
        try: s.direct(an); D=s.scan(an); C=s.contacts(an,D); dev=np.linalg.norm(D['pa']-D['pa'][:,:1],axis=2).max(1); print(f"{g:8s} {an:16s} {D['L']:.2f}",' '.join(f"{'ПЛ'[c[0]]}:{c[4]} {c[1]/FPS:.2f}-{c[2]/FPS:.2f}" for c in C),'| уходят П %.0f Л %.0f см'%tuple(dev*100),'тяг',[(round(a,2),round(b,2)) for a,b,_ in s.wrp.get(an,[])],flush=True)
        except Exception as e: import traceback; print(g,an,'!!',repr(e)[:100],traceback.format_exc()[-300:])
