from perform import *
for a in sys.argv[1:]:
    g,an=a.split(':'); s=Perf(g); D=s.scan(an); dev=np.linalg.norm(D['pa']-D['pa'][:,:1],axis=2); print(g,an,D['n'])
    for f in range(0,D['n']): print(f"{f/FPS:.2f}",' '.join(f"{k}:{D['off'][k][f]*100:5.1f}" for k in D['off'] if k!='body'),'dev П %.0f Л %.0f'%(dev[0,f]*100,dev[1,f]*100), ' '.join(f"{k} П{s.near(D,k,0,f)*100:.0f} Л{s.near(D,k,1,f)*100:.0f}" for k in D['off'] if k!='body'))
    print(s.contacts(an,D))
