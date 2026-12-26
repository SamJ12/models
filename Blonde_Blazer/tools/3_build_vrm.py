import pickle,json,struct,io,sys,numpy as np
from PIL import Image,ImageDraw,ImageFilter
W='/home/claude/work/'
out,DJ=pickle.load(open(W+'ex2.pkl','rb'))
C=lambda v:np.stack([v[...,0],v[...,2],-v[...,1]],-1)      # Blender -> glTF axes
h=lambda n:C(np.array(DJ[n][0],float)); t=lambda n:C(np.array(DJ[n][1],float))
# ---------- skeleton: (name, parent, A-pose position)
B=[]; IX={}
def bone(n,p,pos): IX[n]=len(B); B.append([n,p,np.array(pos,float)]); return n
hp=h('DEF-thigh.L'); bone('Hips',None,[0,hp[1]+.008,h('DEF-spine')[2]])
bone('Spine','Hips',h('DEF-spine.001')); bone('Chest','Spine',h('DEF-spine.002')); bone('UpperChest','Chest',h('DEF-spine.003'))
bone('Neck','UpperChest',h('DEF-spine.004')); bone('Head','Neck',h('DEF-spine.006'))
MAP={'DEF-spine':[('Hips',1)],'DEF-spine.001':[('Spine',1)],'DEF-spine.002':[('Chest',1)],'DEF-spine.003':[('UpperChest',1)],'DEF-spine.004':[('Neck',1)],'DEF-spine.005':[('Neck',.5),('Head',.5)],'DEF-spine.006':[('Head',1)]}
FING=[('thumb','Thumb'),('f_index','Index'),('f_middle','Middle'),('f_ring','Ring'),('f_pinky','Little')]
for s in 'LR':
    _='_'+s; d='.'+s
    def b(n,p,src): bone(n+_,p,h('DEF-'+src) if isinstance(src,str) else src)
    b('Eye','Head','eye'+d); MAP['DEF-eye'+d]=[('Eye'+_,1)]
    b('Shoulder','UpperChest','shoulder'+d); b('UpperArm','Shoulder'+_,'upper_arm'+d); b('LowerArm','UpperArm'+_,'forearm'+d)
    b('ForearmTwist','LowerArm'+_,'forearm'+d+'.001'); b('Hand','LowerArm'+_,'hand'+d)
    MAP.update({'DEF-shoulder'+d:[('Shoulder'+_,1)],'DEF-upper_arm'+d:[('UpperArm'+_,1)],'DEF-upper_arm'+d+'.001':[('UpperArm'+_,1)],'DEF-forearm'+d:[('LowerArm'+_,1)],'DEF-forearm'+d+'.001':[('ForearmTwist'+_,1)],'DEF-hand'+d:[('Hand'+_,1)],
      'DEF-volume_forearm_outer'+d:[('UpperArm'+_,.5),('LowerArm'+_,.5)],'DEF-volume_shoulder_back'+d:[('UpperArm'+_,.5),('Shoulder'+_,.5)],'DEF-volume_shoulder_top'+d:[('UpperArm'+_,.5),('Shoulder'+_,.5)],
      'DEF-volume_hip_bone'+d:[('Hips',1)],'DEF-volume_thigh_joint_outer'+d:[('Hips',.5),('UpperLeg'+_,.5)],'DEF-volume_knee_outer'+d:[('UpperLeg'+_,.5),('LowerLeg'+_,.5)]})
    for i in range(1,5): MAP['DEF-palm.0%d'%i+d]=[('Hand'+_,1)]
    for f,F in FING:
        p='Hand'+_
        for i in (1,2,3):
            n='%s%d'%(F,i); src='%s.0%d%s'%(f,i,d); b(n,p,src); MAP['DEF-'+src]=[(n+_,1)]; p=n+_
        bone(F+'End'+_,p,t('DEF-%s.03%s'%(f,d)))
    b('UpperLeg','Hips','thigh'+d); b('LowerLeg','UpperLeg'+_,'shin'+d); b('Foot','LowerLeg'+_,'foot'+d); b('Toes','Foot'+_,'toe'+d)
    MAP.update({'DEF-thigh'+d:[('UpperLeg'+_,1)],'DEF-thigh'+d+'.001':[('UpperLeg'+_,1)],'DEF-shin'+d:[('LowerLeg'+_,1)],'DEF-shin'+d+'.001':[('LowerLeg'+_,1)],'DEF-foot'+d:[('Foot'+_,1)],'DEF-toe'+d:[('Toes'+_,1)]})
    b('Breast','UpperChest','breast'+d); bone('BreastEnd'+_,'Breast'+_,h('DEF-breast'+d)+np.array([0,0,.065])); MAP['DEF-breast'+d]=[('Breast'+_,1)]
    b('Butt','Hips','butt'+d); bone('ButtEnd'+_,'Butt'+_,t('DEF-butt'+d)); MAP['DEF-butt'+d]=[('Butt'+_,1)]
    MAP['DEF-cape_volume'+d]=[('UpperChest',.6),('Shoulder'+_,.4)]
CH={'Hair_Front_R':['hair_01_001','hair_01_002','hair_01_003'],'Hair_Side_R':['hair_02_001','hair_02_001.001','hair_02_001.002','hair_02_002'],'Hair_Back':['hair_03_001','hair_03_001.001','hair_03_001.002','hair_03_002'],
 'Hair_Side_L':['hair_04','hair_04.001','hair_05','hair_06'],'Hair_Front_L':['hair_05.001','hair_07','hair_08'],'Hair_Strand':['hair_tiny_002','hair_tiny_003','hair_tiny_004'],
 'Cape_Mid':['cape_cloth_middle','cape_cloth_middle1.001','cape_cloth_middle1.003','cape_cloth_middle1.002']}
for s in 'LR':
    CH['Cape_Outer_'+s]=['cape_cloth0%d.%s'%(i,s) for i in (1,2,3,4)]; CH['Cape_Inner_'+s]=['cape_cloth0%d\\.%s'%(i,s) for i in (2,3,4,5)]
SPR={}
for c,l in CH.items():
    p='Head' if c.startswith('Hair') else 'UpperChest'; SPR[c]=[]
    for i,b0 in enumerate(l): p=bone('%s_%d'%(c,i+1),p,h('DEF-'+b0)); MAP['DEF-'+b0]=[(p,1)]; SPR[c].append(p)
    p=bone('%s_End'%c,p,t('DEF-'+l[-1])); SPR[c].append(p)
for n,(hd,tl,par,dfm) in DJ.items():
    if dfm and n not in MAP: MAP[n]=[('Head',1)]      # every remaining deform bone is a face / ear / hair-root bone
# ---------- A-pose -> T-pose
def align(a,b):
    a=a/np.linalg.norm(a); b=b/np.linalg.norm(b); v=np.cross(a,b); c=a@b; K=np.array([[0,-v[2],v[1]],[v[2],0,-v[0]],[-v[1],v[0],0]]); return np.eye(3)+K+K@K/(1+c)
def rot(ax,a):
    ax=np.array(ax,float); K=np.array([[0,-ax[2],ax[1]],[ax[2],0,-ax[0]],[-ax[1],ax[0],0]]); return np.eye(3)+np.sin(a)*K+(1-np.cos(a))*K@K
P={b0[0]:b0[2] for b0 in B}; Q={b0[0]:np.eye(3) for b0 in B}
info={}
for s,sg in (('L',1),('R',-1)):
    X=np.array([sg,0,0.]); g=lambda n:P[n+'_'+s]
    q=align(g('LowerArm')-g('UpperArm'),X); Q['UpperArm_'+s]=q
    q=align(q@(g('Hand')-g('LowerArm')),X)@q; Q['LowerArm_'+s]=q
    qh=align(q@(g('Middle1')-g('Hand')),X)@q
    w=qh@(g('Index1')-g('Little1')); roll=np.arctan2(w[1],w[2])   # index side forward, palm down
    r=rot([1,0,0],roll); qh=r@qh; Q['Hand_'+s]=qh; Q['ForearmTwist_'+s]=rot([1,0,0],roll*.5)@q
    info['roll'+s]=round(np.degrees(roll),1)
    for f,F in FING:
        if F=='Thumb':
            for i in '123': Q[F+i+'_'+s]=qh
            continue
        qq=qh
        dr=qh@(g(F+'End')-g(F+'1')); dr=np.array([dr[0],0,dr[2]*.6])
        for i,nx in (('1','2'),('2','3'),('3','End')): qq=align(qq@(g(F+nx)-g(F+i)),dr)@qq; Q[F+i+'_'+s]=qq
        Q[F+'End_'+s]=qq
    Q['ThumbEnd_'+s]=qh
    D=np.array([0,-1.,0]); q=align(g('LowerLeg')-g('UpperLeg'),D); Q['UpperLeg_'+s]=q
    q=align(q@(g('Foot')-g('LowerLeg')),D)@q; Q['LowerLeg_'+s]=q
    fd=g('Toes')-g('Foot'); yaw=np.arctan2(fd[0],fd[2]); qf=rot([0,1,0],-yaw+sg*np.radians(4)); Q['Foot_'+s]=qf; Q['Toes_'+s]=qf; info['yaw'+s]=round(np.degrees(yaw),1)
T={}
for n,p,a in B:
    T[n]=a.copy() if p is None else T[p]+Q[p]@(a-P[p])
print(info)
SKQ=np.stack([Q[b0[0]] for b0 in B]); PA=np.stack([b0[2] for b0 in B]); 
def skin4(Wl):
    n=len(Wl); I=np.zeros((n,4),'u1'); V=np.zeros((n,4),'f4'); lost=0
    for k,w in enumerate(Wl):
        a={}
        for g,x in w:
            for bn,f in MAP.get(g,()): a[IX[bn]]=a.get(IX[bn],0)+x*f
        a=sorted(a.items(),key=lambda z:-z[1])[:4]
        if not a: lost+=1; a=[(IX['Head'],1)]
        z=sum(x for _,x in a)
        for j,(i,x) in enumerate(a): I[k,j]=i; V[k,j]=x/z
    return I,V,lost
# ---------- textures
S2=lambda im,n:im.resize((n,n),Image.LANCZOS)
tex={}
op=lambda f:Image.open(W+'tex/'+f).convert('RGB')
sk=S2(op('Ucupaint_body_baked.png'),2048)
ck=S2(Image.open(W+'tex/Skin_Material_Cheek_Sunken_Baked_Shadow.png').convert('RGBA'),2048); al=ck.split()[3].point(lambda v:int(v*.5)); sk.paste(ck.convert('RGB'),(0,0),al)
# built-in base layer (bandeau + shorts), painted into the skin so it can never be switched off
bd=out['body']; uv=bd['uvs']['Base Female']; vz=bd['rest']; arm=np.array([sum(x for g,x in w if any(k in g for k in('arm','hand','shoulder','f_','thumb','palm','Shoulder'))) for w in bd['W']])
print('body uv range',uv.min(0),uv.max(0))
N=2048; msk=np.zeros((N,N),bool)
lv=bd['lv']; tr=bd['tris']; zz=vz[lv][:,2]
cen=vz[lv[tr]].mean(1); cand=np.where((cen[:,2]>.95)&(cen[:,2]<1.68)&(np.abs(cen[:,0])<.26))[0]
def inside(p,a):
    x=np.abs(p[...,0]); y=p[...,1]; z=p[...,2]
    band=(z>1.425)&(z<1.60-.35*np.clip(y+.02,0,.03))&(a<.45)&(x<.19)
    sh=(z<1.235)&(z>1.0+.12*x)
    return band|sh
for k in cand:
    l=tr[k]; u=uv[l]*[N,-N]+[0,N]; p=vz[lv[l]]; a=arm[lv[l]]
    x0,y0=np.floor(u.min(0)-1).astype(int); x1,y1=np.ceil(u.max(0)+1).astype(int); x0=max(x0,0);y0=max(y0,0);x1=min(x1,N-1);y1=min(y1,N-1)
    if x1<x0 or y1<y0: continue
    X,Y=np.meshgrid(np.arange(x0,x1+1)+.5,np.arange(y0,y1+1)+.5); d=(u[1,1]-u[2,1])*(u[0,0]-u[2,0])+(u[2,0]-u[1,0])*(u[0,1]-u[2,1])
    if abs(d)<1e-9: continue
    w0=((u[1,1]-u[2,1])*(X-u[2,0])+(u[2,0]-u[1,0])*(Y-u[2,1]))/d; w1=((u[2,1]-u[0,1])*(X-u[2,0])+(u[0,0]-u[2,0])*(Y-u[2,1]))/d; w2=1-w0-w1
    pad=1.2/np.sqrt(abs(d)); ok=(w0>-pad)&(w1>-pad)&(w2>-pad)
    pp=w0[...,None]*p[0]+w1[...,None]*p[1]+w2[...,None]*p[2]; aa=w0*a[0]+w1*a[1]+w2*a[2]
    msk[y0:y1+1,x0:x1+1]|=ok&inside(pp,aa)
for n_ in ('Nipples',):
    ids=np.array([k for k,w in enumerate(bd['W']) if any(g==n_ and x>.01 for g,x in w)]); li=np.where(np.isin(lv,ids))[0]; q=(uv[li]*[N,-N]+[0,N]).astype(int).clip(0,N-1); print('cover check',len(ids),'verts, uncovered corners:',int((~msk[q[:,1],q[:,0]]).sum()))
oc=Image.new('L',(N,N),0); od=ImageDraw.Draw(oc)
for l in tr: od.polygon([tuple(x) for x in (uv[l]*[N,-N]+[0,N])],fill=255)
dl=np.array(Image.fromarray((msk*255).astype('u1')).filter(ImageFilter.MaxFilter(25)))>0; msk|=dl&~(np.array(oc)>0)
m=Image.fromarray((msk*255).astype('u1')).filter(ImageFilter.MaxFilter(5)).filter(ImageFilter.GaussianBlur(.8)); sk.paste((20,20,24),(0,0),m); m.save(W+'mask.png')
tex['skin']=sk
for k,f,n in (('leotard','Ucupaint_Leotard_Material_baked.png',2048),('hair','Ucupaint_Hair_Material_baked.png',2048),('mask','Ucupaint_Mask_Material_001_baked.png',1024),('blue','Ucupaint_MCartoon_Shader_Blue_baked.png',1024),('white','Ucupaint_MCartoon_Shader_White_baked.png',1024),('yellow','Ucupaint_Yellow_Material_baked.png',2048),('cape','Ucupaint_Yellow_Material_Cape_baked.png',1024),('gem','Ucupaint_Gem_Material_baked.png',256)): tex[k]=S2(op(f),n)
iris=op('Neutral_Color_Blue_Iris_png.png'); w=iris.size[0]; q=int(w/ .82); bgc=iris.getpixel((4,4)); e=Image.new('RGB',(q,q),bgc); e.paste(iris,((q-w)//2,(q-w)//2)); e=S2(e,1024)
a=np.array(e); g=(np.abs(a.astype(int)-a[2,2]).sum(2)<14); e=Image.fromarray(np.where(g[...,None],np.array([222,224,228],'u1'),a)); 
g=~g; ys,xs=np.where(g); cx,cy=xs.mean(),ys.mean(); rx,ry=(xs.max()-xs.min())/2,(ys.max()-ys.min())/2; print('iris',cx,cy,rx,ry)
d=ImageDraw.Draw(e); el=lambda x,y,rx,ry,c:d.ellipse((x-rx,y-ry,x+rx,y+ry),fill=c)
el(cx,cy,rx*.38,ry*.38,(6,14,24)); el(cx+rx*.38,cy-ry*.42,rx*.2,ry*.2,(255,255,255)); el(cx-rx*.42,cy+ry*.4,rx*.1,ry*.1,(210,240,255)); tex['eye']=e
# ---------- glTF writer
G={'asset':{'version':'2.0','generator':'companion-prep'},'scene':0,'scenes':[{'nodes':[]}],'nodes':[],'meshes':[],'accessors':[],'bufferViews':[],'materials':[],'textures':[],'images':[],'samplers':[{'magFilter':9729,'minFilter':9987,'wrapS':10497,'wrapT':10497}],'skins':[]}
BUF=bytearray()
def view(b,target=None):
    while len(BUF)%4: BUF.append(0)
    v={'buffer':0,'byteOffset':len(BUF),'byteLength':len(b)}; BUF.extend(b)
    if target: v['target']=target
    G['bufferViews'].append(v); return len(G['bufferViews'])-1
def acc(a,ty,ct,target=None,mm=False,norm=False):
    d={'bufferView':view(a.tobytes(),target),'componentType':ct,'count':len(a),'type':ty}
    if mm: d['min']=a.min(0).tolist(); d['max']=a.max(0).tolist()
    G['accessors'].append(d); return len(G['accessors'])-1
TI={}
for k,im in tex.items():
    b=io.BytesIO(); im.save(b,'PNG'); G['images'].append({'name':k,'mimeType':'image/png','bufferView':view(b.getvalue())}); G['textures'].append({'sampler':0,'source':len(G['images'])-1}); TI[k]=len(G['textures'])-1
lin=lambda c:[round((x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4),5) for x in c]
MI={}
def mat(n,tx=None,col=(1,1,1),shade=(.72,.72,.78),ol=.0,both=False,alpha=None,shift=-.12,toony=.9,rim=0):
    pb={'baseColorFactor':lin(col)+[1 if alpha is None else alpha],'metallicFactor':0,'roughnessFactor':.9}
    mt={'specVersion':'1.0','transparentWithZWrite':False,'renderQueueOffsetNumber':0,'shadeColorFactor':lin([a*b for a,b in zip(col,shade)]),'shadingShiftFactor':shift,'shadingToonyFactor':toony,'giEqualizationFactor':.9,'matcapFactor':[0,0,0],'parametricRimColorFactor':[rim]*3,'parametricRimFresnelPowerFactor':4,'parametricRimLiftFactor':0,'rimLightingMixFactor':1,
      'outlineWidthMode':'worldCoordinates' if ol else 'none','outlineWidthFactor':ol,'outlineColorFactor':[.004,.004,.006],'outlineLightingMixFactor':0,'uvAnimationScrollXSpeedFactor':0,'uvAnimationScrollYSpeedFactor':0,'uvAnimationRotationSpeedFactor':0}
    if tx: pb['baseColorTexture']={'index':TI[tx]}; mt['shadeMultiplyTexture']={'index':TI[tx]}
    m={'name':n,'pbrMetallicRoughness':pb,'doubleSided':both,'alphaMode':'BLEND' if alpha is not None else 'OPAQUE','extensions':{'VRMC_materials_mtoon':mt}}
    G['materials'].append(m); MI[n]=len(G['materials'])-1
SK=(.86,.68,.64)
mat('Skin','skin',shade=SK,ol=.0008); mat('Face_Skin','skin',shade=SK,ol=.0006)
mat('Hair','hair',shade=(.8,.68,.56),ol=.0011,both=True); mat('Eyebrow_Hair','hair',shade=(.8,.68,.56),ol=.0004)
mat('Eye','eye',shade=(.86,.88,.94)); mat('Eyelash',col=(.05,.05,.06),shade=(1,1,1),both=True)
mat('Teeth',col=(.95,.94,.92),shade=(.8,.76,.76),both=True); mat('Tongue',col=(.72,.27,.32),shade=(.8,.7,.7),both=True)
mat('Leotard_Blue','leotard',shade=(.62,.68,.8),ol=.0016,both=True); mat('Suit_Black',col=(.1,.11,.12),shade=(.6,.6,.65),ol=.0008,both=True)
mat('Suit_White','white',shade=(.7,.74,.84),ol=.0016,both=True); mat('Boot_Blue','blue',shade=(.6,.66,.8),ol=.0014,both=True); mat('Boot_White','white',shade=(.7,.74,.84),ol=.0014,both=True)
mat('Glove_Blue','blue',shade=(.6,.66,.8),ol=.0014); mat('Mask_Blue','mask',shade=(.62,.68,.8),ol=.0006,both=True)
mat('Gold','yellow',shade=(.84,.72,.6),ol=.0014,both=True); mat('Cape_Gold','cape',shade=(.8,.68,.56),ol=.0016,both=True); mat('Gem_Red','gem',shade=(.7,.5,.6))
mat('Gym_Black',col=(.16,.165,.18),shade=(.55,.55,.62),ol=.0016,both=True); mat('Glasses_Frame',col=(.1,.1,.11),shade=(.7,.7,.7),both=True); mat('Glasses_Lens',col=(.78,.9,1),shade=(1,1,1),alpha=.22,both=True)
# skeleton nodes. size: bring her to 1.76 m with hair
def tpose(v,I,V):
    r=np.zeros_like(v,float)
    TT=np.stack([T[b0[0]] for b0 in B])
    for j in range(4):
        i=I[:,j]; r+=V[:,j,None]*(TT[i]+np.einsum('nij,nj->ni',SKQ[i],v-PA[i]))
    return r
SKW={}
for n,o in out.items():
    v=C(o['rest'].astype(float)); I,V,l=skin4(o['W']); SKW[n]=(v,I,V)
    if l: print('no weights',n,l)
allT=np.concatenate([tpose(*SKW[n]) for n in out]); lo,hi=allT[:,1].min(),allT[:,1].max(); SC=1.76/(hi-lo); print('floor',lo,'top',hi,'scale',SC)
rootshift=np.array([0,-lo,0])
KID={}
for i,(n,p,a) in enumerate(B):
    tr0=(T[n]+rootshift if p is None else T[n]-T[p])*SC; G['nodes'].append({'name':n,'translation':[round(float(x),6) for x in tr0]})
    if p is not None: G['nodes'][IX[p]].setdefault('children',[]).append(i)
G['scenes'][0]['nodes'].append(0)
ibm=np.zeros((len(B),4,4),'f4')
for i,(n,p,a) in enumerate(B):   # inverse of [Q^-1 | A position]: her own geometry stays exactly as sculpted
    M=np.eye(4); M[:3,:3]=Q[n]; M[:3,3]=-Q[n]@(a*SC); ibm[i]=M.T
G['skins'].append({'joints':list(range(len(B))),'skeleton':0,'inverseBindMatrices':acc(ibm.reshape(-1,16),'MAT4',5126)})
MORPHN={}; stats={}
def add(node,parts,tag=None):
    """parts: (object, triangle mask, material, uv name, morph?)"""
    prims=[]; names=None
    if any(p[4] for p in parts): names=sorted({k for p in parts for k in out[p[0]]['morph']})
    for src,sel,mt,uvn,mo in parts:
        o=out[src]; v,I,V=SKW[src]; l=o['tris'][sel].reshape(-1); vi=o['lv'][l]; u=o['uvs'][uvn][l]; nn=C(o['nor'][l].astype(float)); nn/=np.maximum(np.linalg.norm(nn,axis=1,keepdims=True),1e-9)
        key=np.concatenate([vi[:,None],np.round(u*8192),np.round(nn*50)],1); _,f,inv=np.unique(key,axis=0,return_index=True,return_inverse=True); inv=inv.reshape(-1)
        vi=vi[f]; at={'POSITION':acc((v[vi]*SC).astype('f4'),'VEC3',5126,34962,True),'NORMAL':acc(nn[f].astype('f4'),'VEC3',5126,34962),'TEXCOORD_0':acc((u[f]*[1,-1]+[0,1]).astype('f4'),'VEC2',5126,34962),'JOINTS_0':acc(I[vi],'VEC4',5121,34962),'WEIGHTS_0':acc(V[vi].astype('f4'),'VEC4',5126,34962)}
        it=inv.reshape(-1,3); it=it[(it[:,0]!=it[:,1])&(it[:,1]!=it[:,2])&(it[:,0]!=it[:,2])]
        big=len(f)>65535; pr={'attributes':at,'indices':acc(it.reshape(-1).astype('u4' if big else 'u2'),'SCALAR',5125 if big else 5123,34963),'material':MI[mt]}
        if names: pr['targets']=[{'POSITION':acc((C(o['morph'][k])[vi]*SC).astype('f4') if k in o['morph'] else np.zeros((len(vi),3),'f4'),'VEC3',5126,None,True)} for k in names]
        prims.append(pr); stats[node]=stats.get(node,0)+len(it)
    m={'name':node,'primitives':prims}
    if names: m['extras']={'targetNames':names}; m['weights']=[0]*len(names)
    G['meshes'].append(m); nd={'name':node,'mesh':len(G['meshes'])-1,'skin':0}
    if tag: nd['extras']={'wardrobe':tag}
    G['nodes'].append(nd); G['scenes'][0]['nodes'].append(len(G['nodes'])-1)
    if names: MORPHN[len(G['nodes'])-1]=names
al=lambda n:np.ones(len(out[n]['tris']),bool); ms=lambda n,*i:np.isin(out[n]['mat'],i)
mv=np.zeros(len(bd['rest']),bool)
for k,dv in bd['morph'].items(): mv|=np.abs(dv).max(1)>5e-5
fc=mv[lv[tr]].any(1)|(vz[lv[tr]][:,:,2].min(1)>1.80); U='Base Female'
add('Body',[('body',~fc,'Skin',U,0)]); add('Face',[('body',fc,'Face_Skin',U,1)])
add('Eyes',[('eyeball',al('eyeball'),'Eye','Eye_UV',0)]); add('Eyelashes',[('lashes',al('lashes'),'Eyelash','UVMap',1)]); add('Eyebrows',[('eyeblow',al('eyeblow'),'Eyebrow_Hair','UVMap',1)])
add('Mouth_Teeth',[('internals',ms('internals',0,1),'Teeth','UV_SINGLE',1)]); add('Mouth_Tongue',[('internals',ms('internals',3),'Tongue','UV_SINGLE',1)])
add('Hair',[('hair',al('hair'),'Hair','UVMap',0)])
W_=lambda n,a,**k:dict(name=n,area=a,**k)
add('Hero_Mask',[('mask',al('mask'),'Mask_Blue','UVMap',1)],W_('Mask','Head'))
add('Hero_Leotard',[('leotard',al('leotard'),'Leotard_Blue',U,0)],W_('Leotard','Top',adult=True))
add('Hero_Shoulder_Bands',[('black_bands',al('black_bands'),'Suit_Black',U,0)],W_('Collar','Accessories'))
add('Hero_Collar',[('dorito_neck',al('dorito_neck'),'Gold',U,0)],W_('Collar','Accessories'))
add('Hero_Gem',[('gem',ms('gem',0),'Gem_Red','UVMap',0)],W_('Collar','Accessories')); add('Hero_Gem_Rim',[('gem',ms('gem',1),'Gold',U,0)],W_('Collar','Accessories'))
add('Hero_Cape',[('cape',al('cape'),'Cape_Gold','UVMap',0)],W_('Cape','Accessories'))
add('Hero_Suit',[('white',al('white'),'Suit_White',U,0)],W_('White suit','Legs',adult=True))
add('Hero_Gloves',[('gloves',al('gloves'),'Glove_Blue',U,0)],W_('Gloves','Accessories'))
add('Hero_Boots',[('boot',ms('boot',0),'Boot_Blue',U,0)],W_('Boots','Feet')); add('Hero_Boots_Trim',[('boot',ms('boot',1),'Boot_White',U,0)],W_('Boots','Feet'))
add('Gym_Top',[('Top',al('Top'),'Gym_Black',U,0)],W_('Gym top','Top',adult=True,off=True)); add('Gym_Shorts',[('Shorts',al('Shorts'),'Gym_Black','UVMap',0)],W_('Gym shorts','Bottom',adult=True,off=True))
add('Gym_Glasses',[('Glasses',ms('Glasses',0),'Glasses_Frame','UVMap',0)],W_('Glasses','Head',off=True)); add('Gym_Glasses_Lens',[('Glasses',ms('Glasses',1),'Glasses_Lens','UVMap',0)],W_('Glasses','Head',off=True))
# ---------- VRM: humanoid, face, eyes
hb={'hips':'Hips','spine':'Spine','chest':'Chest','upperChest':'UpperChest','neck':'Neck','head':'Head'}
for s,L in (('L','left'),('R','right')):
    hb[L+'Eye']='Eye_'+s
    for a in ('Shoulder','UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot','Toes'): hb[L+a]=a+'_'+s
    for f,F in FING:
        for i,n in zip('123',('Metacarpal','Proximal','Distal') if F=='Thumb' else ('Proximal','Intermediate','Distal')): hb[L+F+n]=F+i+'_'+s
def ex(**w):
    b=[]
    for k,x in w.items():
        for kk in ([k+'Left',k+'Right'] if k in('eyeBlink','eyeWide','eyeSquint','browOuterUp','browDown','mouthSmile','mouthFrown','mouthStretch') else [k]):
            for nd,nm in MORPHN.items():
                if kk in nm: b.append({'node':nd,'index':nm.index(kk),'weight':x})
    return {'morphTargetBinds':b,'isBinary':False,'overrideBlink':'none','overrideLookAt':'none','overrideMouth':'none'}
pre={'happy':ex(mouthSmile=.9,eyeSquint=.4,browOuterUp=.2),'angry':ex(browDown=1,eyeSquint=.5,mouthFrown=.45),'sad':ex(browInnerUp=.9,mouthFrown=.8,eyeBlink=.12),'relaxed':ex(mouthSmile=.45,eyeBlink=.14),'surprised':ex(eyeWide=1,browOuterUp=.8,browInnerUp=.5,jawOpen=.3),
 'aa':ex(jawOpen=.85,mouthTeeth=.2),'ih':ex(mouthStretch=.45,mouthTeeth=.75,jawOpen=.1),'ou':ex(mouthPucker=.95,jawOpen=.16),'ee':ex(mouthStretch=.4,mouthSmile=.25,mouthTeeth=.85,jawOpen=.16),'oh':ex(mouthPucker=.55,jawOpen=.55),
 'blink':ex(eyeBlink=1),'blinkLeft':ex(eyeBlinkLeft=1),'blinkRight':ex(eyeBlinkRight=1),'neutral':{'isBinary':False}}
cus={'browInnerUp':ex(browInnerUp=1),'mouthPucker':ex(mouthPucker=1),'pucker':ex(mouthPucker=1),'cheekPuff':ex(cheekPuff=1)}
for s,L in (('L','Left'),('R','Right')): cus.update({'browOuterUp'+s:ex(**{'browOuterUp'+L:1}),'browDown'+s:ex(**{'browDown'+L:1}),'eyeWide'+s:ex(**{'eyeWide'+L:1}),'squint'+s:ex(**{'eyeSquint'+L:1}),'smile'+s:ex(**{'mouthSmile'+L:1})})
R_=lambda i,o:{'inputMaxValue':i,'outputScale':o}
eyeoff=((T['Eye_L']+T['Eye_R'])/2-T['Head'])*SC
E={'VRMC_vrm':{'specVersion':'1.0','meta':{'name':'Blonde Blazer','version':'2.9.4','authors':['Sussy_Sussuki (model and rig)'],'copyrightInformation':'Character: AdHoc Studio Inc. Not for resale.','licenseUrl':'https://vrm.dev/licenses/1.0/','avatarPermission':'onlyAuthor','commercialUsage':'personalNonProfit','creditNotation':'required','allowRedistribution':False,'modification':'allowModification','allowExcessivelyViolentUsage':False,'allowExcessivelySexualUsage':False,'allowPoliticalOrReligiousUsage':False,'allowAntisocialOrHateUsage':False},
 'humanoid':{'humanBones':{k:{'node':IX[v]} for k,v in hb.items()}},'expressions':{'preset':pre,'custom':cus},
 'lookAt':{'offsetFromHeadBone':[round(float(x),5) for x in eyeoff],'type':'bone','rangeMapHorizontalInner':R_(90,14),'rangeMapHorizontalOuter':R_(90,14),'rangeMapVerticalDown':R_(90,10),'rangeMapVerticalUp':R_(90,10)}}}
# ---------- physics
cols=[]; grp=[]
def sph(b0,r,off=(0,0,0)): cols.append({'node':IX[b0],'shape':{'sphere':{'offset':[float(x) for x in off],'radius':r}}}); return len(cols)-1
def cap(a,b0,r): cols.append({'node':IX[a],'shape':{'capsule':{'offset':[0,0,0],'radius':r,'tail':[round(float(x),5) for x in (T[b0]-T[a])*SC]}}}); return len(cols)-1
grp.append({'name':'head','colliders':[sph('Head',.085,(0,.075,.005)),sph('Neck',.05,(0,.02,0))]})
grp.append({'name':'torso','colliders':[sph('UpperChest',.105,(0,.1,.0)),sph('Chest',.095),sph('Hips',.125,(0,-.02,0)),sph('UpperChest',.075,(.09,.2,-.01)),sph('UpperChest',.075,(-.09,.2,-.01))]})
grp.append({'name':'arms','colliders':[cap('UpperArm_L','LowerArm_L',.045),cap('UpperArm_R','LowerArm_R',.045)]})
grp.append({'name':'legs','colliders':[cap('UpperLeg_L','LowerLeg_L',.085),cap('UpperLeg_R','LowerLeg_R',.085)]})
sp=[]
def spring(n,bs,st,dr,gr,rad,cg):
    sp.append({'name':n,'joints':[{'node':IX[b0],'hitRadius':rad,'stiffness':st(i) if callable(st) else st,'gravityPower':gr,'gravityDir':[0,-1,0],'dragForce':dr} for i,b0 in enumerate(bs)],'colliderGroups':cg})
for c,bs in SPR.items():
    if c.startswith('Hair'): spring(c,bs,lambda i:[2.2,1.4,1.0,.8,.8][i],.45,.06,.015,[0,1,2])
    else: spring(c,bs,lambda i:[1.5,.9,.7,.6,.6][i],.42,.18,.012,[1,2,3])
for s in 'LR': spring('Breast_'+s,['Breast_'+s,'BreastEnd_'+s],2.2,.22,.0,.02,[]); spring('Butt_'+s,['Butt_'+s,'ButtEnd_'+s],2.8,.28,.0,.02,[])
E['VRMC_springBone']={'specVersion':'1.0','colliders':cols,'colliderGroups':grp,'springs':sp}
for s in 'LR': G['nodes'][IX['ForearmTwist_'+s]]['extensions']={'VRMC_node_constraint':{'specVersion':'1.0','constraint':{'roll':{'source':IX['Hand_'+s],'rollAxis':'X','weight':.5}}}}
G['extensions']=E; G['extensionsUsed']=['VRMC_vrm','VRMC_materials_mtoon','VRMC_springBone','VRMC_node_constraint']
while len(BUF)%4: BUF.append(0)
G['buffers']=[{'byteLength':len(BUF)}]; js=json.dumps(G,separators=(',',':')).encode(); js+=b' '*(-len(js)%4)
o=sys.argv[1]; open(o,'wb').write(struct.pack('<III',0x46546C67,2,28+len(js)+len(BUF))+struct.pack('<II',len(js),0x4E4F534A)+js+struct.pack('<II',len(BUF),0x004E4942)+bytes(BUF))
print('tris',sum(stats.values()),stats); print('bones',len(B),'MB',(28+len(js)+len(BUF))/1e6)
