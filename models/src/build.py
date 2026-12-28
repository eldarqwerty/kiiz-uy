# Собирает ../horse.glb. Запуск: pip install bpy numpy pillow scikit-image && python build.py
import os,warnings;warnings.simplefilter('ignore')
import sys,time,random,math,numpy as np,bpy
from PIL import Image,ImageDraw,ImageFilter
from sculpt import *
t0=time.time();rng=np.random.default_rng(4);random.seed(4);D=os.path.join(os.path.dirname(os.path.abspath(__file__)),'out','');os.makedirs(D,exist_ok=True);GLB=os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','horse.glb')
B2=lambda v:np.stack([v[:,0],-v[:,2],v[:,1]],1)
ss=lambda a,b,x:(lambda t:t*t*(3-2*t))(np.clip((x-a)/(b-a),0,1))
bpy.ops.wm.read_factory_settings(use_empty=True);col=bpy.context.collection;sc=bpy.context.scene
v,f=mesh(.0055);print('high',len(v),len(f))
def mk(name,v,f):
    m=bpy.data.meshes.new(name);m.from_pydata(B2(v).tolist(),[],[list(map(int,q)) for q in f]);m.update();m.polygons.foreach_set('use_smooth',[True]*len(m.polygons));o=bpy.data.objects.new(name,m);col.objects.link(o);return o
hi=mk('hi',v,f)
# окрас: множитель к масти
x,y,z=v.T;az=abs(z);c=np.ones((len(v),3))*.86
nz=sum(np.sin(x*a+y*b+p)*np.sin(z*q+y*a*.6-p) for a,b,q,p in[(13,7,11,.3),(29,17,23,1.7),(51,43,37,2.9)])/3
c*=(1+.07*nz)[:,None];c*=(1+.16*ss(1.,.78,y)*ss(.45,.3,abs(x)))[:,None];c*=(1-.18*ss(1.28,1.42,y)*ss(.4,.2,x))[:,None]
def dark(w,k):
    global c;w=np.clip(w,0,1)[:,None];c=c*(1-w)+np.array(k)*w
d=lambda p:np.sqrt((x-p[0])**2+(y-p[1])**2+(az-p[2])**2)
dark(ss(.66,.44,y)*.92,(.13,.115,.11));dark(ss(.13,.07,d((1.33,1.3,.01)))*.85,(.2,.17,.17));dark(ss(.045,.024,d((1.096,1.583,.08)))*.75,(.12,.1,.1));dark(ss(.02,.012,d((1.345,1.328,.049))),(.02,.012,.012))
dark(ss(1.81,1.88,y)*.7,(.15,.13,.12));dark(ss(.03,.012,d((.99,1.79,.074)))*.6,(.2,.16,.15));dark(ss(.074,.066,y),(.23,.2,.17))
ca=hi.data.color_attributes.new('C','FLOAT_COLOR','POINT');ca.data.foreach_set('color',np.concatenate([c,np.ones((len(v),1))],1).astype(np.float32).ravel())
def dec(src,n,name):
    o=src.copy();o.data=src.data.copy();o.name=name;col.objects.link(o);m=o.modifiers.new('d','DECIMATE');m.ratio=n/len(o.data.polygons);m.use_collapse_triangulate=True
    bpy.context.view_layer.objects.active=o;bpy.ops.object.select_all(action='DESELECT');o.select_set(True);bpy.ops.object.modifier_apply(modifier='d');o.data.polygons.foreach_set('use_smooth',[True]*len(o.data.polygons));return o
lo=dec(hi,11000,'horse');lo.data.color_attributes.remove(lo.data.color_attributes['C'])
bpy.ops.object.mode_set(mode='EDIT');bpy.ops.mesh.select_all(action='SELECT');bpy.ops.uv.smart_project(angle_limit=math.radians(70),island_margin=.004,area_weight=.3);bpy.ops.object.mode_set(mode='OBJECT')
# запекание
SZ=1024;mat=bpy.data.materials.new('coat');mat.use_nodes=True;nt=mat.node_tree;lo.data.materials.clear();lo.data.materials.append(mat)
hm=bpy.data.materials.new('hm');hm.use_nodes=True;n=hm.node_tree;at=n.nodes.new('ShaderNodeVertexColor');at.layer_name='C';em=n.nodes.new('ShaderNodeEmission');n.links.new(at.outputs[0],em.inputs[0]);n.links.new(em.outputs[0],n.nodes['Material Output'].inputs[0]);hi.data.materials.append(hm)
sc.render.engine='CYCLES';sc.render.threads=4;sc.render.threads_mode='FIXED'
def bake(kind,samples):
    im=bpy.data.images.new(kind,SZ,SZ,float_buffer=False,is_data=True);nd=nt.nodes.new('ShaderNodeTexImage');nd.image=im;nt.nodes.active=nd;sc.cycles.samples=samples
    bpy.ops.object.select_all(action='DESELECT');hi.select_set(True);lo.select_set(True);bpy.context.view_layer.objects.active=lo
    bpy.ops.object.bake(type=kind,use_selected_to_active=True,cage_extrusion=.012,max_ray_distance=.03,margin=8)
    a=np.empty(SZ*SZ*4,np.float32);im.pixels.foreach_get(a);nt.nodes.remove(nd);return a.reshape(SZ,SZ,4)[::-1,:,:3]
N=bake('NORMAL',1);E=bake('EMIT',1);A=bake('AO',24);print('baked',round(time.time()-t0,1))
gr=rng.random((SZ,SZ));gr=np.array(Image.fromarray((gr*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.1)),float)/255;gr=(gr-gr.mean())/gr.std()
A=np.array(Image.fromarray((np.clip(A,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.4)),float)/255
base=np.clip(E*(.35+.65*A**.9)*(1+.035*gr[...,None]),0,1);srgb=np.where(base<.0031308,base*12.92,1.055*base**(1/2.4)-.055)
Image.fromarray((srgb*255).astype(np.uint8)).save(D+'coat.png')
N[...,0]+=np.gradient(gr,axis=1)*.012;N[...,1]-=np.gradient(gr,axis=0)*.012;Image.fromarray((np.clip(N,0,1)*255).astype(np.uint8)).save(D+'normal.png')
# пряди: текстура из четырёх полос
W=1024;im=Image.new('RGBA',(W,W),(0,0,0,0));dr=ImageDraw.Draw(im)
for s in range(4):
    for i in range(170):
        r=random.gauss(.5,.2);r=min(.9,max(.1,r));L=random.uniform(.55,.99)*(1-abs(r-.5)*.5);q=random.uniform(-.1,.1);k=random.choice([60,85,110,140,175]);w0=random.uniform(3,7)
        P=[((s+min(.97,max(.03,r+(r-.5)*-.25*u+q*u*u+.012*math.sin(u*9+i))))*W/4,u*L*W) for u in np.linspace(0,1,22)]
        for j in range(21):dr.line([P[j],P[j+1]],fill=(k,int(k*.95),int(k*.9),255),width=max(1,round(w0*(1-j/21)+.6)))
a=np.array(im).astype(float);bl=np.array(im.filter(ImageFilter.GaussianBlur(10))).astype(float);m=a[...,3:]/255;a[...,:3]=a[...,:3]*m+np.where(bl[...,3:]>2,bl[...,:3]/np.maximum(bl[...,3:]/255,.02),80)*(1-m);im=Image.fromarray(np.clip(a,0,255).astype(np.uint8)).resize((512,512),Image.LANCZOS);im.save(D+'hair.png')
V=[];F=[];U=[]
def card(path,side,w,strip,tw=0):
    n=len(path);b=len(V)
    for i,(p,sd) in enumerate(zip(path,side)):
        u=i/(n-1);ww=w*(.75+.5*math.sin(u*2.4))*(1-.25*u);V.extend([p-sd*ww/2,p+sd*ww/2]);U.extend([((strip+.04)/4,1-u),((strip+.96)/4,1-u)])
        if i<n-1:F.append([b+2*i,b+2*i+1,b+2*i+3,b+2*i+2])
one=lambda p:np.array([p],np.float32)
def top(x):
    lo_,hi_=1.2,2.
    if x>.93:hi_=1.77
    for _ in range(22):
        m=(lo_+hi_)/2
        if sdf(one((x,m,0)))[0]<0:lo_=m
        else:hi_=m
    return lo_
def drape(p,dirv,L,off,n,push):
    P=[];p=np.array(p,float);d_=np.array(dirv,float)
    for i in range(n):
        for _ in range(4):
            e=sdf(one(p))[0]
            if e<off:p=p+grad(one(p))[0]*(off-e)
        P.append(p.copy());d_=d_*.62+np.array(push)*.38;d_/=np.linalg.norm(d_);p=p+d_*L/(n-1)
    return P
def lay(P,ref):
    S=[]
    for i in range(len(P)):
        t=P[min(i+1,len(P)-1)]-P[max(i-1,0)];g=grad(one(P[i]))[0];s=np.cross(g,t);s/=max(np.linalg.norm(s),1e-6);S.append(s if s@ref>0 else -s)
    return S
for lay_ in range(3):
    n=30
    for i in range(n):
        u=(i+rng.random()*.8)/n;xx=.36+u*.6;p=(xx,top(xx)-.004,0);sd=1 if rng.random()>.1 else -1;L=(.2+.12*math.sin(u*3.1)+rng.random()*.09)*(1 if sd>0 else .55)
        P=drape(p,(.1+rng.normal()*.12,.55,sd*.8),L,.006+.007*lay_,7,(.18+rng.normal()*.16,-1,sd*.12));card(P,lay(P,np.array([1.,0,0])),.075+rng.random()*.03,int(rng.integers(4)))
for i in range(16):
    zz=rng.normal()*.018;P=drape((.985+rng.random()*.02,1.735,zz),(.75,.02,zz*4),.17+rng.random()*.09,.006+.004*(i%3),6,(.66,-.75,zz*7));card(P,lay(P,np.array([0,0,1.])),.05,int(rng.integers(4)))
for i in range(46):
    a_=rng.random()*6.283;q=math.sqrt(rng.random());dz=math.cos(a_)*q;dx=math.sin(a_)*q;L=.78+rng.random()*.2;P=[]
    for k in range(9):
        u=k/8;yy=1.2-L*(u**1.08)+.035*math.sin(min(u*7,3.14));xx=-.785-.185*(1-math.exp(-u*7))-.03*u+dx*(.018+.055*math.sin(u*2.6));P.append(np.array([min(xx,-.80 if yy>.97 else -.85),yy,dz*(.02+.07*math.sin(u*2.5))]))
    s=np.array([math.cos(a_+rng.normal()*.5),0,-math.sin(a_+rng.normal()*.5)]);card(P,[s]*9,.07,int(rng.integers(4)))
V=np.array(V,float);hr=mk('hair',V,F);uv=hr.data.uv_layers.new(name='UVMap')
for l in hr.data.loops:uv.data[l.index].uv=U[l.vertex_index]
cen=np.where(V[:,:1]<-.5,np.stack([np.full(len(V),-.98),V[:,1]-.05,V[:,2]*0],1),np.stack([V[:,0],V[:,1]-.12,V[:,2]*0],1));nn=V-cen;nn/=np.linalg.norm(nn,axis=1,keepdims=True);hr.data.normals_split_custom_set_from_vertices(B2(nn).tolist())
bpy.ops.object.select_all(action='DESELECT');es=[]
for s in(-1,1):bpy.ops.mesh.primitive_uv_sphere_add(radius=.0228,location=(1.0955,-s*.0715,1.583),segments=20,ring_count=12);bpy.ops.object.shade_smooth();es.append(bpy.context.object)
for e in es:e.select_set(True)
bpy.context.view_layer.objects.active=es[0];bpy.ops.object.join();ey=es[0];ey.name='eye';bpy.ops.object.transform_apply()
def pbr(m,colr=None,tex=None,nrm=None,alpha=False,rough=.6):
    m.use_nodes=True;n=m.node_tree;b=n.nodes['Principled BSDF'];b.inputs['Roughness'].default_value=rough
    if colr:b.inputs['Base Color'].default_value=(*colr,1)
    if tex:
        t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(D+tex);n.links.new(t.outputs[0],b.inputs['Base Color'])
        if alpha:n.links.new(t.outputs[1],b.inputs['Alpha'])
    if nrm:
        t=n.nodes.new('ShaderNodeTexImage');t.image=bpy.data.images.load(D+nrm);t.image.colorspace_settings.name='Non-Color';q=n.nodes.new('ShaderNodeNormalMap');n.links.new(t.outputs[0],q.inputs['Color']);n.links.new(q.outputs[0],b.inputs['Normal'])
pbr(mat,tex='coat.png',nrm='normal.png',rough=.52)
hmA=bpy.data.materials.new('hair');pbr(hmA,tex='hair.png',alpha=True,rough=.6);hr.data.materials.append(hmA);em_=bpy.data.materials.new('eye');pbr(em_,colr=(.012,.006,.004),rough=.06);ey.data.materials.clear();ey.data.materials.append(em_)
far=dec(lo,2600,'horse_far')
print('tris',{o.name:sum(len(p.vertices)-2 for p in o.data.polygons) for o in(lo,far,hr,ey)})
bpy.ops.object.select_all(action='DESELECT')
for o in(lo,far,hr,ey):o.select_set(True)
bpy.ops.export_scene.gltf(filepath=GLB,export_format='GLB',use_selection=True,export_yup=True,export_image_format='WEBP',export_image_quality=82,export_animations=False,export_tangents=False)
hi.hide_render=True;far.hide_render=True;bpy.ops.wm.save_as_mainfile(filepath=D+'horse.blend')
print('glb KB',os.path.getsize(GLB)//1024,round(time.time()-t0,1))
