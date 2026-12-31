# 인용 관계. 공개본의 모든 문헌을 읽어 (1) 문헌별 1순위 세부분야와 연도, (2) 국내 논문을 인용한 문헌, (3) 국내 논문의 참고문헌을 남김
import os,io,time,pickle
import extract as X
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,numpy as np
D=os.path.abspath('cit')
W=['id','publication_year','primary_topic.subfield.id','referenced_works.list.element']; KS=None
num=lambda a:pc.cast(pc.utf8_slice_codeunits(a,22),pa.int64())  # https://openalex.org/W 뒤의 번호
def work(x):
    global KS
    k,size,fb=x; nm=k.split('works/')[1].replace('/','_')
    if os.path.exists(f'{D}/out/{nm}'): return 0,0,0
    if KS is None: KS=pa.array(np.load(D+'/kr.npy'))
    m=pq.read_metadata(io.BytesIO(fb)); M=[];I=[];O=[]
    for g in range(m.num_row_groups):
        rg=m.row_group(g); rr=[]
        for j in range(rg.num_columns):
            c=rg.column(j)
            if c.path_in_schema in W:
                a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                a=min(a,c.data_page_offset); rr.append((a,a+c.total_compressed_size))
        assert len(rr)==4,[rg.column(j).path_in_schema for j in range(rg.num_columns) if 'primary_topic' in rg.column(j).path_in_schema]
        rr.sort(); ch=[(s,min(s+32_000_000,z)) for a,z in rr for s in range(a,z,32_000_000)]
        with ThreadPoolExecutor(6) as ex: raw=dict(ex.map(lambda r:X.get(k,*r),ch))
        parts=[(a,b''.join(raw[s] for s in range(a,z,32_000_000))) for a,z in rr]
        f=pq.ParquetFile(pa.PythonFile(X.Sparse(size,parts+[(size-len(fb),fb)]),mode='r'),metadata=m,pre_buffer=False)
        t=f.read_row_group(g,columns=W,use_threads=False).combine_chunks()
        one=lambda c:c.chunk(0) if isinstance(c,pa.ChunkedArray) else c
        id=num(one(t['id'])); sf=pc.struct_field(one(t['primary_topic']),[0,0]); sf=pc.cast(pc.utf8_slice_codeunits(sf,-4),pa.int16())
        M.append(pa.table({'id':id,'sf':sf,'y':pc.cast(t['publication_year'],pa.int16())}).filter(pc.is_valid(sf)))
        L=one(t['referenced_works']); par=pc.list_parent_indices(L); v=num(pc.list_flatten(L))
        k1=pc.is_in(v,value_set=KS); I.append(pa.table({'citing':id.take(par.filter(k1)),'cited':v.filter(k1)}))
        k2=pc.is_in(id,value_set=KS).take(par); O.append(pa.table({'id':id.take(par.filter(k2)),'ref':v.filter(k2)}))
    n=[]
    for d,Z in (('map',M),('in',I),('out',O)):
        T=pa.concat_tables(Z) if Z else pa.table({}); pq.write_table(T,f'{D}/{d}/{nm}.tmp',compression='zstd'); os.rename(f'{D}/{d}/{nm}.tmp',f'{D}/{d}/{nm}'); n.append(T.num_rows)
    return tuple(n)
if __name__=='__main__':
    for x in ('map','in','out'): os.makedirs(f'{D}/{x}',exist_ok=True)
    if not os.path.exists(D+'/kr.npy'):  # 분석 대상 논문의 번호. 01_build.py가 만든 데이터베이스에서 읽음
        import duckdb; q=duckdb.connect(D+'/../../run/atlas.duckdb',read_only=True).execute("select replace(wid,'W','')::bigint from core order by 1").fetchall(); np.save(D+'/kr.npy',np.array([r[0] for r in q],dtype='int64'))
    F=pickle.load(open('foot.pkl','rb')); F.sort(key=lambda x:-x[1]); F=F[-int(os.environ['ONLY']):] if 'ONLY' in os.environ else F
    t=time.time(); n=0; s=np.zeros(3,int)
    with Pool(int(os.environ.get('P',5))) as p:
        for v in p.imap_unordered(work,F):
            n+=1; s+=v
            if n%50==0 or n==len(F): print(n,*s,round(time.time()-t),flush=True)
