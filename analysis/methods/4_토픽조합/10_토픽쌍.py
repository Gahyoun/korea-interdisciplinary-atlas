from base import *
import collections,time
t=time.time(); c=con(); out={}
for s2 in(.1,.2):
    rows=c.execute(f"select t1,f1,t2,f2,count(*) from core where f1<>f2 and s2>={s2} group by all").fetchall()
    ix,a,b,fo,r,cc=fit_topics(rows); chk=sum(a[ix[x[0]]]*b[ix[x[2]]] for x in rows)
    fb=np.bincount(fo,b,26); print(s2,'편',int(r.sum()),'토픽',len(ix),'행합 오차',np.abs(a*(b.sum()-fb[fo])-r).max().round(6),round(time.time()-t,1),'s')
    N=collections.Counter()
    for t1,f1,t2,f2,n in rows: N[tuple(sorted((t1,t2)))]+=n
    out[s2]={k:(n,a[ix[k[0]]]*b[ix[k[1]]]+a[ix[k[1]]]*b[ix[k[0]]]) for k,n in N.items()}
sf=FS(raw(c)); FP={(i,j):s for i,j,s in zip(*iu,sf)}
P=[(k,n,e,-np.log2((n+5)/(e+5))) for k,(n,e) in out[.1].items()]
tot=sum(p[1] for p in P); print('쌍',len(P),'편',tot)
for cut in(-1,-2,-3): q=[p for p in P if p[3]<=cut]; print('S<=',cut,len(q),'쌍',sum(p[1] for p in q),'편',round(100*sum(p[1] for p in q)/tot,1),'%')
print('S>=1',sum(p[3]>=1 for p in P),' 관측 1편뿐인 쌍',sum(p[1]==1 for p in P),' 3편 이하',sum(p[1]<=3 for p in P),sum(p[1] for p in P if p[1]<=3),'편')
P.sort(key=lambda p:-p[1]); 
for k,n,e,s in P[:25]: print(n,round(e,1),round(s,2),TN[k[0]],'×',TN[k[1]],'| S(0.20)',round(-np.log2((out[.2].get(k,(0,0))[0]+5)/(out[.2].get(k,(0,0))[1]+5)),2))
