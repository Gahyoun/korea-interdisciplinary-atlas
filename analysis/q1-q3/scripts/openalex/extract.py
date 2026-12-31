# OpenAlex 2026-10-14 공개본에서 한국 기관이 연결된 2010-2025년 논문을 전수로 뽑는다 (필요한 열만 읽음).
import io, os, sys, pickle, time, re
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import numpy as np, requests, pyarrow as pa, pyarrow.parquet as pq, pyarrow.compute as pc
B='https://openalex.s3.amazonaws.com/'
WANT=['id','doi','title','publication_year','language','type','is_retracted','is_paratext',
 'authorships.list.element.author_position','authorships.list.element.is_corresponding',
 'authorships.list.element.institutions.list.element.id','authorships.list.element.institutions.list.element.country_code',
 'authorships.list.element.institutions.list.element.type',
 'topics.list.element.id','topics.list.element.score','topics.list.element.field.id','topics.list.element.subfield.id',
 'primary_location.source.id','primary_location.source.issn_l','primary_location.source.type',
 'primary_location.source.issn.list.element']
class Sparse(io.RawIOBase):
    def __init__(s,size,parts): s.size=size; s.p=sorted(parts); s.pos=0
    def readable(s): return True
    def seekable(s): return True
    def tell(s): return s.pos
    def seek(s,o,w=0): s.pos=o if w==0 else (s.pos+o if w==1 else s.size+o); return s.pos
    def read(s,n=-1):
        if n<0: n=s.size-s.pos
        for a,b in s.p:
            if a<=s.pos and s.pos+n<=a+len(b):
                r=b[s.pos-a:s.pos-a+n]; s.pos+=n; return r
        raise IOError(f'miss {s.pos} {n}')
S=None
def get(k,a,z):
    global S
    if S is None: S=requests.Session(); S.mount('https://',requests.adapters.HTTPAdapter(pool_maxsize=16,max_retries=5))
    for t in range(6):
        try:
            r=S.get(B+k.replace('=','%3D'),headers={'Range':f'bytes={a}-{z-1}'},timeout=120)
            if r.status_code==206 and len(r.content)==z-a: return a,r.content
        except requests.RequestException: pass
        time.sleep(2**t)
    raise IOError(k)
def work(x):
    k,size,fb=x; out='kr/'+k.split('works/')[1].replace('/','_')
    if os.path.exists(out): return k,None
    m=pq.read_metadata(io.BytesIO(fb)); res=[]; total=0
    names=[m.schema.column(j).path for j in range(m.num_columns)] if hasattr(m.schema,'column') else None
    for g in range(m.num_row_groups):
        rg=m.row_group(g); rr=[]
        for j in range(rg.num_columns):
            c=rg.column(j)
            if c.path_in_schema in WANT:
                a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                a=min(a,c.data_page_offset); rr.append((a,a+c.total_compressed_size))
        rr.sort(); q=[list(rr[0])]
        for a,z in rr[1:]:
            if a-q[-1][1]<200000: q[-1][1]=max(z,q[-1][1])
            else: q.append([a,z])
        with ThreadPoolExecutor(6) as ex: parts=list(ex.map(lambda r:get(k,*r),q))
        f=pq.ParquetFile(pa.PythonFile(Sparse(size,parts+[(size-len(fb),fb)]),mode='r'),metadata=m,pre_buffer=False)
        t=f.read_row_group(g,columns=WANT,use_threads=False); total+=t.num_rows
        y=pc.fill_null(pc.cast(t['publication_year'],pa.int64()),0).combine_chunks() if isinstance(t['publication_year'],pa.ChunkedArray) else t['publication_year']
        ok=np.asarray(y); ok=(ok>=2010)&(ok<=2025)
        au=t['authorships'].combine_chunks(); 
        if isinstance(au,pa.ChunkedArray): au=au.chunk(0)
        p1=np.asarray(pc.list_parent_indices(au)); st=pc.list_flatten(au); ins=pc.struct_field(st,'institutions')
        p2=np.asarray(pc.list_parent_indices(ins)); cc=pc.struct_field(pc.list_flatten(ins),'country_code')
        h=np.asarray(pc.fill_null(pc.equal(cc,'KR'),False).to_numpy(zero_copy_only=False)).astype(bool)
        kr=np.zeros(t.num_rows,bool); kr[p1[p2[h]]]=True
        res.append(t.filter(pa.array(kr&ok)))
    T=pa.concat_tables(res); pq.write_table(T,out+'.tmp',compression='zstd'); os.rename(out+'.tmp',out)
    return k,(total,T.num_rows)
if __name__=='__main__':
    F=pickle.load(open('foot.pkl','rb')); F.sort(key=lambda x:-x[1])
    if len(sys.argv)>1: F=F[int(sys.argv[1]):int(sys.argv[2])]
    t=time.time(); n=0; r=0; kk=0
    with Pool(int(os.environ.get('P',6))) as p:
        for k,v in p.imap_unordered(work,F):
            n+=1
            if v: r+=v[0]; kk+=v[1]
            if n%50==0 or n==len(F): print(n,'files',r,'rows',kk,'KR',round(time.time()-t),'s',flush=True)
