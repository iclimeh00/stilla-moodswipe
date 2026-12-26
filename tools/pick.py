import os,json,sys,numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer
N=int(sys.argv[1]) if len(sys.argv)>1 else 1000
z=np.load('data/emb.npz',allow_pickle=True); F=[str(x).replace(chr(92),'/') for x in z['f']]; E=z['e'].astype(np.float32)
tok=Tokenizer.from_file('models/tokenizer.json'); 
ses=ort.InferenceSession('models/text_model.onnx',providers=['CPUExecutionProvider'])
def temb(ts):
    rows=[e.ids[:77] for e in tok.encode_batch(ts)]
    ids=np.array([r+[49407]*(77-len(r)) for r in rows],dtype=np.int64)
    am=np.array([[1]*len(r)+[0]*(77-len(r)) for r in rows],dtype=np.int64)
    names=[i.name for i in ses.get_inputs()]; feed={'input_ids':ids}
    if 'attention_mask' in names: feed['attention_mask']=am
    o=ses.run(None,feed); k=[x.name for x in ses.get_outputs()].index('text_embeds'); e=o[k]
    return e/np.linalg.norm(e,axis=1,keepdims=True)
GOOD=["a beautiful children's picture book illustration","a painted storybook illustration","a decorative illustrated book page","a watercolor illustration","a colorful illustration with characters","an ornamental pattern or textile design","a botanical or animal illustration","a vintage color poster or print","a color woodblock print","a folk art painting","a landscape painting"]
BAD=["a page of plain text","a scanned page with only text","a title page","a photograph of real people","a photograph of an object","a photograph of a sculpture or vase","a diagram or chart","a worksheet with exercises","a map","a table of numbers","a blank page","a book cover binding","an advertisement","a crude amateur clipart drawing","a child's scribble drawing","a religious painting of saints","a nude figure","a scary or violent image","a black and white portrait etching","a pencil sketch study"]
T=temb(GOOD+BAD); L=100*E@T.T; P=np.exp(L-L.max(1,keepdims=True)); P/=P.sum(1,keepdims=True)
good=P[:,:len(GOOD)].sum(1)
keep=np.where(good>float(os.environ.get('TH','0.6')))[0]
print('total',len(F),'kept',len(keep))
import collections; print(collections.Counter(F[i].split('/')[1] for i in keep))
X=E[keep]
rng=np.random.default_rng(0); K=min(N,len(keep))
# k-means++-ish init via farthest point, then Lloyd; pick best-scoring member of each cluster
sel=[int(np.argmax(good[keep]))]; d=1-X@X[sel[0]]
while len(sel)<K:
    j=int(np.argmax(d)); sel.append(j); d=np.minimum(d,1-X@X[j])
C=X[sel].copy()
for it in range(12):
    a=np.argmax(X@C.T,1)
    for k in range(K):
        m=X[a==k]
        if len(m): c=m.mean(0); C[k]=c/np.linalg.norm(c)
a=np.argmax(X@C.T,1); g=good[keep]; sel=[]
for k in range(K):
    idx=np.where(a==k)[0]
    if len(idx): sel.append(int(idx[np.argmax(g[idx]+0.3*(X[idx]@C[k]))]))
print(collections.Counter(F[keep[j]].split('/')[1] for j in sel))
out=[]
for j in sorted(sel,key=lambda j:-g[j]):
    if not out or (X[out]@X[j]).max()<0.88: out.append(j)
d=1-(X@X[out].T).max(1)
while len(out)<K:
    j=int(np.argmax(d*(0.5+g))); 
    if d[j]<0.12: break
    out.append(j); d=np.minimum(d,1-X@X[j])
sel=out
print(collections.Counter(F[keep[j]].split('/')[1] for j in sel))
S=X[sel]@X[sel].T; np.fill_diagonal(S,0); print('max pair sim',S.max(),'mean nearest',S.max(1).mean())
json.dump([dict(f=F[keep[j]],good=float(good[keep[j]])) for j in sel],open('data/picked.json','w'))
print('picked',len(sel))
