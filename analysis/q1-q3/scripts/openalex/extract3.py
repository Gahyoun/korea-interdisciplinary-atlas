# 국문 논문과 국내 저널 논문을 기관 조건 없이 전수로 읽는다: 소속 문자열이 있는가, 한국 기관에 연결돼 있는가.
import os,io,time,pickle,json,re
import extract as X
from multiprocessing import Pool
from concurrent.futures import ThreadPoolExecutor
import numpy as np,pyarrow as pa,pyarrow.parquet as pq,pyarrow.compute as pc
D='ko'; os.makedirs(D,exist_ok=True)
AF='authorships.list.element.raw_affiliation_strings.list.element'; CC='authorships.list.element.institutions.list.element.country_code'
W=['id','title','publication_year','language','type','is_xpac','created_date','primary_location.source.id',AF,CC]
KS=pa.array([x['id'] for x in json.load(open('meta/src.json')) if x.get('country_code')=='KR'])
RX='(?i)korea|seoul|busan|daejeon|대한민국|한국|대학교|대학원|서울|연구원'
def hit(col,n,f):  # authorships 안쪽 값에 하나라도 맞으면 True
    p1=np.asarray(pc.list_parent_indices(col[0])); o=np.zeros(n,bool)
    p2=np.asarray(pc.list_parent_indices(col[1])); v=np.asarray(pc.fill_null(f(pc.list_flatten(col[1])),False).to_numpy(zero_copy_only=False)).astype(bool)
    o[p1[p2[v]]]=True; return o
def work(x):
    k,size,fb=x; nm=k.split('works/')[1].replace('/','_'); out=f'{D}/{nm}'
    if os.path.exists(out): return 0,0
    m=pq.read_metadata(io.BytesIO(fb)); res=[]; tot=0
    for g in range(m.num_row_groups):
        rg=m.row_group(g); rr=[]
        for j in range(rg.num_columns):
            c=rg.column(j)
            if c.path_in_schema in W:
                a=c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                a=min(a,c.data_page_offset); rr.append((a,a+c.total_compressed_size))
        with ThreadPoolExecutor(6) as ex: parts=list(ex.map(lambda r:X.get(k,*r),rr))
        f=pq.ParquetFile(pa.PythonFile(X.Sparse(size,parts+[(size-len(fb),fb)]),mode='r'),metadata=m,pre_buffer=False)
        t=f.read_row_group(g,columns=W,use_threads=False); tot+=t.num_rows
        src=pc.struct_field(pc.struct_field(t['primary_location'].combine_chunks() if not isinstance(t['primary_location'].combine_chunks(),pa.ChunkedArray) else t['primary_location'].combine_chunks().chunk(0),'source'),'id')
        y=t['publication_year']; ok=pc.and_(pc.and_(pc.greater_equal(y,2010),pc.less_equal(y,2025)),pc.or_(pc.fill_null(pc.equal(t['language'],'ko'),False),pa.chunked_array([pc.is_in(src,value_set=KS)])))
        ok=pc.fill_null(ok,False)
        t=t.append_column('src',pa.chunked_array([src])).filter(ok)
        if t.num_rows==0: continue
        au=t['authorships'].combine_chunks(); au=au.chunk(0) if isinstance(au,pa.ChunkedArray) else au
        st=pc.list_flatten(au); n=t.num_rows
        af=pc.struct_field(st,'raw_affiliation_strings'); cc=pc.struct_field(pc.struct_field(st,'institutions').flatten() if False else pc.list_flatten(pc.struct_field(st,'institutions')),'country_code')
        ins=pc.struct_field(st,'institutions'); p1=np.asarray(pc.list_parent_indices(au)); p2=np.asarray(pc.list_parent_indices(ins)); kr=np.zeros(n,bool); v=np.asarray(pc.fill_null(pc.equal(cc,'KR'),False).to_numpy(zero_copy_only=False)).astype(bool); kr[p1[p2[v]]]=True
        anyi=np.zeros(n,bool); anyi[p1[p2]]=True
        nau=np.zeros(n,bool); nau[p1]=True
        res.append(pa.table({'id':t['id'],'title':t['title'],'y':t['publication_year'],'lang':t['language'],'type':t['type'],'xpac':t['is_xpac'],'created':pc.cast(t['created_date'],pa.string()),'src':t['src'],
          'auth':nau,'aff':hit((au,af),n,lambda s:pc.greater(pc.utf8_length(s),2)),'affkr':hit((au,af),n,lambda s:pc.match_substring_regex(s,RX)),'inst':anyi,'kr':kr}))
    if not res: res=[pa.table({'id':pa.array([],pa.string())})]
    T=pa.concat_tables(res); pq.write_table(T,out+'.tmp',compression='zstd'); os.rename(out+'.tmp',out); return tot,T.num_rows
if __name__=='__main__':
    F=pickle.load(open('foot.pkl','rb')); F.sort(key=lambda x:-x[1])
    if os.environ.get('T'): F=F[900:900+int(os.environ['T'])]
    t=time.time(); n=r=a=0
    with Pool(int(os.environ.get('P',8))) as p:
        for z,v in p.imap_unordered(work,F):
            n+=1; r+=v; a+=z
            if n%100==0 or n==len(F): print(n,a,r,round(time.time()-t),flush=True)
