# 주저자의 소속 문자열. 분석 대상 논문의 제1저자와 교신저자만 남기며, 이름과 저자 번호는 읽지 않음
import os,io,time,pickle
import extract as X
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc,numpy as np
os.makedirs('aff',exist_ok=True); D=os.path.abspath('aff'); A='authorships.list.element.'; W=['id',A+'author_position',A+'is_corresponding',A+'raw_affiliation_strings.list.element',A+'institutions.list.element.id',A+'institutions.list.element.country_code']; KS=None
one=lambda c:c.chunk(0) if isinstance(c,pa.ChunkedArray) else c
def work(x):
    global KS
    k,size,fb=x; nm=k.split('works/')[1].replace('/','_')
    if os.path.exists(f'{D}/{nm}'): return 0,0
    if KS is None: KS=pa.array(np.load('cit/kr.npy'))
    m=pq.read_metadata(io.BytesIO(fb)); Z=[]; w=0
    for g in range(m.num_row_groups):
        rg=m.row_group(g); rr={}
        for j in range(rg.num_columns):
            c=rg.column(j)
            if c.path_in_schema in W:
                a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                a=min(a,c.data_page_offset); rr[c.path_in_schema]=(a,a+c.total_compressed_size)
        assert len(rr)==len(W)
        def read(cols):
            R=[rr[c] for c in cols]; ch=[(s,min(s+16_000_000,z)) for a,z in R for s in range(a,z,16_000_000)]
            with ThreadPoolExecutor(6) as ex: raw=dict(ex.map(lambda r:X.get(k,*r),ch))
            parts=[(a,b''.join(raw[s] for s in range(a,z,16_000_000))) for a,z in R]
            return pq.ParquetFile(pa.PythonFile(X.Sparse(size,parts+[(size-len(fb),fb)]),mode='r'),metadata=m,pre_buffer=False).read_row_group(g,columns=cols,use_threads=False).combine_chunks()
        i=pc.cast(pc.utf8_slice_codeunits(one(read(['id'])['id']),22),pa.int64()); keep=pc.is_in(i,value_set=KS)
        if not pc.any(keep).as_py(): continue
        t=one(read(W[1:])['authorships']).filter(keep); i=i.filter(keep); w+=len(i)
        p=pc.list_parent_indices(t); s=pc.list_flatten(t); f=pc.fill_null(pc.equal(pc.struct_field(s,'author_position'),'first'),False); c=pc.fill_null(pc.struct_field(s,'is_corresponding'),False)
        T=pa.table({'id':i.take(p),'fr':f,'cr':c,'aff':pc.struct_field(s,'raw_affiliation_strings'),'inst':pc.struct_field(s,'institutions')}); Z.append(T.filter(pc.or_(f,c)))
    T=pa.concat_tables(Z) if Z else pa.table({'id':pa.array([],pa.int64())}); pq.write_table(T,f'{D}/{nm}.tmp',compression='zstd'); os.rename(f'{D}/{nm}.tmp',f'{D}/{nm}'); return w,T.num_rows
if __name__=='__main__':
    F=pickle.load(open('foot.pkl','rb')); F.sort(key=lambda x:-x[1]); F=F[-int(os.environ['ONLY']):] if 'ONLY' in os.environ else F; t=time.time(); n=a=b=0
    with Pool(int(os.environ.get('P',8))) as p:
        for u,v in p.imap_unordered(work,F):
            n+=1; a+=u; b+=v
            if n%50==0 or n==len(F): print(n,'논문',a,'주저자',b,round(time.time()-t),'초',flush=True)
