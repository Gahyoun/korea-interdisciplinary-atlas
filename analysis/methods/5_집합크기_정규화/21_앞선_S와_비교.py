# 상위 두 토픽만 쓴 앞선 S(4단계)와, 점수 0.10 이상 토픽을 모두 쓴 새 s(k=2)가 얼마나 같은가
from kset import *
d=db(); d.execute(f"attach '{DB}' as t (read_only)"); L=load(d,.1); print('토픽 점수 0.10 이상이 2개 이상',len(L),'3개',sum(len(x[1])==3 for x in L),'| 분석 대상',d.execute('select count(*),count(*) filter(t1 is null) from a.core').fetchone())
for nm,q in(('26개 분야',"select f1,f2,sf from t.fp"),('세부분야 252개',"select sf1,sf2,zs from t.sp"),('공학만 나눔 41개',None)):
    g=LV[nm]; S_=[tuple(sorted({g(t['f'],t['sf']) for t in x[1]})) for x in L]; kk=collections.Counter(len(s) for s in S_); print(nm,'한 분야로 합쳐짐',kk[1],'둘',kk[2],'셋',kk[3])
    if not q: continue
    cl=sorted({c for s in S_ for c in s}); ix={c:i for i,c in enumerate(cl)}; X,O,n,_=arr([tuple(ix[c] for c in s) for s in S_ if len(s)==2],len(cl),2); E=fit1(n,O.sum(),2)[X].prod(1); z={(ix[a],ix[b]):s for a,b,s in d.execute(q).fetchall() if a in ix and b in ix}; v=np.array([z.get(tuple(x),np.nan) for x in X]); print('  앞선 S와 상관',round(float(np.corrcoef(-np.log2((O+5)/(E+5)),v)[0,1]),3),'조합',len(X))
