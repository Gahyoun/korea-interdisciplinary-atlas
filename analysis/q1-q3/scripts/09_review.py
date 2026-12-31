from common import *
c=con(); q=c.execute; top=json.load(open(RAW+'/oa/meta/topics.json'))
def cf(r,k,M,it=3000):
    M=M.copy(); np.fill_diagonal(M,0)
    for _ in range(it): M*=np.divide(r,M.sum(1),out=np.zeros(K),where=M.sum(1)>0)[:,None]; M*=np.divide(k,M.sum(0),out=np.zeros(K),where=M.sum(0)>0)[None,:]
    return M
m=lambda t:(t.sum(1)/t.sum(),t.sum(0)/t.sum())
SRC={'공개 집계':lambda a,b,s=.1:pub(range(a,b+1)),'재구성':lambda a,b,s=.1:raw(c,f'y between {a} and {b}',s)}
print('## R2 규모의 몫: 방향에 따라'); rows=[]
for nm,g in SRC.items():
    a,b=g(2010,2013),g(2022,2025); rare=S(g(2010,2025))>=1; sh=lambda t:float(100*sym(t)[rare].sum()/t.sum())
    for lab,f in (('유효 조합 수',lambda t:eff(sym(t))),('드문 결합 %',sh)):
        v0,v1,fw,bw=f(a),f(b),f(cf(*m(b),a)),f(cf(*m(a),b)); d=v1-v0; rows.append([nm,lab,v0,v1,fw,100*(fw-v0)/d,bw,100*(v1-bw)/d,100*((fw-v0)+(v1-bw))/2/d])
h=['자료','지표','2010–13','2022–25','처음 관계에 나중 규모','앞→뒤 규모 몫 %','나중 관계에 처음 규모','뒤→앞 규모 몫 %','두 방향 평균 %']; show(h,rows); save('5a_규모의_몫_방향별',h,rows)
print('## R1·R3·R4'); rows=[]
for nm,g in SRC.items():
    Z=[g(a,b) for a,b in P]; al=sum(Z)
    for t in (.5,1,1.5,2):
        r=S(al)>=t; v=[float(100*sym(z)[r].sum()/z.sum()) for z in Z]; rows.append([nm,f'S ≥ {t}',*v,all(x<y for x,y in zip(v,v[1:]))])
    e,l=Z[0]+Z[1],Z[2]+Z[3]; r=S(e)>=1; v=[float(100*sym(z)[r].sum()/z.sum()) for z in Z]; rows.append([nm,'2010–17년 기준을 전 기간에',*v,all(x<y for x,y in zip(v,v[1:]))]); print(nm,'앞 절반→뒤 절반',round(100*sym(e)[r].sum()/e.sum(),2),round(100*sym(l)[r].sum()/l.sum(),2),'두 기간 S 상관(30편 이상)',round(np.corrcoef(S(e)[sym(al)>=30],S(l)[sym(al)>=30])[0,1],3),'전체',round(np.corrcoef(S(e),S(l))[0,1],3))
    r=S(al)>=1
    for f in ('의학','공학','재료과학','컴퓨터과학'):
        k=F.index(f); keep=np.array([k not in (i,j) for i,j in zip(*iu)]); v=[float(100*sym(z)[r&keep].sum()/sym(z)[keep].sum()) for z in Z]; rows.append([nm,f+' 제외',*v,all(x<y for x,y in zip(v,v[1:]))])
h=['자료','조건',*map(pn,P),'네 시기 연속 증가']; show(h,rows); save('5b_공격별_결과',h,rows)
print('## R5 1·2순위의 순서')
for nm,g in SRC.items():
    t=g(2010,2025); L=[(max(t[i,j],t[j,i])/(t[i,j]+t[j,i]),pairname(n),int(t[i,j]+t[j,i])) for n,(i,j) in enumerate(zip(*iu)) if t[i,j]+t[j,i]>=300]; L.sort(reverse=True); print(nm,len(L),L[:4])
print('## R6 분류: 2순위 점수를 올리면 드문 결합이 빠지는가'); rare=S(raw(c))>=1; rows=[]
for s in (.1,.2,.3):
    z=[raw(c,f'y between {a} and {b}',s) for a,b in P]; t=sum(z); rows.append([f'{s:.1f}',int(t.sum()),float(100*sym(t)[rare].sum()/t.sum()),*[float(100*sym(x)[rare].sum()/x.sum()) for x in z]])
h=['2순위 점수 하한','후보','드문 결합 %',*map(pn,P)]; show(h,rows); save('5c_점수별_드문결합',h,rows)
print('## R6 분류표: 공학–의학은 어떤 공학 토픽이 만드나'); inv={v:k for k,v in FID.items()}; E,M=inv[F.index('공학')],inv[F.index('의학')]
q(f"create temp table em as select i,y,case when f1='{E}' then t1 else t2 end te,case when f1='{E}' then sf1 else sf2 end se,case when f1='{M}' then t1 else t2 end tm from core where mix and ((f1='{E}' and f2='{M}') or (f1='{M}' and f2='{E}'))")
n=q('select count(*) from em').fetchone()[0]; print('편수',n,'세부 분야(공학 쪽)',[(a,b,round(100*b/n,1)) for a,b in q('select se,count(*) from em group by 1 order by 2 desc limit 6').fetchall()])
L=q('select te,count(*) n from em group by 1 order by n desc, te').fetchall(); cum=np.cumsum([x[1] for x in L])/n; print('공학 토픽 수',len(L),'절반을 만드는 토픽 수',int((cum<.5).sum()+1)); show(['토픽','편','누적 %'],[[top.get(t),k,float(100*u)] for (t,k),u in list(zip(L,cum))[:15]]); save('5d_공학의학_토픽',['공학 쪽 토픽','편수','누적 %'],[[top.get(t),k,round(100*u,1)] for (t,k),u in zip(L,cum) if k>=5])
print('## R6 의공학 칸(소분야 2204)을 빼도 추세가 남는가'); rows=[]
def nob(a,b,w):
    T=np.zeros((K,K))
    for x,y,n in q(f"select f1,f2,count(*) from core where mix and y between {a} and {b} and {w} group by 1,2").fetchall(): T[FID[x],FID[y]]+=n
    return T
for lab,w in (('전체','1=1'),('의공학 토픽이 낀 논문 제외',"sf1<>'2204' and sf2<>'2204'")):
    Z=[nob(a,b,w) for a,b in P]; t=sum(Z); f=lambda x,r:float(100*sym(x)[r].sum()/x.sum()); rows.append([lab+' (처음 정한 드문 조합)',int(t.sum()),f(t,rare),*[f(z,rare) for z in Z]]); r2=S(t)>=1; rows.append([lab+' (기준을 다시 정함)',int(t.sum()),f(t,r2),*[f(z,r2) for z in Z]])
Z=[nob(a,b,'1=1') for a,b in P]; Y=[nob(a,b,"sf1<>'2204' and sf2<>'2204'") for a,b in P]
h=['조건','후보','드문 결합 %',*map(pn,P)]; show(h,rows); save('5e_의공학_제외',h,rows); d=sym(sum(Z))[rare].sum(); e=sym(sum(Y))[rare].sum(); print('드문 결합 중 의공학 토픽이 낀 비율',round(100*(d-e)/d,1),int(d-e),int(d))
print(q("select count(*),countif(sf1='2204' or sf2='2204') from core where mix").fetchone())
