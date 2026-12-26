import requests,json,os,time
from concurrent.futures import ThreadPoolExecutor
OUT='data/aic'; os.makedirs(OUT,exist_ok=True)
H={'User-Agent':'moodswipe-research/1.0 (design reference collection)','AIC-User-Agent':'moodswipe-research (iclimehmetemre@gmail.com)'}
Q=["children's book illustration","picture book","nursery rhyme","fairy tale illustration","woodblock print landscape","ukiyo-e animals","poster lithograph","art nouveau poster","textile design pattern","wallpaper design","folk art painting","naive painting","watercolor landscape","gouache","pastel drawing","color woodcut","linocut","screenprint","paper cut","collage","miniature painting","illuminated manuscript","botanical watercolor","bird illustration","toy design","book cover design","alphabet","storybook","animals drawing color","moon night landscape","village scene","garden painting","sea boats print","winter snow print","fable illustration","stencil print","embroidery sampler","quilt","ceramic tile design","playing cards","calendar print","travel poster","bauhaus","arts and crafts design","mingei","kamishibai","scroll painting animals","still life color lithograph","pochoir","chromolithograph"]
def search(q):
    R=[]
    for p in (1,2):
        try:
            r=requests.get('https://api.artic.edu/api/v1/artworks/search',params={'q':q,'query[term][is_public_domain]':'true','limit':100,'page':p,'fields':'id,title,artist_display,date_display,image_id,is_public_domain,classification_title,thumbnail'},headers=H,timeout=60).json()
            R+=r.get('data',[])
        except Exception as e: print('err',q,e)
        time.sleep(1)
    return R
if not os.path.exists('data/aic_all.json'):
    A={}
    for q in Q:
        for x in search(q):
            if x.get('image_id') and x.get('is_public_domain'): A[x['id']]=x
        print(q,len(A),flush=True)
    json.dump(list(A.values()),open('data/aic_all.json','w'))
A=json.load(open('data/aic_all.json')); print(len(A))
def dl(x):
    out=f"{OUT}/{x['id']}.jpg"
    if os.path.exists(out): return 0
    try:
        r=requests.get(f"https://www.artic.edu/iiif/2/{x['image_id']}/full/1686,/0/default.jpg",headers=H,timeout=90)
        if r.status_code!=200 or len(r.content)<40000: return 0
        open(out,'wb').write(r.content)
        t=x.get('thumbnail') or {}
        json.dump(dict(id='aic_%s'%x['id'],file=out,title=x['title'],creator=(x.get('artist_display') or '').split('\n')[0],date=x.get('date_display') or '',source='Art Institute of Chicago',url=f"https://www.artic.edu/artworks/{x['id']}",license='CC0 public domain'),open(f"{OUT}/{x['id']}.json",'w',encoding='utf8'))
        return 1
    except Exception: return 0
with ThreadPoolExecutor(4) as ex: print('done',sum(ex.map(dl,A)))
