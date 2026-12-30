import json,re,requests,io,pyarrow.parquet as pq
B='https://openalex.s3.amazonaws.com/'
m=json.load(open('manifest.json'))
for e in m['entities']:
    if e['entity'] in ('fields','subfields','institutions','sources'): print(e['entity'],e['record_count'],len(e['files']),round(e['content_length']/1e6),'MB')
def rd(ent,cols):
    out=[]
    for e in m['entities']:
        if e['entity']==ent:
            for f in e['files']:
                b=requests.get(B+f['url'].split('openalex/')[1].replace('=','%3D'),timeout=300).content
                pf=pq.ParquetFile(io.BytesIO(b)); out+=pf.read(columns=[c for c in cols if c in pf.schema_arrow.names]).to_pylist()
    return out
F=rd('fields',['id','display_name']); print(F)
I=rd('institutions',['id','display_name','country_code','type']); I=[x for x in I if x['country_code']=='KR']; json.dump(I,open('meta/inst.json','w'),ensure_ascii=False); print(len(I))
s=pq.ParquetFile(io.BytesIO(requests.get(B+[f for e in m['entities'] if e['entity']=='sources' for f in e['files']][0]['url'].split('openalex/')[1].replace('=','%3D')).content)); print(s.schema_arrow.names)
Q=rd('sources',['id','display_name','issn','issn_l','is_core','country_code','type','host_organization_name','works_count']); json.dump(Q,open('meta/src.json','w'),ensure_ascii=False); print(len(Q),sum(bool(x.get('is_core')) for x in Q)); print(Q[0])
