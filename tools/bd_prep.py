import os,glob,json,shutil,re
from PIL import Image
OUT='data/bd'; os.makedirs(OUT,exist_ok=True); R='data/bookdash-books'
n=0
for d in sorted(os.listdir(R)):
    fs=sorted(f for f in glob.glob(f'{R}/{d}/en/images/*.jpg') if re.match(r'\d+\.jpg',os.path.basename(f)))
    if len(fs)<4: continue
    f=fs[len(fs)//2]; im=Image.open(f)
    if max(im.size)<1000: continue
    shutil.copy(f,f'{OUT}/{d}.jpg')
    json.dump(dict(id='bd_'+d,file=f'{OUT}/{d}.jpg',title=d.replace('-',' ').title(),creator='Book Dash',date='',source='Book Dash',url=f'https://bookdash.org/?s={d.replace("-","+")}',license='cc-by-4.0',w=im.size[0],h=im.size[1]),open(f'{OUT}/{d}.json','w'))
    n+=1
print(n)
