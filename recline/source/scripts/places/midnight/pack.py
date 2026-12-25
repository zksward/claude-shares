"""Step 5: denoise the light, weld the meshes, and write the web files."""
import json, gzip, sys, numpy as np, os
from PIL import Image
W='work/'; BD=sys.argv[1] if len(sys.argv)>1 else W; OUT='/home/user/lab/web/public/library/'; os.makedirs(OUT,exist_ok=True)
D=np.load(W+'mesh.npz'); J=json.load(open(W+'raw.json')); O,M=J['objs'],J['mats']
P,N,uv0,uv1,MAT,OBJ,sm=(D[k] for k in ('P','N','uv0','uv1','MAT','OBJ','smap')); bk=D['books']
load=lambda n:np.load(p if os.path.exists(p:=f'{BD}/b_{n}.npy') else f'{BD}/b_{n}_None.npy')
def denoise(imgs,mask,nor=None):
    """Open Image Denoise over the atlas, with the empty gaps filled first."""
    from scipy.ndimage import distance_transform_edt
    ix=distance_transform_edt(~mask,return_distances=False,return_indices=True); out=[]
    for a in imgs:
        f=np.ascontiguousarray(a[ix[0],ix[1]]); out.append(oidn_run(f,nor))
    return [o[ix[0],ix[1]] for o in out]
def oidn_run(f,nor=None):
    import pyoidn
    return np.maximum(pyoidn.denoise(f,filter_type='RTLightmap') if 'filter_type' in pyoidn.denoise.__code__.co_varnames else pyoidn.denoise(f,hdr=True),0)
def enc(a,top): return (np.clip(a/top,0,1)**(1/3)*255+.5).astype('u1')
lum=lambda a:a@np.array([.3,.5,.2],'f4')
TOP=dict(warm=3.0,sky=1.5); meta=dict(top=TOP)
a0=load('map_warm_0'); RES=a0.shape[0]
# which texels belong to a chart: rasterise the charts' triangles
from PIL import ImageDraw
mk=Image.new('L',(RES*2,RES*2)); dr=ImageDraw.Draw(mk)
for t in uv1[sm]*RES*2: dr.polygon([tuple(x) for x in t],fill=255)
mask=np.asarray(mk.resize((RES,RES),Image.BOX))>120
for layer in ('warm','sky'):
    E=[load(f'map_{layer}_{d}') for d in range(3)]; E=denoise(E,mask)
    c=sum(E)/3; l=np.stack([lum(e) for e in E],-1); r=l/(l.sum(-1,keepdims=True)+1e-6)
    Image.fromarray(enc(c,TOP[layer])[::-1]).save(OUT+f'lm_{layer}.webp',quality=92,method=4)
    Image.fromarray((np.sqrt(np.clip(r,0,1))*255+.5).astype('u1')[::-1]).save(OUT+f'ld_{layer}.webp',quality=86,method=4)
    b=load(f'books_{layer}'); H,BW=b.shape[:2]; q=b.reshape(H//4,4,BW//4,4,3).transpose(0,2,1,3,4)  # smooth inside each book's own block
    k=np.array([[.6,.4,0,0],[.25,.5,.25,0],[0,.25,.5,.25],[0,0,.4,.6]]); q=np.einsum('ij,abjkc,kl->abilc',k,q,k.T)
    Image.fromarray(enc(q.transpose(0,2,1,3,4).reshape(H,BW,3),TOP[layer])).save(OUT+f'books_{layer}.png')  # row 0 = v 0
# probes
G=(10,23,9); pr=[]
for layer in ('warm','sky'):
    p=load(f'probes_{layer}'); s=p.shape[0]//2; p=p.reshape(s,2,s,2,3).mean((1,3)).reshape(-1,3)[:np.prod(G)*6].reshape(6,*G,3)
    t=p.sum((0,4)); dead=t<1e-5*1
    from scipy.ndimage import distance_transform_edt
    ix=distance_transform_edt(dead,return_distances=False,return_indices=True); p=p[:,ix[0],ix[1],ix[2]]
    pr.append(enc(p,TOP[layer]).transpose(0,3,2,1,4))  # face, z, y, x
np.concatenate([np.concatenate([x,np.full((*x.shape[:-1],1),255,'u1')],-1) for x in pr]).tofile(OUT+'probes.bin')
# surfaces -------------------------------------------------------------------
LAY=dict(oak_h=0,oak_x=0,oak_y=0,beam=0,panel=1,stone=2,dressed=3,floor=4,cover=5,wooden_lantern_01=6,lantern_chandelier_01=7,wooden_candlestick=8,brass_candleholders_02=9,marble_bust_01=10,large_castle_door=11,written=13)
VAL=dict(oak_h=.40,oak_x=.40,oak_y=.40,beam=.30,panel=.55,floor=.42)
TIN=dict(stone=(.80,.70,.56),dressed=(.85,.76,.62),iron=(.09,)*3,lead=(.08,)*3,giltwork=(1.9,1.25,.46),gilt=(1.9,1.25,.46),paper=(1.5,1.2,.80),pages=(1.2,1.0,.68),brass_candleholders_candles=(1.8,1.55,1.05),round_spectacles=(.9,.6,.25))
VARY=dict(oak_h=.25,oak_x=.25,oak_y=.25,beam=.2,dressed=.1); MET={'giltwork','gilt','round_spectacles'}; RO=dict(beam=.2,iron=.0,giltwork=-.25,gilt=-.25)
rnd=np.array([o['rand'] for o in O]); oc=np.array([o['color'] for o in O]); n=len(P)
lay=np.array([LAY.get(m,3) for m in M])[MAT]; met=np.array([m in MET for m in M])[MAT]
tint=np.array([TIN.get(m,(VAL.get(m,1),)*3) for m in M])[MAT]*oc[OBJ]*(1+(np.array([VARY.get(m,0) for m in M])[MAT]*(2*((rnd*37.7)%1)-1)[OBJ]))[:,None]
rough=np.array([RO.get(m,0) for m in M])[MAT]
for i in np.where(np.array([o['name']=='list' for o in O]))[0]:  # the shelf lists are written on
    q=np.where((OBJ==i)&(np.abs(np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0])[:,0])>1e-4))[0]; y,z=P[q][...,1],P[q][...,2]; s=P[q][...,0].mean()>0
    u=(y.max()-y if s else y-y.min())/(y.max()-y.min()); uv0[q]=np.stack([.03+.44*u,(z-z.min())/(z.max()-z.min())],-1); lay[q]=13; tint[q]=.5
vw=np.load(W+'vweld.npz'); vl={}
for layer in ('warm','sky'):
    v=load(f'vert_{layer}_None') if os.path.exists(f'{BD}/b_vert_{layer}_None.npy') else load(f'vert_{layer}')
    s=np.zeros((vw['inv'].max()+1,3)); cnt=np.bincount(vw['inv'])[:,None]
    for k in range(3): s[:,k]=np.bincount(vw['inv'],v[:,k])
    vl[layer]=(s/cnt)[vw['inv']]
chunks=[]; blob=b''
js=lambda a:np.stack([a[...,0],a[...,2],-a[...,1]],-1)
cy=P.mean(1)[:,1]; band=np.clip(((cy+5.6)/3.9).astype(int),0,5)
def add(a):
    global blob
    o=len(blob); blob+=a.tobytes(); blob+=b'\0'*(-len(blob)%4); return o
for kind,sel in (('map',sm),('vert',~sm)):
    I=np.where(sel)[0]
    for b in range(6):
        k=I[band[I]==b]
        if not len(k): continue
        rep=lambda a:np.repeat(a[k],3,0)
        cols=dict(pos=js(P[k].reshape(-1,3)).astype('f4'),nor=np.round(js(N[k].reshape(-1,3))*127).astype('i1'),uv=np.stack([uv0[k][...,0],1-uv0[k][...,1]],-1).reshape(-1,2).astype('f4'),
          tint=np.c_[np.clip(rep(tint)*127.5,0,255),np.clip(rep(rough)*127+128,0,255)].astype('u1'),mat=np.c_[rep(lay),rep(met)*255].astype('u1'))
        cols['nor']=np.c_[cols['nor'],np.zeros(len(cols['nor']),'i1')]; cols['mat']=np.c_[cols['mat'],cols['mat']*0]
        if kind=='map': cols['lm']=np.round(np.stack([uv1[k][...,0],1-uv1[k][...,1]],-1).reshape(-1,2)*65535).astype('u2')
        else:
            w=np.zeros(len(P),int)-1; w[I]=np.arange(len(I)); c=(w[k][:,None]*3+np.arange(3)).ravel()
            for q,layer in (('l0','warm'),('l1','sky')): cols[q]=np.c_[enc(vl[layer][c],TOP[layer]),np.full(len(c),255,'u1')]
        raw=np.concatenate([np.ascontiguousarray(a).view('u1').reshape(len(a),-1) for a in cols.values()],1)
        u,first,inv=np.unique(raw.view(f'V{raw.shape[1]}').ravel(),return_index=True,return_inverse=True)
        order=np.argsort(first); rank=np.empty_like(order); rank[order]=np.arange(len(order)); first=first[order]; idx=rank[inv.ravel()].astype('u4')
        ch=dict(kind=kind,count=len(idx),verts=len(first),index=add(idx),attrs={q:add(a[first]) for q,a in cols.items()}); chunks.append(ch)
# books, grouped by the stand they are on so that whole stands can be skipped
nb=len(bk); stand=np.round((bk[:,1]+1.35)/2.7).astype(int)*2+(bk[:,0]>0); order=np.lexsort((np.arange(nb),stand)); groups=[]
B=bk[order]; 
f=np.c_[B[:,0],B[:,2],-B[:,1],np.where(B[:,3]>90,-1,1),B[:,5],B[:,6],B[:,7],B[:,4],np.minimum(B[:,8:11],1),B[:,11],order].astype('f4')
for s in np.unique(stand[order]):
    q=np.where(stand[order]==s)[0]; p=f[q,:3]; groups.append(dict(start=int(q[0]),count=len(q),lo=(p.min(0)-.1).tolist(),hi=(p.max(0)+.35).tolist()))
meta.update(chunks=chunks,books=dict(offset=add(f),count=nb,stride=13,groups=groups),probe=dict(size=G,lo=[-4.5,-5,.3],hi=[4.5,17,7.5]),
  lights=[dict(p=[L['p'][0],L['p'][2],-L['p'][1]],w=L['w']) for L in J['lights']],panes=[[[p[0],p[2],-p[1]] for p in q] for q in J['panes']])
open(OUT+'geo.pack','wb').write(gzip.compress(blob,6)); json.dump(meta,open(OUT+'scene.json','w'))
print('verts',sum(c['verts'] for c in chunks),'tris',sum(c['count'] for c in chunks)//3,'raw MB',len(blob)/1e6); os.system(f'ls -la {OUT}')
