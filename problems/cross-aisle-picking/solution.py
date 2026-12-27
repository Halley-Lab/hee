import numpy as np
SOLVER="@2018cx"
HARNESS="dot"
MODEL="undisclosed"
METHOD="Whole-swap-neighborhood tabu search with exact bipartite matching deltas, greedy co-occurrence initialization, and adaptive perturbation."
def setup():
    j=np.arange(8)
    sub=(np.arange(256)[:,None] >> j)&1
    a,b=np.triu_indices(8,1)
    cb=(sub[:,a]*sub[:,b]).astype(np.int64) @ (1 << np.arange(28))
    cnt=sub.sum(axis=1).astype(np.int8)
    ex=np.array([np.nonzero(sub[:,k]==0)[0] for k in j])
    return j,sub.astype(np.uint16),a,b,cb,cnt,ex
def parts(positions,o,P):
    j,sub,a,b,cb,cnt,ex=P
    loc=positions[o]
    r=loc//8;c=loc%8
    conflicts=((r[:,a]==r[:,b]) | (c[:,a]==c[:,b])).astype(np.int64) @ (1 << np.arange(28))
    ok=(conflicts[:,None]&cb)==0
    # For each deleted edge, compute maximum valid size and maximum matchings.
    sz=np.where(ok[:,ex],cnt[ex],np.int8(-1))
    m=sz.max(axis=2)
    best=sz==m[:,:,None]
    orig=m.max(axis=1)+ok[:,-1]
    # Vertices covered by every maximum matching. An inserted edge increases
    # matching size iff both endpoints can each be unmatched in a maximum
    # matching, since the two alternating reachability regions are disjoint.
    both=((1<<r)|(256<<c)).astype(np.uint16) @ sub.T
    never=np.bitwise_and.reduce(np.where(best,both[:,ex],np.uint16(65535)),axis=2)
    rnever=never&255
    cnever=never>>8
    essential=(orig[:,None]-m).astype(np.int8)
    rfree=((rnever[:,:,None] >> j)&1)==0
    cfree=((cnever[:,:,None] >> j)&1)==0
    d=(rfree[:,:,:,None]&cfree[:,:,None,:]).reshape(-1,8,64).astype(np.int8)-essential[:,:,None]
    return d,essential,orig

def solve(inp):
    steps=720
    rng=np.random.default_rng(12345)
    o=np.array(inp["orders"])
    P=setup()
    ps=np.arange(64)
    bypart=np.empty((64,16),np.int16)
    for p in ps:
        bypart[p]=np.nonzero((o==p).any(1))[0]
    membership=np.zeros((64,len(o)),dtype=bool)
    membership[ps[:,None],bypart]=True
    W=membership.astype(np.int16) @ membership.T.astype(np.int16)
    byedge=np.argsort(o.ravel(),kind="stable").reshape(64,16)
    oe=np.zeros((64,len(o)),np.int16)
    oe[o.ravel(),np.repeat(np.arange(len(o)),8)]=np.arange(o.size)+1
    key=oe[:,None,:]*(membership[None,:,:])
    key=np.sort(key,axis=2)[:,:,-int(W[~np.eye(64,dtype=bool)].max()):]
    # Greedy initialization using weighted part co-occurrence.
    pos=np.full(64,-1,np.int16)
    for e in range(64):
        mask=(pos>=0)&((pos//8==e//8)|(pos%8==e%8))
        sig=W[:,mask].sum(1)+rng.random(64)*0.1-10000*(pos>=0)
        pos[np.argmax(sig)]=e
    d0,e0,sc=parts(pos,o,P)
    best=int(sc.sum());bestpos=pos.copy()
    cur=best
    last=0
    tabu=np.zeros((64,64),dtype=np.int16)
    for step in range(1,steps+1):
        if step-last>160:
            if rng.random()<0.7:
                pos=bestpos.copy()
            for k in range(4+int(rng.integers(5))):
                a,b=rng.choice(64,2,replace=False)
                pos[a],pos[b]=pos[b],pos[a]
            d0,e0,sc=parts(pos,o,P)
            cur=int(sc.sum())
            tabu.fill(0)
            last=step
        D=d0.reshape(-1,64)[byedge].sum(axis=1,dtype=np.int16)
        pad=np.concatenate((np.zeros(1,dtype=np.int8),e0.ravel()))
        E=pad[key].sum(axis=2,dtype=np.int16)
        # Sum hypothetical single-edge relocations. When both parts occur
        # in an order, its edge set stays unchanged; both hypothetical
        # relocations duplicate an existing edge and lose one iff the
        # deleted edge was essential. E restores that loss.
        ds=D[:,pos]+E
        ds=ds+ds.T
        forbid=tabu[:,pos]>step
        forbid=forbid|forbid.T
        ds2=ds.astype(float)+rng.random((64,64))*0.9
        ds2[forbid & (ds+cur>=best)]+=1000
        ds2[ps,ps]=10000
        a,b=divmod(int(np.argmin(ds2)),64)
        tabu[a,pos[a]]=step+int(rng.integers(7,15))
        tabu[b,pos[b]]=step+int(rng.integers(7,15))
        old=cur
        cur+=int(ds[a,b])
        pos[a],pos[b]=pos[b],pos[a]
        aff=np.flatnonzero(membership[a]|membership[b])
        oo=o[aff]
        dn,en,sn=parts(pos,oo,P)
        actual=int(sn.sum()-sc[aff].sum())
        if actual!=cur-old:
            raise RuntimeError("delta mismatch")
        d0[aff]=dn;e0[aff]=en;sc[aff]=sn
        if cur<best:
            best=cur;bestpos=pos.copy();last=step
    return bestpos.tolist()
