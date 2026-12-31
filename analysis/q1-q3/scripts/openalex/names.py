import json, io, requests, pyarrow.parquet as pq
B='https://openalex.s3.amazonaws.com/'; m=json.load(open('oa/manifest.json'))
for ent in ('fields','topics'):
    o=[]
    for e in m['entities']:
        if e['entity']==ent:
            for f in e['files']: o+=pq.read_table(io.BytesIO(requests.get(B+f['url'].split('openalex/')[1].replace('=','%3D'),timeout=300).content),columns=['id','display_name']).to_pylist()
    json.dump(o if ent=='fields' else {x['id'].rsplit('/',1)[1]:x['display_name'] for x in o},open(f'oa/meta/{ent}.json','w'),ensure_ascii=False); print(ent,len(o))
