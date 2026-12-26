import requests, json, os, io, sys, random, collections, urllib.parse, re
from concurrent.futures import ProcessPoolExecutor
import numpy as np
OUT='data/bloom'; os.makedirs(OUT,exist_ok=True)
def pick():
    A=json.load(open('data/bloom_all.json',encoding='utf8'))
    g={}
    random.seed(3); random.shuffle(A)
    for b in A:
        if b.get('draft') or not b.get('baseUrl'): continue
        if (b.get('pageCount') or 0)<8: continue
        if b.get('license') not in ('cc-by','cc-by-sa','cc-by-nc','cc-by-nc-sa','cc0'): continue
        pub=(b.get('originalPublisher') or b.get('publisher') or '')
        if 'Bible' in pub or 'Bible' in (b.get('title') or ''): continue
        lin=(b.get('bookLineage') or '').split(',')
        k=lin[1] if len(lin)>1 and lin[1] else b['objectId']
        if k not in g or (pub and not (g[k].get('originalPublisher') or g[k].get('publisher'))): g[k]=b
    L=list(g.values()); cap=collections.Counter(); R=[]
    for b in L:
        c=re.sub(r'\d{4}|copyright|©|,|\s+',' ',(b.get('copyright') or '').lower()).strip()[:40]
        pub=(b.get('originalPublisher') or b.get('publisher') or '').strip()
        lim=40 if pub in('Pratham Books','African Storybook','Book Dash','Asia Foundation','3Asafeer','Little Zebra Books','NABU','Room to Read') else 8
        if cap[c]>=lim: continue
        cap[c]+=1; R.append(b)
    return R
def score(pix):
    a=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.h,pix.w,pix.n)[:,:,:3].astype(float)/255
    sat=a.max(2)-a.min(2); paper=np.median(a.reshape(-1,3),0)
    cov=(np.abs(a-paper).sum(2)>0.25).mean(); col=(sat>0.2).mean()
    return col*2+min(cov,0.9), col, cov
def work(b):
    import pymupdf as fitz
    i=b['objectId']; out=f'{OUT}/{i}.jpg'
    if os.path.exists(out) or os.path.exists(f'{OUT}/{i}.skip'): return 0
    def skip(): open(f'{OUT}/{i}.skip','w').close(); return 0
    try:
        base=b['baseUrl']; t=urllib.parse.unquote_plus(base.rstrip('/').split('%2f')[-2])
        u=base+urllib.parse.quote(t)+'.pdf'
        r=requests.get(u,timeout=120,stream=True)
        if r.status_code!=200 or int(r.headers.get('content-length',0))>80e6: return skip()
        doc=fitz.open(stream=r.content,filetype='pdf')
        n=len(doc)
        if n<6: return skip()
        best=None
        for p in range(2,n-2):
            pg=doc[p]; z=120/max(pg.rect.width,pg.rect.height)
            s=score(pg.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False))
            if best is None or s[0]>best[0][0]: best=(s,p)
        if best is None or best[0][2]<0.25 or best[0][1]<0.05: return skip()
        pg=doc[best[1]]
        # image resolution check
        mx=0
        for im in pg.get_images(full=True): mx=max(mx,im[2],im[3])
        if mx<700: return skip()
        z=min(2200,max(1400,mx*1.3))/max(pg.rect.width,pg.rect.height)
        pix=pg.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False)
        pix.pil_save(out,format='JPEG',quality=90)
        m=dict(id='bl_'+i,file=out,title=b.get('title'),creator=(b.get('credits') or '')[:300],date=(re.findall(r'(?:19|20)\d\d',b.get('copyright') or '') or [''])[0],source='Bloom Library'+(' / '+(b.get('originalPublisher') or b.get('publisher')) if (b.get('originalPublisher') or b.get('publisher')) else ''),url='https://bloomlibrary.org/book/'+i,pdf=u,page=best[1],colorful=best[0][1],cov=best[0][2],license=b.get('license'),copyright=b.get('copyright'),w=pix.w,h=pix.h,imgres=mx)
        open(f'{OUT}/{i}.json','w',encoding='utf8').write(json.dumps(m))
        return 1
    except Exception as e:
        return skip()
if __name__=='__main__':
    R=pick(); print(len(R),flush=True)
    R=R[:int(sys.argv[1])] if len(sys.argv)>1 else R
    with ProcessPoolExecutor(20) as ex:
        n=0
        for k,x in enumerate(ex.map(work,R,chunksize=4)):
            n+=x
            if k%100==0: print(k,n,flush=True)
    print('done',n)
