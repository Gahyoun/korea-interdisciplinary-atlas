# 표 1(분석 대상을 고른 단계별 편수)과 표 2(분류별 결합한 분야 수)
from kset import *
d=db(); q=lambda s:d.execute(s).fetchone()[0]; C=['true',"type in ('article','review')",'not ret',"lang='en'",'(kf or kc)',"st='journal'",'(sc or ss)']
N=['국내 기관에 소속된 저자가 있는 2010–2025년 문헌','논문(article)과 리뷰(review)','철회 논문 제외','영문','제1저자 또는 교신저자가 국내 기관 소속','출처가 학술지','발행 연도의 SCIE 또는 SSCI 목록에 있는 학술지']
total=next(e for e in json.load(open(R+'/oa/manifest.json'))['entities'] if e['entity']=='works')
v=[('공개본 전체',sum(f['meta']['record_count'] for f in total['files']))]+[(n,q('select count(*) from a.p where y between 2010 and 2025 and '+' and '.join(C[:i+1]))) for i,n in enumerate(N)]
save('표1_분석대상_선정',['단계','남은 문헌','제외한 문헌'],[(n,x,'' if i==0 else v[i-1][1]-x) for i,(n,x) in enumerate(v)]); print(v)
L=load(d,.1); T=[]
for nm,g in LV.items():
    S_=[tuple(sorted({g(t['f'],t['sf']) for t in x[1]})) for x in L]; k=collections.Counter(map(len,S_)); cl=sorted({c for s in S_ for c in s}); ix={c:i for i,c in enumerate(cl)}; r=[]
    for z in(2,3): X,O,n,_=arr([tuple(ix[c] for c in s) for s in S_ if len(s)==z],len(cl),z); E=fit1(n,O.sum(),z)[X].prod(1); r.append(round(100*float(O[E>=5].sum()/O.sum()),1))
    T.append((nm,k[1],k[2],k[3],*r)); assert sum(k.values())==len(L)
save('표2_결합한_분야_수',['분류','한 분야로 합쳐짐','둘','셋','둘 중 기대 5편 이상 조합에 든 비율 %','셋 중 같은 비율 %'],T); print(T)
