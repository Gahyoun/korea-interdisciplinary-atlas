# 피인용 지표: 피인용 수, FWCI, 전 세계 백분위 상위 1%·10% 여부. 한국 연결 논문(kr/)의 id로만 거른다.
import os,sys,io,time,pickle,importlib
import extract as X
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
D='cite'; os.makedirs(D,exist_ok=True); ABS=False
W=['id','cited_by_count','fwci','citation_normalized_percentile.is_in_top_1_percent','citation_normalized_percentile.is_in_top_10_percent','cited_by_percentile_year.min']
def work(x):
    k,size,fb=x; nm=k.split('works/')[1].replace('/','_'); out=f'{D}/{nm}'
    if os.path.exists(out): return 0
    ids=pq.read_table('kr/'+nm,columns=['id'])['id'].combine_chunks()
    if len(ids)==0: return 0
    m=pq.read_metadata(io.BytesIO(fb)); res=[]
    for g in range(m.num_row_groups):
        rg=m.row_group(g); rr=[]
        for j in range(rg.num_columns):
            c=rg.column(j)
            if c.path_in_schema in W:
                a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                a=min(a,c.data_page_offset); rr.append((a,a+c.total_compressed_size))
        rr.sort()
        ch=[(s,min(s+32_000_000,z)) for a,z in rr for s in range(a,z,32_000_000)]
        with ThreadPoolExecutor(6) as ex: raw=dict(ex.map(lambda r:X.get(k,*r),ch))
        parts=[(a,b''.join(raw[s] for s in range(a,z,32_000_000))) for a,z in rr]
        f=pq.ParquetFile(pa.PythonFile(X.Sparse(size,parts+[(size-len(fb),fb)]),mode='r'),metadata=m,pre_buffer=False)
        t=f.read_row_group(g,columns=W,use_threads=False)
        if ABS: t=pa.table({'id':t['id'],'abs':pc.is_valid(t['abstract_inverted_index'])})
        res.append(t.filter(pc.is_in(t['id'],value_set=ids)))
    T=pa.concat_tables(res); pq.write_table(T,out+'.tmp',compression='zstd'); os.rename(out+'.tmp',out); return T.num_rows
if __name__=='__main__':
    F=pickle.load(open('foot.pkl','rb')); F.sort(key=lambda x:-x[1])
    t=time.time(); n=r=0
    with Pool(int(os.environ.get('P',6))) as p:
        for v in p.imap_unordered(work,F):
            n+=1; r+=v
            if n%100==0 or n==len(F): print(n,r,round(time.time()-t),flush=True)
