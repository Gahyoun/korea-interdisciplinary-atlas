# 결합하는 분야가 둘에서 셋으로 늘 때 정보량이 얼마나 느는가. 우연히 생기는 몫(유한 표본 치우침)을 빼고 더해진 분야 수(k-1)로 나눔.
from kset import *
from multiprocessing import Pool
def job(a):
    thr,nm=a; g=LV[nm]; rng=np.random.default_rng(20261231); L=load(db(),thr); S_=[tuple(sorted({g(t['f'],t['sf']) for t in x[1]})) for x in L]; cl=sorted({c for s in S_ for c in s}); ix={c:i for i,c in enumerate(cl)}; K=len(cl); out=[]
    for k in(2,3):
        X,O,n,P=arr([tuple(ix[c] for c in s) for s in S_ if len(s)==k],K,k); N=O.sum(); w=fit1(n,N,k); E=w[X].prod(1); T=(O/N*np.log2(O/E)).sum(); G=grid(K,k); q=w[G].prod(1); tot=len(G); j5=int((q>=5).sum()); p=q/q.sum(); R_=4 if K>100 and k==3 else 12
        b0=[]
        for _ in range(R_): o=rng.multinomial(int(N),p); m=o>0; b0.append(Tof(G[m],o[m],K,k))
        ind=float(np.mean(b0)); t3=b3=None; bias=ind; how='독립 모형'
        if k==3 and K<100:   # 두 분야 총수까지 고정한 모형: 셋이 함께여야만 생기는 몫과, 더 현실에 가까운 우연 몫
            W=fit2(P); t3=float((O/N*np.log2(O/(W[X[:,0],X[:,1]]*W[X[:,0],X[:,2]]*W[X[:,1],X[:,2]]))).sum()); p2=W[G[:,0],G[:,1]]*W[G[:,0],G[:,2]]*W[G[:,1],G[:,2]]; p2/=p2.sum(); E1=fit1(np.bincount(G.ravel(),np.repeat(p2,3),K)*N,N,3)[G].prod(1); m=p2>0; D=(p2[m]*np.log2(p2[m]*N/E1[m])).sum(); b1=[];b2=[]
            for _ in range(R_):
                o=rng.multinomial(int(N),p2); m=o>0; c=o[m].astype(float); Z=G[m]; b1.append(Tof(Z,c,K,3)); PP=np.zeros((K,K)); [np.add.at(PP,(Z[:,i],Z[:,j]),c) for i,j in((0,1),(0,2),(1,2))]; PP+=PP.T; V=fit2(PP,200); b2.append((c/N*np.log2(c/(V[Z[:,0],Z[:,1]]*V[Z[:,0],Z[:,2]]*V[Z[:,1],Z[:,2]]))).sum())
            bias=float(np.mean(b1)-D); b3=float(np.mean(b2)); how='두 분야 모형'
        out.append([nm,thr,k,int(N),len(O),tot,j5,round(100*O[E>=5].sum()/N,1),round(T,3),round(ind,3),round(bias,3),how,round(T-bias,3),round((T-bias)/(k-1),3),'' if t3 is None else round(t3,3),'' if b3 is None else round(b3,3),'' if t3 is None else round(t3-b3,3)])
    return out
if __name__=='__main__':
    with Pool(4) as p: R_=[r for x in p.map(job,[(t,n) for t in(.1,.2) for n in reversed(LV)],chunksize=1) for r in x]
    h=['분류','토픽 점수 하한','결합 분야 수 k','논문','관측 조합','가능한 조합','기대 5편 이상인 조합','기대 5편 이상인 조합에 든 논문 %','정보량 T(비트)','우연 몫(독립 모형)','뺀 우연 몫','뺀 우연 몫의 모형','보정한 T','보정한 T/(k-1)','셋 고유 정보량','셋 고유의 우연 몫','보정한 셋 고유']; save('표3_정보량',h,R_); print(' | '.join(h)); [print(' | '.join(map(str,r))) for r in R_]
