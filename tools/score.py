import numpy as np
def score_arr(a):
    a=a[...,:3].astype(float)/255
    h,w=a.shape[:2]; a=a[int(h*.06):int(h*.94),int(w*.06):int(w*.94)]
    paper=np.median(a.reshape(-1,3),0)
    ch=a-a.mean(2,keepdims=True); pch=paper-paper.mean()
    col=(np.abs(ch-pch).sum(2)>0.18).mean()
    lum=a.mean(2); dark=(lum<paper.mean()-0.3).mean() if paper.mean()>0.45 else (np.abs(lum-paper.mean())>0.3).mean()
    return col*3+min(dark,0.6), float(col), float(dark)
def ok(s): return s[1]>0.07 or s[2]>0.30
