SOLVER = "@jweihe"
AFFILIATION = "Halley-Lab"
HARNESS = "codex"
MODEL = "gpt-6.2-astra"
REASONING_EFFORT = "xhigh"
METHOD = "Use coarse-to-fine entropic pricing to initialize a transport tree. A primal network simplex updates exact binary-rational flows on the sparse graph, followed by full-support dual pricing."

import numpy as np
from scipy.sparse import csr_matrix
from scipy.sparse.csgraph import minimum_spanning_tree, breadth_first_order


def path(node, target, parent, subsets):
    route=[]
    while not subsets[node]&target:
        route.append(node)
        node=parent[node]
    return route

def simplex(E,h,n,m,a,b,unit,B):
    k=n+m
    I=E//m
    J=E%m+n
    if B is None:
        graph=csr_matrix((h-h.min()+1,(I,J)),shape=(k,k))
        T=minimum_spanning_tree(graph)
    else:
        T=csr_matrix((np.ones(len(B)),(B//m,B%m+n)),shape=(k,k))
    order,parent=breadth_first_order(T,0,directed=False)
    if len(order)<k:return None
    parent=parent.tolist()
    order=order[1:].tolist()
    v=np.arange(1,k)
    p=np.asarray(parent[1:])
    basic=np.searchsorted(E,np.minimum(v,p)*m+np.maximum(v,p)-n)
    # Store descendant sets as bit vectors. Each tree cut then gives a potential update.
    sub=[1<<v for v in range(k)]
    net=np.r_[a,-b]*(2**32)
    for w in reversed(order):
        sub[parent[w]]|=sub[w]
        net[parent[w]]+=net[w]
    polarity=np.where(v<n,1,-1)
    q=net[1:]*polarity
    bad=q<0
    art=basic[bad]
    # Negative initial tree flows become expensive reverse arcs during phase I.
    ta=np.r_[I,J[art]].tolist()
    he=np.r_[J,I[art]].tolist()
    cost=np.r_[h,-h[art]+unit*40]
    basic[bad]=len(E)+np.arange(len(art))
    pe=[-1]+basic.tolist()
    flow=np.zeros(len(cost))
    flow[basic]=np.abs(q)
    flow=flow.tolist()
    pot=np.r_[0.,polarity*np.where(bad,-1,1)*cost[basic]]
    for w in order:pot[w]+=pot[parent[w]]
    for band in (.16,.65,np.inf):
        ids=np.flatnonzero(h<band*unit)
        c,ii,jj=h[ids],I[ids],J[ids]
        while True:
            gap=c-pot[ii]+pot[jj]
            neg=np.flatnonzero(gap< -1e-11)
            if not len(neg):break
            for e in ids[neg[np.argsort(gap[neg])]].tolist():
                s,t=ta[e],he[e]
                dd=h[e]-pot[s]+pot[t]
                if dd>=-1e-11:continue
                A=path(s,1<<t,parent,sub)
                Z=path(t,1<<s,parent,sub)
                moves=[(w,1 if he[pe[w]]==w else -1) for w in A]+[(w,1 if ta[pe[w]]==w else -1) for w in Z]
                delta,leave=min((flow[pe[w]],w) for w,d in moves if d<0)
                flow[e]=delta
                for w,d in moves:flow[pe[w]]+=d*delta
                mask=sub[leave]
                if leave in Z:s,t=t,s;dd=-dd
                # Move the detached subtree and reverse the path to its new root.
                for w in A+Z:
                    sub[w]^=mask
                w=s;side=0
                while True:
                    nxt=parent[w]
                    sub[w],side=mask^side,sub[w]^mask
                    pe[w],e=e,pe[w]
                    parent[w]=t
                    if w==leave:break
                    t,w=w,nxt
                active=np.unpackbits(np.frombuffer(mask.to_bytes((k+7)//8,"little"),np.uint8),bitorder="little")[:k].view(bool)
                np.add(pot,dd,where=active,out=pot)
    weights=np.asarray(flow[:len(E)])
    weights[art]-=flow[len(E):]
    pos=weights!=0
    return E[pos],weights[pos]/2**32,pot


def solve(inp):
    x,y,a,b=[inp[k] for k in ("x","y","a","b")]
    n,m=len(a),len(b)
    d=x.shape[1]
    unit=np.sqrt(x.var()*y.var()*d)*n**(-2/d)
    exact=(-2*x)@y.T
    exact+=np.sum(x*x,1)[:,None]
    exact+=np.sum(y*y,1)
    C=exact.astype("f")
    eps=np.float32(3*unit)
    K=np.exp(-C/eps)
    v=np.ones(m,dtype="f")
    ar=a.astype("f");br=b.astype("f")
    for it in range(4):
        u=ar/(K@v)
        v=br/(K.T@u)
    F=eps*np.log(u);G=eps*np.log(v)
    f=np.zeros(n);g=np.zeros(m)
    del K
    B=None
    # Anneal the sparse kernels, then price and solve the unregularized problem.
    for epoch in range(9):
        f+=F;g+=G
        C-=F.astype("f")[:,None];C-=G.astype("f")
        r=C.min(1);s=C.min(0)
        pad=np.float32(unit*(5 if epoch==0 else 2.5))
        E=np.flatnonzero(C<np.maximum((r+pad)[:,None],s+pad))
        if B is not None:E=np.union1d(B,E)
        i,j=E//m,E%m
        h=C.ravel()[E].astype(float)
        F=np.zeros(n);G=np.zeros(m)
        if epoch<3:
            for factor,count,cut in (((.85,16,3.),(.25,20,2.)),((.10,30,1.2),(.03,45,.6)),((.012,65,.65),(.003,100,.3)))[epoch]:
                ptr=np.searchsorted(i,np.arange(n+1))
                r=np.minimum.reduceat(h,ptr[:-1])
                s=np.full(m,np.inf);np.minimum.at(s,j,h-r[i])
                eps=unit*factor
                K=csr_matrix((np.exp((r[i]+s[j]-h)/eps),j,ptr),shape=(n,m))
                KT=K.T.tocsr()
                u=a/(K@np.ones(m));v=b/(KT@u)
                for it in range(count):
                    uu=a/np.maximum(K@v,1e-90)
                    u=uu*np.sqrt(uu/u)
                    vv=b/np.maximum(KT@u,1e-90)
                    v=vv*np.sqrt(vv/v)
                du=r+eps*np.log(u);dv=s+eps*np.log(v)
                F+=du;G+=dv
                h-=du[i]+dv[j]
                rr=np.minimum.reduceat(h,ptr[:-1])
                ss=np.full(m,np.inf);np.minimum.at(ss,j,h)
                keep=h<np.maximum(rr[i],ss[j])+cut*unit
                i,j,h=i[keep],j[keep],h[keep]
            continue
        h=exact[i,j]-f[i]-g[j]
        res=simplex(E,h,n,m,a,b,unit,B)
        if res is None:
            # Reprice a denser neighborhood if the restricted graph lacks a feasible spanning basis.
            unit*=2
            continue
        B,mass,P=res
        F=P[:n];G=-P[n:]
        U=f+F;V=g+G
        if min(mass)>0 and all(np.max(U[k:k+128,None]+V-exact[k:k+128])<2e-11 for k in range(0,n,128)):
            return {"source":B//m,"target":B%m,"mass":mass,"u":U,"v":V}
    raise ValueError("transport pricing stalled")
