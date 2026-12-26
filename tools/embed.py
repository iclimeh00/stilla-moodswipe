import os,glob,json,sys,numpy as np
from PIL import Image
import onnxruntime as ort
from concurrent.futures import ThreadPoolExecutor
Image.MAX_IMAGE_PIXELS=None
M=np.array([0.48145466,0.4578275,0.40821073],dtype=np.float32); S=np.array([0.26862954,0.26130258,0.27577711],dtype=np.float32)
def prep(f):
    try:
        im=Image.open(f).convert('RGB'); im.draft('RGB',(448,448))
        w,h=im.size; s=224/min(w,h); im=im.resize((max(224,round(w*s)),max(224,round(h*s))),Image.BICUBIC)
        w,h=im.size; l=(w-224)//2; t=(h-224)//2; im=im.crop((l,t,l+224,t+224))
        return ((np.asarray(im,dtype=np.float32)/255-M)/S).transpose(2,0,1)
    except Exception as e: return None
if __name__=='__main__':
    fs=sorted(sum([glob.glob(f'data/{d}/*.jpg') for d in ('ia','bloom','sw','bd','aic')],[]))
    C='data/emb.npz'; cache={}
    if os.path.exists(C):
        z=np.load(C,allow_pickle=True); cache=dict(zip(z['f'],z['e']))
    todo=[f for f in fs if f not in cache]; print(len(fs),len(todo),flush=True)
    so=ort.SessionOptions(); so.intra_op_num_threads=int(os.environ.get('T','12'))
    ses=ort.InferenceSession('models/vision_model.onnx',so,providers=['CPUExecutionProvider'])
    outn=[o.name for o in ses.get_outputs()]; k=outn.index('image_embeds')
    B=32
    with ThreadPoolExecutor(8) as ex:
        for i in range(0,len(todo),B):
            b=todo[i:i+B]; X=list(ex.map(prep,b)); ok=[j for j,x in enumerate(X) if x is not None]
            if not ok: continue
            e=ses.run(None,{'pixel_values':np.stack([X[j] for j in ok])})[k]
            e/=np.linalg.norm(e,axis=1,keepdims=True)
            for j,v in zip(ok,e): cache[b[j]]=v
            if (i//B)%10==0: print(i,flush=True)
    np.savez(C,f=np.array(list(cache.keys())),e=np.stack(list(cache.values())))
    print('saved',len(cache))
