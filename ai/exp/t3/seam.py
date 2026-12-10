"""Select a single visible source per texel and feather only label transitions."""
import numpy as np
from scipy.ndimage import gaussian_filter


def blend(tex,view,weight,color,shape):
    n=int(np.prod(shape))
    if not len(tex):
        return np.zeros((*shape,3),np.float32),np.zeros(n,bool)
    order=np.lexsort((-weight,tex))
    idx=tex[order]
    seq=np.arange(len(idx))
    first=np.r_[True,idx[1:]!=idx[:-1]]
    rank=seq-np.maximum.accumulate(np.where(first,seq,0))
    use=rank<4
    row,slot,src=idx[use],rank[use],order[use]
    labels=np.full((n,4),-1,np.int16)
    weights=np.zeros((n,4),np.float32)
    labels[row,slot]=view[src]
    weights[row,slot]=weight[src]
    seen=weights[:,0]>0
    denom=np.bincount(tex,weight,minlength=n)
    luminance=np.bincount(tex,weight*(color@np.array([.2126,.7152,.0722])),minlength=n)/np.maximum(denom,1e-12)
    grad=np.gradient(np.log(np.maximum(luminance.reshape(shape),1e-5)))
    penalty=.8*(1+np.minimum(1,5*np.hypot(*grad))).astype("float32")
    unary=-np.log(np.maximum(weights,1e-30)/np.maximum(weights[:,:1],1e-30))
    unary[labels<0]=1e10
    labels=labels.reshape(*shape,4)
    base=unary.reshape(*shape,4)
    state=labels[:,:,0].copy()
    parity=np.indices(shape).sum(axis=0)%2
    for _ in range(6):
        for phase in (0,1):
            energy=base.copy()
            padded=np.pad(state,1,constant_values=-1)
            for nbr in (padded[:-2,1:-1],padded[2:,1:-1],padded[1:-1,:-2],padded[1:-1,2:]):
                energy+=(nbr[:,:,None]!=labels)*(penalty*(nbr>=0))[:,:,None]
            candidate=np.take_along_axis(labels,np.argmin(energy,axis=2)[:,:,None],axis=2)[:,:,0]
            active=(parity==phase)&seen.reshape(shape)
            state[active]=candidate[active]
    out=np.zeros((n,3),np.float32)
    total=np.zeros(n,np.float32)
    for v in np.unique(state[state>=0]):
        sel=view==v
        t=tex[sel]
        w=gaussian_filter((state==v).astype("float32"),1.5,truncate=2).ravel()[t]
        out[t]+=color[sel]*w[:,None]
        total[t]+=w
    return (out/np.maximum(total[:,None],1e-20)).reshape(*shape,3),seen
