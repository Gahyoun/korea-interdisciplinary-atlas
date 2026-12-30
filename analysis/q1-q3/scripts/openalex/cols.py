import json, collections, requests, io, pyarrow.parquet as pq
from concurrent.futures import ThreadPoolExecutor
B='https://openalex.s3.amazonaws.com/'; S=requests.Session()
S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=32,max_retries=4))
w=[x for x in json.load(open('works.json')) if x[0].endswith('.parquet')]
def foot(x):
    k,s=x; n=min(s,1<<20)
    b=S.get(B+k.replace('=','%3D'),headers={'Range':f'bytes={s-n}-{s-1}'},timeout=120).content
    L=int.from_bytes(b[-8:-4],'little')+8
    if L>n: b=S.get(B+k.replace('=','%3D'),headers={'Range':f'bytes={s-L}-{s-1}'},timeout=120).content
    return k,s,b[-L:]
import pickle,time
t=time.time()
with ThreadPoolExecutor(24) as ex: F=list(ex.map(foot,w))
pickle.dump(F,open('foot.pkl','wb')); print('footers',len(F),time.time()-t)
C=collections.Counter(); rows=0; rg=0
for k,s,b in F:
    m=pq.read_metadata(io.BytesIO(b)); rows+=m.num_rows; rg+=m.num_row_groups
    for i in range(m.num_row_groups):
        g=m.row_group(i)
        for j in range(g.num_columns):
            c=g.column(j); C[c.path_in_schema]+=c.total_compressed_size
print(rows,rg)
for k,v in C.items():
    if any(t in k for t in ('language','publication_year','type','authorships','topics','topic','issn','source.id','retract','display_name','title','doi','updated','corresponding','paratext','.id')) or k=='id': print(k,round(v/1e9,2))
