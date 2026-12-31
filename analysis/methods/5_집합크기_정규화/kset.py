# 둘 또는 셋이 겹친 분야 집합의 기대 편수(최대 엔트로피)와 정보량
import os,sys; sys.path[:0]=[os.path.dirname(os.path.abspath(__file__))+'/../4_토픽조합']
from base import *
import itertools,collections,time
SB=json.load(open(os.path.dirname(os.path.abspath(__file__))+'/../4_토픽조합/sub.json')); EID=[k for k,v in FID.items() if F[v]=='공학'][0]
LV={'26개 분야':lambda f,s:f,'공학만 나눔 41개':lambda f,s:s if f==EID else f,'세부분야 252개':lambda f,s:s}
def load(d,thr):
    d.execute("set threads=4"); return d.execute(f"select i,list(struct_pack(t:=x.t,f:=x.f,sf:=x.sf,s:=x.s) order by x.s desc,x.t) from (select w.i,w.wid,unnest(w.tp) x from a.w w join a.core using(i)) where x.s>={thr} group by i,wid having count(*)>=2 order by wid").fetchall()  # 논문 ID 순서로 고정: 난수를 써도 다시 돌리면 같은 값
def e(W,k):  # 기본대칭식
    p1,p2=W.sum(),(W**2).sum(); return p1 if k==1 else (p1*p1-p2)/2 if k==2 else (p1**3-3*p1*p2+2*(W**3).sum())/6
def eo(W,k):  # 자기 자신을 뺀 k-1차
    p1,p2=W.sum()-W,(W**2).sum()-W**2; return p1 if k==2 else (p1*p1-p2)/2
def fit1(n,N,k,it=4000):  # 크기 k 집합의 최대 엔트로피, 분야별 총수 고정
    w=n/n.sum()+0.
    for _ in range(it):
        nw=np.divide(n*e(w,k),N*eo(w,k),out=np.zeros_like(w),where=n>0); nw/=nw.sum()
        if np.abs(nw-w).max()<1e-13: w=nw; break
        w=np.sqrt(nw*w); w/=w.sum()
    return w*(N/e(w,k))**(1/k)   # 곱이 곧 기대 편수
def fit2(P,it=600):  # 셋의 최대 엔트로피, 모든 두 분야 총수 고정: M_abc=W_ab W_ac W_bc
    W=np.where(P>0,(P/P.sum())**(1/3),0)
    for _ in range(it):
        m=W*(W@W); r=np.divide(P,m,out=np.zeros_like(P),where=m>0); W=W*np.sqrt(r)
        if np.abs(r[P>0]-1).max()<1e-7: break
    return W
def arr(sets,K,k):  # -> 고유 집합, 편수, 분야 총수, 쌍 총수
    c=collections.Counter(sets); X=np.array(list(c)); O=np.array(list(c.values()),float); n=np.bincount(X.ravel(),np.repeat(O,k),K); P=np.zeros((K,K))
    if k==3:
        for i,j in((0,1),(0,2),(1,2)): np.add.at(P,(X[:,i],X[:,j]),O)
        P=P+P.T
    return X,O,n,P
def info(X,O,n,P,k):
    N=O.sum(); w=fit1(n,N,k); E1=w[X].prod(1); T=(O/N*np.log2(O/E1)).sum()
    if k==2: return T,0,E1,None,w,None
    W=fit2(P); E2=W[X[:,0],X[:,1]]*W[X[:,0],X[:,2]]*W[X[:,1],X[:,2]]; T3=(O/N*np.log2(O/E2)).sum(); return T,T3,E1,E2,w,W
def grid(K,k): return np.fromiter(itertools.chain.from_iterable(itertools.combinations(range(K),k)),dtype=np.int32).reshape(-1,k)
def Tof(Z,c,K,k): c=c.astype(float); N=c.sum(); n=np.bincount(Z.ravel(),np.repeat(c,k),K); return (c/N*np.log2(c/fit1(n,N,k)[Z].prod(1))).sum()
SRC=f"{R}/run/atlas.duckdb"
def db(): d=duckdb.connect(); d.execute(f"attach '{SRC}' as a (read_only)"); return d
def save(name,head,rows):
    import csv; o=os.path.dirname(os.path.abspath(__file__))+'/../7_결과표/'+name+'.csv'
    with open(o,'w',newline='',encoding='utf-8-sig') as f: w=csv.writer(f); w.writerow(head); w.writerows(rows)
