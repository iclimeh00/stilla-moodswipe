import requests, json, os, io, sys, time, random
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
import numpy as np
from score import score_arr, ok
OUT='data/ia'; os.makedirs(OUT,exist_ok=True)
H={'User-Agent':'moodswipe-research/1.0 (design reference collection)'}
def work(d):
    import pymupdf as fitz
    i=d['identifier']; out=f'{OUT}/{i}.jpg'
    if os.path.exists(out) or os.path.exists(f'{OUT}/{i}.skip'): return 0
    def skip(why=''): open(f'{OUT}/{i}.skip','w').write(why); return 0
    try:
        r=requests.get(f'https://archive.org/download/{i}/{i}.pdf',headers=H,timeout=300)
        if r.status_code!=200 or r.content[:4]!=b'%PDF': return skip('nopdf %s'%r.status_code)
        doc=fitz.open(stream=r.content,filetype='pdf'); n=len(doc)
        if n<8: return skip('short')
        idx=list(range(3,n-3)); 
        if len(idx)>70: idx=[idx[int(j*len(idx)/70)] for j in range(70)]
        best=None
        for p in idx:
            pg=doc[p]; z=110/max(pg.rect.width,pg.rect.height)
            pix=pg.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False)
            s=score_arr(np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.h,pix.w,pix.n))
            if ok(s) and (best is None or s[0]>best[0][0]): best=(s,p)
        if best is None: return skip('noillus')
        pg=doc[best[1]]; mx=0
        for im in pg.get_images(full=True): mx=max(mx,im[2],im[3])
        z=min(2400,max(1600,mx))/max(pg.rect.width,pg.rect.height)
        pix=pg.get_pixmap(matrix=fitz.Matrix(z,z),alpha=False)
        pix.pil_save(out,format='JPEG',quality=90)
        m=dict(id='ia_'+i,file=out,title=d.get('title'),creator=d.get('creator'),date=(d.get('date') or '')[:4],source='Internet Archive',url=f'https://archive.org/details/{i}/page/n{best[1]}',pdf=f'https://archive.org/download/{i}/{i}.pdf',page=best[1],colorful=best[0][1],cov=best[0][2],tag=d['tag'],w=pix.w,h=pix.h,imgres=mx,license='public domain')
        open(f'{OUT}/{i}.json','w',encoding='utf8').write(json.dumps(m))
        return 1
    except Exception as e:
        return skip(repr(e)[:200])
if __name__=='__main__':
    c=json.load(open('data/ia_cands.json')); L=list(c.values()); random.seed(1); random.shuffle(L)
    if len(sys.argv)>1: L=L[:int(sys.argv[1])]
    t=time.time(); n=0
    with ProcessPoolExecutor(int(os.environ.get('NP','16'))) as ex:
        for k,x in enumerate(ex.map(work,L)):
            n+=x
            if k%50==0: print(k,n,int(time.time()-t),flush=True)
    print('done',n)
