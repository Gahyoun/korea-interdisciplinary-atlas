# 토픽 쌍의 기대값. 1·2순위 토픽 총수를 고정하고, 같은 분야끼리의 칸은 비움(후보 정의와 같음).
import sys,json,numpy as np
import os; R=os.environ['KR_RAW']; H=os.path.dirname(os.path.abspath(__file__)); sys.path[:0]=[H+'/../3_분야결합_Q1-Q3',H+'/../../q1-q3/scripts']; DB=os.environ.get('KR_TOPIC',R+'/topic.duckdb')
import duckdb
from common import FID,F,S as FS,raw,iu,con
TN=json.load(open(R+'/oa/meta/topics.json'))
def fit_topics(rows):  # rows: (t1,f1,t2,f2,n)
    T=sorted({r[0] for r in rows}|{r[2] for r in rows}); ix={t:i for i,t in enumerate(T)}; fo=np.zeros(len(T),int)
    r=np.zeros(len(T)); c=np.zeros(len(T))
    for t1,f1,t2,f2,n in rows: r[ix[t1]]+=n; c[ix[t2]]+=n; fo[ix[t1]]=FID[f1]; fo[ix[t2]]=FID[f2]
    a=r.copy(); b=c/c.sum()
    for _ in range(3000):
        fb=np.bincount(fo,b,26); a=np.divide(r,b.sum()-fb[fo],out=np.zeros_like(r),where=r>0)
        fa=np.bincount(fo,a,26); nb=np.divide(c,a.sum()-fa[fo],out=np.zeros_like(c),where=c>0)
        if np.abs(nb-b).max()<1e-13: b=nb; break
        b=nb
    return ix,a,b,fo,r,c
