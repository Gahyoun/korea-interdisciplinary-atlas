# 드문 결합 = 같은 저자 수 안에서 s가 상위 5%(또는 10%) + 조합의 기대 편수 5편 이상 + 관측 편수가 기대값의 우연 범위(포아송 95%)보다 적음
# 저자 수(논문의 연구 규모)마다 기준 surprisal을 정하고, 각 논문이 기준에서 몇 비트 벌어지는지 계산함.
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+'/../5_집합크기_정규화']
from kset import *
from multiprocessing import Pool
from scipy.stats import poisson
B=[1,2,3,4,5,6,8,11,16,26]; BN=['1','2','3','4','5','6–7','8–10','11–15','16–25','26 이상']; H_=os.path.dirname(os.path.abspath(__file__))
def matched(a,b,v,key):  # 비교 집단 b를 a의 (분야·연도·저자 수) 구성에 맞춤
    _,k=np.unique(key,return_inverse=True); m=k.max()+1; na,nb=np.bincount(k[a],minlength=m),np.bincount(k[b],minlength=m); ra=np.bincount(k[a],v[a],m)/np.maximum(na,1); rb=np.bincount(k[b],v[b],m)/np.maximum(nb,1); ok=(na>0)&(nb>0); w=na*ok/na[ok].sum(); df=(w*(ra-rb)).sum(); se=np.sqrt((w**2*(ra*(1-ra)/np.maximum(na,1)+rb*(1-rb)/np.maximum(nb,1))).sum()); return [round(100*float(z),2) for z in((w*ra).sum(),(w*rb).sum(),df,df-1.96*se,df+1.96*se)]+[round(float(na[ok].sum()/na.sum()),3)]
def prep(thr):
    d=db(); L=load(d,thr); I=np.array([x[0] for x in L]); d.execute(f"create table cite as select replace(id,'https://openalex.org/','') wid,cited_by_count c,fwci,citation_normalized_percentile.is_in_top_1_percent::int p1,citation_normalized_percentile.is_in_top_10_percent::int p10 from read_parquet('{R}/oa/cite/*.parquet',union_by_name=true)")
    Z=d.execute("select i,wid,team,y,f1,type,c,fwci,p1,p10 from a.core left join cite using(wid)").fetchnumpy(); pos=np.full(int(Z['i'].max())+1,-1); pos[Z['i']]=np.arange(len(Z['i'])); pi=pos[I]; f=lambda c:np.ma.filled(np.ma.asarray(Z[c][pi]).astype(float),np.nan)
    allteam=np.bincount(np.digitize(np.asarray(Z['team']),B)-1,minlength=10); return L,dict(wid=np.asarray(Z['wid'])[pi].astype(str),team=np.asarray(Z['team'])[pi],y=np.asarray(Z['y'])[pi],f1=np.asarray(Z['f1'])[pi].astype(str),ty=np.asarray(Z['type'])[pi].astype(str),c=f('c'),fwci=f('fwci'),p1=f('p1'),p10=f('p10')),allteam
def measure(L,g,k,team,al=5):
    pick=[]; 
    for x in L:
        b={}
        for t in x[1]:
            c=g(t['f'],t['sf'])
            if c not in b or t['s']>b[c][1]: b[c]=(t['t'],t['s'])
        pick.append(sorted(b.items()))
    id=np.array([j for j,p in enumerate(pick) if len(p)==k]); cl=sorted({c for p in pick for c,_ in p}); ix={c:i for i,c in enumerate(cl)}; K=len(cl); sets=[tuple(ix[c] for c,_ in pick[j]) for j in id]
    X,O,n,_=arr(sets,K,k); E=fit1(n,O.sum(),k)[X].prod(1); s_=-np.log2((O+al)/(E+al))/(k-1); u={tuple(x):i for i,x in enumerate(X)}; q=np.array([u[t] for t in sets]); s=s_[q]; m=np.digitize(team[id],B)-1; last=9
    if k==3: m[m==9]=8; last=8
    cnt=np.bincount(m,minlength=10); base=np.bincount(m,s,10)/np.maximum(cnt,1); up=np.empty(len(s))
    for b in range(last+1):
        z=np.sort(s[m==b])
        if len(z): up[m==b]=(len(z)-np.searchsorted(z,s[m==b]-1e-12))/len(z)
    lo,hi=(-np.log2((poisson.ppf(p,E)+al)/(E+al))/(k-1) for p in(.975,.025)); return dict(id=id,s=s,m=m,cnt=cnt,base=base,up=up,E=E[q],O=O[q],lo=lo[q],hi=hi[q],pick=pick,cl=cl)
def cite_rows(M,D,tag):
    id=M['id']; el=~np.isnan(D['p10'][id])&(D['y'][id]<=2023)&(D['ty'][id]=='article'); jud=(M['E']>=5)&(M['s']>M['hi']); key=np.array([f'{a}{b}|{c}' for a,b,c in zip(D['f1'][id],D['y'][id],M['m'])]); out=[]; o=(M['up']>.5)&el; raw=M['s']*(2 if M['k']==3 else 1)
    for nm,a,b in(('저자 수 안 상위 5%',(M['up']<=.05)&jud&el,o),('저자 수 안 상위 10%',(M['up']<=.1)&jud&el,o),('S≥1과 S≤−1',(raw>=1)&el,(raw<=-1)&el)):
        if a.sum()<20: continue
        for c in('p10','p1'): v=np.nan_to_num(D[c][id]); out.append(tag+[nm,'상위 10%' if c=='p10' else '상위 1%',int(a.sum()),int(v[a].sum()),round(100*float(v[a].mean()),2)]+matched(a,b,v,key))
    return out
def main_job(nm):
    L,D,allteam=prep(.1); g=LV[nm]; rng=np.random.default_rng(7); T=[];C=[];J=[];Dc=[]; import pyarrow as pa,pyarrow.parquet as pq
    for k in(2,3):
        M=measure(L,g,k,D['team']); M['k']=k; id,s,m=M['id'],M['s'],M['m']; st=np.array([a+str(b) for a,b in zip(D['f1'][id],D['y'][id])]); _,sc=np.unique(st,return_inverse=True); res=s-(np.bincount(sc,s)/np.bincount(sc))[sc]; od=np.argsort(sc,kind='stable'); pm=[]; cn=np.maximum(M['cnt'],1)
        for _ in range(200): r=np.lexsort((rng.random(len(sc)),sc)); mm=np.empty_like(m); mm[od]=m[r]; pm.append(np.bincount(mm,res,10)/cn)
        lo,hi=np.percentile(pm,[2.5,97.5],0); dv=np.bincount(m,res,10)/cn; sd=np.sqrt(np.maximum(np.bincount(m,(s-M['base'][m])**2,10)/cn,0)); at=allteam.copy(); 
        if k==3: at[8]+=at[9]
        for b in range(10):
            if M['cnt'][b]: T.append([nm,k,'16 이상' if k==3 and b==8 else BN[b],int(at[b]),int(M['cnt'][b]),round(100*M['cnt'][b]/at[b],2),*(round(float(z),3) for z in(M['base'][b],sd[b],1.96*sd[b]/cn[b]**.5,dv[b],lo[b],hi[b]))])
        T.append([nm,k,'전체',int(at[:10 if k==2 else 9].sum()),len(s),round(100*len(s)/allteam.sum(),2),round(float(s.mean()),3),round(float(s.std()),3),round(float(1.96*s.std()/len(s)**.5),3),'','','']); C+=cite_rows(M,D,[nm,k])
        jud=M['E']>=5; t5=(M['up']<=.05); J.append([nm,k,len(s),round(100*float(jud.mean()),1),int((t5&jud).sum()),round(100*float((M['s']>M['hi'])[t5&jud].mean()),1) if (t5&jud).any() else '',round(100*float(((M['s']>M['hi'])).mean()),1),round(100*float((M['s']<M['lo']).mean()),1)])
        el=~np.isnan(D['p10'][id])&(D['y'][id]<=2023)&(D['ty'][id]=='article'); ky=np.unique(np.array([f'{a}|{b}' for a,b in zip(st,m)]),return_inverse=True)[1]
        for c in('p10','p1'):
            v=np.nan_to_num(D[c][id]); n_=np.bincount(ky,el); mu=np.bincount(ky,v*el)/np.maximum(n_,1); rr=v-mu[ky]; de=np.minimum((np.nextafter(M['up'],0)*10).astype(int),9)
            for q in range(10):
                a=el&(de==q)
                if a.sum(): Dc.append([nm,k,'상위 10%' if c=='p10' else '상위 1%',f'{q*10}–{q*10+10}%',int(a.sum()),round(float(s[a].mean()),2),round(100*float(v[a].mean()),2),round(100*float(rr[a].mean()+v[el].mean()),2),round(196*float(rr[a].std()/a.sum()**.5),2)])
        tops=[[t for _,(t,_) in M['pick'][j]] for j in id]; pq.write_table(pa.table({'wid':D['wid'][id],'year':D['y'][id].astype('int16'),'type':D['ty'][id],'team':D['team'][id].astype('int16'),'team_bin':pa.array([('16 이상' if k==3 and b==8 else BN[b]) for b in m]).dictionary_encode(),'k':np.full(len(id),k,'int8'),'classes':pa.array(['|'.join(M['cl'][ii] if False else c for c,_ in M['pick'][j]) for j in id for ii in[0]]),'topics':['|'.join(t) for t in tops],'min_score':np.array([min(v for _,(_,v) in M['pick'][j]) for j in id],'float32'),'observed':M['O'].astype('int32'),'expected':M['E'].astype('float32'),'s':s.astype('float32'),'s_null_lo':M['lo'].astype('float32'),'s_null_hi':M['hi'].astype('float32'),'team_base':M['base'][m].astype('float32'),'gap_bits':(s-M['base'][m]).astype('float32'),'upper_share_in_team':M['up'].astype('float32'),'judgeable':jud,'beyond_chance':M['s']>M['hi'],'cited_by':D['c'][id].astype('int32'),'fwci':D['fwci'][id].astype('float32'),'top1pct':pa.array(D['p1'][id],from_pandas=True),'top10pct':pa.array(D['p10'][id],from_pandas=True)}),f"{os.environ['KR_DATA']}/논문별_{nm.replace(' ','_')}_k{k}.parquet",compression='zstd',compression_level=19)
    return T,C,J,Dc
def rob(a):
    thr,nms=a; L,D,_=prep(thr); o=[]
    for nm in nms:
        for al in(1,5,10): M=measure(L,LV[nm],2,D['team'],al); M['k']=2; o+=[[nm,thr,al]+r[1:] for r in cite_rows(M,D,['x'])]+[[nm,thr,al,'1인 − 6–10인 기준값 차이(비트)','',int(M['cnt'][[0,5,6]].sum()),'','',round(float(M['base'][0]),3),round(float((M['base'][5]*M['cnt'][5]+M['base'][6]*M['cnt'][6])/(M['cnt'][5]+M['cnt'][6])),3),round(float(M['base'][0]-(M['base'][5]*M['cnt'][5]+M['base'][6]*M['cnt'][6])/(M['cnt'][5]+M['cnt'][6])),3),'','','']]
    return o
if __name__=='__main__':
    ch=['비교','피인용 기준','대상 논문','그중 고인용','비율 %','맞춘 대상 %','맞춘 비교 %','차이 %p','95% 하한','95% 상한','비교 가능 비율']
    if sys.argv[1]=='main':
        with Pool(3) as p: R_=p.map(main_job,list(LV),chunksize=1)
        for i,(n,h) in enumerate((('표4_저자수별_기준',['분류','k','저자 수','전체 논문','k개 결합 논문','비율 %','기준 s','표준편차','±95%','분야·연도 평균과의 차이','우연 폭 하한','우연 폭 상한']),('표5_피인용_비교',['분류','k']+ch),('부표1_우연_범위',['분류','k','논문','기대 5편 이상 %','상위 5% 논문','그중 우연 범위를 넘은 %','전체 중 우연보다 드묾 %','전체 중 우연보다 흔함 %']),('부표2_십분위별_피인용',['분류','k','피인용 기준','드문 순서','논문','평균 s','비율 %','분야·연도·저자 수를 맞춘 %','±95%']))):
            rows=[r for x in R_ for r in x[i]]; save(n,h,rows); print('\n##',n); print(' | '.join(h)); [print(' | '.join(map(str,r))) for r in rows]
    else:
        with Pool(3) as p: R_=[r for x in p.map(rob,[(t,list(LV)) for t in(.1,.2,.3)],chunksize=1) for r in x]
        save('부표3_기준을_바꾼_결과',['분류','토픽 점수 하한','보정값']+ch,R_); [print(' | '.join(map(str,r))) for r in R_]
