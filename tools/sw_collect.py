import requests,json,os,collections,random
from concurrent.futures import ThreadPoolExecutor
UA={"User-Agent":"Mozilla/5.0 moodswipe-research"}
OUT='data/sw'; os.makedirs(OUT,exist_ok=True)
def page(p):
    for _ in range(3):
        try: return requests.get(f'https://storyweaver.org.in/api/v1/illustrations-search?page={p}&per_page=100',headers=UA,timeout=60).json()['data']
        except Exception as e: pass
    return []
if not os.path.exists('data/sw_all.json'):
    with ThreadPoolExecutor(8) as ex: A=[x for d in ex.map(page,range(1,101)) for x in d]
    json.dump(A,open('data/sw_all.json','w'))
A=json.load(open('data/sw_all.json')); print(len(A))
random.seed(2); random.shuffle(A); cap=collections.Counter(); R=[]
for x in A:
    if x.get('created_by_children') or not x.get('illustrators') or not x.get('imageUrls'): continue
    s=max(x['imageUrls'][0]['sizes'],key=lambda s:s['width'])
    if s['width']<1000 or s['height']<600: continue
    k=x['illustrators'][0]['slug']
    if cap[k]>=6: continue
    cap[k]+=1; R.append((x,s))
print(len(R),len(cap))
def dl(t):
    x,s=t; out=f"{OUT}/{x['id']}.jpg"
    if os.path.exists(out): return 0
    try:
        r=requests.get(s['url'],headers=UA,timeout=60)
        if r.status_code!=200 or len(r.content)<20000: return 0
        open(out,'wb').write(r.content)
        m=dict(id='sw_'+x['id'],file=out,title=x['title'],creator=', '.join(i['name'].strip() for i in x['illustrators']),date='',source='StoryWeaver / '+((x.get('publisher') or {}).get('name') or ''),url='https://storyweaver.org.in/illustrations/'+x['slug'],license='cc-by-4.0',w=int(s['width']),h=int(s['height']))
        json.dump(m,open(f"{OUT}/{x['id']}.json",'w',encoding='utf8')); return 1
    except Exception: return 0
with ThreadPoolExecutor(16) as ex: print('done',sum(ex.map(dl,R)))
