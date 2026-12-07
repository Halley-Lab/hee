import numpy as np
from scipy.spatial.distance import cdist
from scipy.special import roots_legendre
from scipy.linalg import solve as linsolve

FORMALIZER = "@2018cx"
HARNESS = "dot"
MODEL = "undisclosed"

def match(a,b,x,y):
   pa=a.copy()
   pb=b.copy()
   m,n=len(a),len(b)
   D=cdist(x,y,'sqeuclidean')
   ii=[];jj=[];ww=[]
   for k in np.argsort(D,axis=None):
       i,j=divmod(int(k),n)
       w=min(pa[i],pb[j])
       if w>0:
           ii.append(i);jj.append(j);ww.append(w)
           pa[i]-=w;pb[j]-=w
   if pa.sum() or pb.sum():
       raise ValueError('alignment failed')
   return np.asarray(ww),x[ii],y[jj]

def Kmat(x,y,e,dtype):
 x,y,e=(np.asarray(z,dtype=dtype) for z in [x,y,e])
 if dtype==np.float64:
  return np.exp(-cdist(x,y,'sqeuclidean')/e)
 K=np.zeros((len(x),len(y)),dtype=dtype)
 for i in range(x.shape[1]): K+=(x[:,None,i]-y[None,:,i])**2
 return np.exp(-K/e)
def scal(a,b,K,tp):
 a,b=np.asarray(a,dtype=tp),np.asarray(b,dtype=tp)
 v=np.ones_like(b)
 for i in range(30000):
  u=a/(K@v)
  nv=b/(K.T@u)
  if i%10==0 and np.max(np.abs(nv/v-1))<=4*np.finfo(tp).eps: return u,nv
  v=nv
 raise RuntimeError(f'scaling fail {tp}')

def sym(a,K):
  u=np.sqrt(a)
  for t in range(150):
   nu=np.sqrt(u*a/(K@u))
   if np.max(abs(nu/u-1))<=3*np.finfo(float).eps:return nu,nu
   u=nu
  return scal(a,a,K,np.float64)

def cross(a,b,K):
  def evaluate(f):
   v=np.exp(f)
   u=a/(K@v)
   P=(u[:,None]*K)*v[None,:]
   c=P.sum(0)
   return v,u,P,c
  v=np.ones_like(b)
  for j in range(8): v=b/(K.T@(a/(K@v)))
  f=np.log(v);f-=f[-1]
  for j in range(18):
   v,u,P,c=evaluate(f)
   if np.max(abs(c/b-1))<=2e-12:return u,v
   J=np.diag(c)-(P.T/a[None,:])@P
   G=J[:-1,:-1]
   h=linsolve(G,(b-c)[:-1],assume_a='pos')
   cur=np.max(np.abs(c-b)/b)
   improve=False
   for lam in [1.,.5,.25,.125,.0625]:
    f1=f+np.r_[lam*h,0]
    if np.max(abs(f1))>500:continue
    vn,un,Q,cn=evaluate(f1)
    if np.max(np.abs(cn-b)/b)<cur:
     f=f1;improve=True;break
   if not improve:break
  v,u,_,_=evaluate(f)
  return u,v

def cross80(a,b,K):
   tp=np.longdouble
   _,v0=cross(np.asarray(a,float),np.asarray(b,float),np.asarray(K,float))
   f=np.log(np.asarray(v0,tp));f-=f[-1]
   tol=12*np.finfo(tp).eps
   for _ in range(8):
      v=np.exp(f);u=a/(K@v)
      P=(u[:,None]*K)*v
      r=b-P.sum(0)
      if np.max(abs(r/b))<=tol:return u,v
      Z=np.asarray(P,float)
      J=np.diag(np.asarray(P.sum(0),float))-(Z.T/np.asarray(a,float)[None,:])@Z
      h=linsolve(J[:-1,:-1],np.asarray(r[:-1],float),assume_a='pos')
      f[:-1]+=h.astype(tp)
   for i in range(2000):
      v=np.exp(f);u=a/(K@v);nv=b/(K.T@u)
      if i%5==0 and np.max(abs(nv/v-1))<=tol:return u,nv
      f=np.log(nv)
   return scal(a,b,K,tp)
def sym80(a,K):
   tp=np.longdouble
   u=np.asarray(sym(np.asarray(a,float),np.asarray(K,float))[0],tp)
   for _ in range(80):
      nu=np.sqrt(u*a/(K@u))
      if np.max(abs(nu/u-1))<=8*np.finfo(tp).eps:return nu,nu
      u=nu
   return scal(a,a,K,tp)

def hybrid(a,b,x,y,e,nq=3):
   w,u,v=match(a,b,x,y)
   near=np.linalg.norm(v-u,axis=1)<.04*np.sqrt(e)
   # Treat long-bin transport as transfer of weights, not large displacement of a tiny atom.
   fixed_u,fixed_v=u[~near],v[~near]
   wu,wv=w[near],w[~near]
   p0=np.r_[wu,wv,np.zeros_like(wv)]; dh=np.r_[np.zeros_like(wu),-wv,wv]
   u0=np.r_[u[near],fixed_u,fixed_v]; h=np.r_[v[near]-u[near],np.zeros_like(fixed_u),np.zeros_like(fixed_v)]
   dtype=np.longdouble
   a,x,u0,h,p0,dh=(np.asarray(w,dtype=dtype) for w in (a,x,u0,h,p0,dh))
   xs,ws=roots_legendre(nq); out=[]
   for t,k in zip((xs+1)*.5,ws*.5):
      n=u0+t*h;p=p0+t*dh
      G=Kmat(x,n,e,dtype);M=Kmat(n,n,e,dtype)
      z,v=cross80(a,p,G);z0,v0=sym80(p,M)
      T=z[:,None]*G*v[None,:];Q=z0[:,None]*M*v0[None,:]
      wt=e*np.sum(dh*(np.log(v)-.5*(np.log(z0)+np.log(v0))))
      xc=(n[None,:,:]-x[:,None,:])*h[None,:,:]
      yc=(n[None,:,:]-n[:,None,:])*h[None,:,:]
      dx=2*np.sum((T*np.sum(xc,axis=2)).ravel())
      dy=2*np.sum((Q*np.sum(yc,axis=2)).ravel())
      out.append(k*(wt+dx-dy))
   return float(np.sum(out))

def solve(inp):
   x,a,y,b,e=inp
   return hybrid(a,b,x,y,e)
