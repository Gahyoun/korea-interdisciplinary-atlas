import json, re, io, time
import requests, pyarrow.parquet as pq, pyarrow as pa
B='https://openalex.s3.amazonaws.com/'
m=json.load(open('manifest.json')); print(str(m)[:600])
def ls(p):
    out=[];tok=None
    while True:
        r=requests.get(B,params={'list-type':'2','prefix':p,**({'continuation-token':tok} if tok else {})},timeout=60).text
        out+=[(k,int(s)) for k,s in re.findall(r'<Key>(.*?)</Key>.*?<Size>(\d+)</Size>',r)]
        t=re.search(r'<NextContinuationToken>(.*?)<',r)
        if not t: return out
        tok=t.group(1)
w=ls('data/parquet/works/'); json.dump(w,open('works.json','w')); print(len(w),sum(s for _,s in w)/1e9,'GB'); print(w[:3],max(w,key=lambda x:x[1]))
