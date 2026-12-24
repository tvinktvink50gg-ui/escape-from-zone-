from perform import *
gr=Grips(); arm=Arm('telnik')
for g in sys.argv[1:] or sorted(os.path.basename(p)[:-5] for p in __import__('glob').glob('/tmp/perf/*.rest')):
    s=Perf(g,grips=gr,arm=arm)
    if 'bolt' not in s.G.sdf: print(g,'нет затвора'); continue
    p,d,Q=s.handle('bolt'); P=np.concatenate([q for n,(q,_,_) in s.G.parts.items() if GROUP.get(n,'body')=='bolt']); print(f"{g:9s} ручка {p.round(3)} торчит {d*1000:.0f} мм, точек {len(Q)}; затвор {P.min(0).round(3)} {P.max(0).round(3)} | корпус x {[round(float(v),3) for v in (min(q[:,0].min() for n,(q,_,_) in s.G.parts.items() if GROUP.get(n,'body')=='body'),max(q[:,0].max() for n,(q,_,_) in s.G.parts.items() if GROUP.get(n,'body')=='body'))]}")
