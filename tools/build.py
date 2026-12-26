import json,os,hashlib,random
from PIL import Image
from concurrent.futures import ProcessPoolExecutor
Image.MAX_IMAGE_PIXELS=None
PUB='site/public'
def one(p):
    try:
        m=json.load(open(os.path.splitext(p['f'])[0]+'.json',encoding='utf8'))
        h=hashlib.sha1(m['id'].encode()).hexdigest()[:12]
        im=Image.open(p['f']).convert('RGB'); bg=im
        big=f'img/{h}.webp'; th=f'thumb/{h}.webp'
        a=im.copy(); a.thumbnail((2000,2000),Image.LANCZOS); a.save(f'{PUB}/{big}','WEBP',quality=86,method=4)
        b=im.copy(); b.thumbnail((480,480),Image.LANCZOS); b.save(f'{PUB}/{th}','WEBP',quality=78)
        return dict(id=h,img=big,thumb=th,title=m.get('title') or '',creator=m.get('creator') or '',date=m.get('date') or '',source=m.get('source') or '',url=m.get('url') or '',license=m.get('license') or '',w=a.size[0],h=a.size[1])
    except Exception as e:
        print('fail',p['f'],e); return None
if __name__=='__main__':
    os.makedirs(f'{PUB}/img',exist_ok=True); os.makedirs(f'{PUB}/thumb',exist_ok=True)
    P=json.load(open('data/picked.json'))
    with ProcessPoolExecutor(16) as ex: R=[r for r in ex.map(one,P,chunksize=8) if r]
    random.seed(7); random.shuffle(R)
    json.dump(R,open(f'{PUB}/items.json','w',encoding='utf8'),ensure_ascii=False)
    print(len(R))
