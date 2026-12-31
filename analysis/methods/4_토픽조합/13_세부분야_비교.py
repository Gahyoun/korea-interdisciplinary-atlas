from base import *
import itertools
d=duckdb.connect(DB,read_only=True); SB=json.load(open(H+'/sub.json')); nm=lambda s:SB[s][0]
z=d.execute("select f1||y k,sf1||y k2,case when zs>=1 then 1 when zs<=-1 then 0 end g,p10::int,p1::int from sc where y<=2023 and p1 is not null and type='article' and (zs>=1 or zs<=-1)").fetchall(); g=np.array([x[2] for x in z])
for kk in(0,1):
    ks,k=np.unique([x[kk] for x in z],return_inverse=True)
    for j,t in((3,'10%'),(4,'1%')):
        v=np.array([x[j] for x in z],float); na,nb=np.bincount(k,g==1),np.bincount(k,g==0); ma=np.bincount(k,v*(g==1))/np.maximum(na,1); mb=np.bincount(k,v*(g==0))/np.maximum(nb,1); ok=(na>0)&(nb>0); w=na*ok/na[ok].sum(); df=(w*(ma-mb)).sum(); se=np.sqrt((w**2*(ma*(1-ma)/np.maximum(na,1)+mb*(1-mb)/np.maximum(nb,1))).sum())
        print(['분야×연도','세부분야×연도'][kk],t,'드묾 전체',int((g==1).sum()),int(v[g==1].sum()),round(100*v[g==1].mean(),2),'| 맞춘 드묾',round(100*(w*ma).sum(),2),'맞춘 흔함',round(100*(w*mb).sum(),2),'차이',round(100*df,2),'구간',round(100*(df-1.96*se),2),round(100*(df+1.96*se),2),'칸에 남은 드묾',int(na[ok].sum()))
eng=[k for k,v in FID.items() if F[v]=='공학'][0]
print('공학 안 세부분야끼리'); 
for r in d.execute(f"select least(sf1,sf2) a,greatest(sf1,sf2) b,any_value(po),any_value(pe),any_value(zs) s from sc where f1='{eng}' and f2='{eng}' group by 1,2 order by 3 desc").fetchall()[:12]: print(r[2],round(r[3],1),round(r[4],2),nm(r[0]),'×',nm(r[1]))
print('공학 안 드묾'); 
for r in d.execute(f"select sf1,sf2,po,pe,zs from sp where sf1<sf2 and sf1 like '{eng}%' and sf2 like '{eng}%' and zs>=1 order by zs desc").fetchall(): print(r[2],round(r[3],1),round(r[4],2),nm(r[0]),'×',nm(r[1]))
q=d.execute(f"attach '{R}/run/atlas.duckdb' as a (read_only)") and d.execute("select z.y,w.title,z.c,z.fwci,z.s2,z.n,z.zs,z.pe,z.po,z.t1,z.t2,z.sf1,z.sf2,x.sf,z.f1=z.f2 from sc z join a.w w using(wid) left join cand x using(wid) where z.y<=2023 and z.zs>=1 and z.n<=3 and z.p1 and z.s2>=.2 order by z.zs desc").fetchall()
for i,r in enumerate(q,1): print(i,r[0],'c',r[2],'fw',round(r[3]),'s2',round(r[4],2),'n',r[5],'S',round(r[6],1),f'{r[8]}/{r[7]:.0f}','26S',None if r[13] is None else round(r[13],1),'|',r[1][:95],'|',nm(r[11]),':',TN[r[9]],'×',nm(r[12]),':',TN[r[10]])
