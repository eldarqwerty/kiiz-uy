# Собирает ../life.bin: верблюд, поклажа, тазы, овца, всадники, дети. Запуск: python life.py
import warnings;warnings.simplefilter('ignore')
import os,sys,json,math,struct,time,numpy as np,bpy
import sculpt as S
HERE=os.path.dirname(os.path.abspath(__file__));OUT=os.path.join(HERE,'..','life.bin');t0=time.time()
def hexc(h,m=0):
    v=[int(h[i:i+2],16)/255 for i in(1,3,5)];return[((c+.055)/1.055)**2.4 if c>.04045 else c/12.92 for c in v]+[m]
def both(l):
    r=[]
    for p in l:
        for s in(-1,1):q=list(p);q[2]*=s;q[5]*=s;r.append(tuple(q))
    return r
def field(P,caps,soft):
    E=[]
    for c in caps:
        E.append(S.cap(P,c))
    E=np.array(E);w=np.exp(-(E-E.min(0))/soft);return (w[:,:,None]*np.array([c[10] for c in caps])[:,None,:]).sum(0)/w.sum(0)[:,None]
def sculpt(name,caps,cut,lo,hi,s,tris,bump=None,soft=.0012):
    from skimage.measure import marching_cubes
    S.C=[c[:10] for c in caps];S.CUT=cut
    f=(lambda P:S.sdf(P)) if bump is None else (lambda P:S.sdf(P)-bump(P))
    lo=np.array(lo);n=np.ceil((np.array(hi)-lo)/s).astype(int)+1
    g=np.stack(np.meshgrid(*[lo[i]+np.arange(n[i])*s for i in range(3)],indexing='ij'),-1).reshape(-1,3).astype(np.float32)
    D=f(g).reshape(n);v,q,_,_=marching_cubes(D,0,spacing=(s,)*3);v=(v+lo).astype(np.float32)
    m=bpy.data.meshes.new(name);m.from_pydata(v.tolist(),[],q.tolist());o=bpy.data.objects.new(name,m);bpy.context.collection.objects.link(o)
    md=o.modifiers.new('d','DECIMATE');md.ratio=tris/len(q);md.use_collapse_triangulate=True;bpy.context.view_layer.objects.active=o;bpy.ops.object.modifier_apply(modifier='d')
    v=np.array([x.co[:] for x in o.data.vertices],np.float32);q=np.array([p.vertices[:] for p in o.data.polygons]);bpy.data.objects.remove(o)
    h=.004;E=np.eye(3,dtype=np.float32)*h;N=np.stack([f(v+E[i])-f(v-E[i]) for i in range(3)],1);N/=np.maximum(np.linalg.norm(N,axis=1,keepdims=True),1e-9)
    col=field(v,caps,soft);ao=np.ones(len(v))
    for r in(.03,.07,.14,.24):ao-=np.clip(r-f((v+N*r).astype(np.float32)),0,r)/r*.17
    col[:,:3]*=np.clip(ao,.3,1)[:,None]
    return name,v,N,col,q
def parts(name,caps,lo,hi,s,tris,bump=None):
    """Каждый цвет лепится отдельной деталью: граница получается резкой при малом числе вершин"""
    G={}
    for c in caps:G.setdefault(tuple(c[10]),[]).append(c)
    ar=lambda L:sum((c[6]+c[7])*(np.linalg.norm(np.array(c[3:6])-np.array(c[:3]))+c[6]+c[7]) for c in L);T=sum(ar(L)**.75 for L in G.values());V=[];N=[];K=[];Q=[];b=0
    for col,L in G.items():
        P=np.array([[min(c[i],c[i+3])-max(c[6],c[7])/min(1,c[9])-.03 for i in range(3)] for c in L]).min(0);M=np.array([[max(c[i],c[i+3])+max(c[6],c[7])/min(1,c[9])+.03 for i in range(3)] for c in L]).max(0)
        _,v,n,k,q=sculpt(name,L,[],np.maximum(P,lo),np.minimum(M,hi),s,max(56,tris*ar(L)**.75/T),bump if col==tuple(sw) else None)
        S.C=[c[:10] for c in caps];ao=np.ones(len(v))
        for r in(.03,.07,.14,.24):ao-=np.clip(r-S.sdf((v+n*r).astype(np.float32)),0,r)/r*.17
        k=np.repeat(np.array(col)[None],len(v),0).astype(float);k[:,:3]*=np.clip(ao,.3,1)[:,None];V.append(v);N.append(n);K.append(k);Q.append(q+b);b+=len(v)
    return name,np.concatenate(V),np.concatenate(N),np.concatenate(K),np.concatenate(Q)
class Boxes:
    def __init__(s):s.v=[];s.n=[];s.c=[];s.q=[]
    def tri(s,P,N,c,Q):
        b=len(s.v);s.v+=[list(p) for p in P];s.n+=[list(x) for x in N];s.c+=[c]*len(P);s.q+=[[b+i for i in t] for t in Q]
    def box(s,c,ax,ay,az,col):
        c,ax,ay,az=[np.array(a,float) for a in(c,ax,ay,az)]
        for a,u,w in((ax,ay,az),(ay,az,ax),(az,ax,ay)):
            for g in(1,-1):
                n=a*g/np.linalg.norm(a);P=[c+a*g+u*i+w*j for i,j in((-1,-1),(1,-1),(1,1),(-1,1))];s.tri(P,[n]*4,col,[(0,1,2),(0,2,3)] if g>0 else [(0,2,1),(0,3,2)])
    def tube(s,a,b,r,col,seg=8,cap=None,r2=None):
        a,b=np.array(a,float),np.array(b,float);d=(b-a)/np.linalg.norm(b-a);u=np.cross(d,[0,1,0] if abs(d[1])<.9 else [1,0,0]);u/=np.linalg.norm(u);w=np.cross(d,u);r2=r if r2 is None else r2
        A=[(i/seg*2*math.pi) for i in range(seg)];O=[u*math.cos(t)+w*math.sin(t) for t in A]
        s.tri([a+o*r for o in O]+[b+o*r2 for o in O],O+O,col,[t for i in range(seg) for t in((i,(i+1)%seg,seg+(i+1)%seg),(i,seg+(i+1)%seg,seg+i))])
        for p,n,g,R in((a,-d,-1,r),(b,d,1,r2)):s.tri([p]+[p+o*R for o in O],[n]*(seg+1),cap or col,[(0,1+i,1+(i+1)%seg)[::g] for i in range(seg)])
    def ring(s,c,n,R,r,col,seg=20):
        c,n=np.array(c,float),np.array(n,float);n/=np.linalg.norm(n);u=np.cross(n,[0,0,1]);u/=np.linalg.norm(u);w=np.cross(n,u);p=[c+(u*math.cos(i/seg*6.2832)+w*math.sin(i/seg*6.2832))*R for i in range(seg)]
        for i in range(seg):s.tube(p[i],p[(i+1)%seg],r,col,5)
        return c,u,w
    def done(s,name):return name,np.array(s.v,np.float32),np.array(s.n,np.float32),np.array(s.c),np.array(s.q)
bpy.ops.wm.read_factory_settings(use_empty=True);R=[]
want=sys.argv[1:]
def put(name,fn):
    if not want or name in want:R.append(fn());print(name,len(R[-1][1]),len(R[-1][4]),round(time.time()-t0,1))
# ── Двугорбый верблюд
sd=hexc('#b08455',1);wl=hexc('#7a5230',1);dk=hexc('#1c120c')
def camel():
    c=[(.52,1.38,0,-.1,1.4,0,.36,.37,.15,1.05,sd),(-.1,1.4,0,-.6,1.42,0,.37,.3,.15,1.05,sd),(.34,1.62,0,.33,1.98,0,.22,.12,.13,1.1,sd),(-.34,1.62,0,-.36,1.96,0,.22,.12,.13,1.1,sd),(.33,1.99,0,.31,2.05,0,.1,.07,.06,1.,wl),(-.36,1.97,0,-.39,2.03,0,.1,.07,.06,1.,wl),
     (.68,1.38,0,.86,1.2,0,.27,.19,.14,1.1,sd),(.86,1.2,0,1.16,1.24,0,.19,.135,.1,1.15,sd),(1.16,1.24,0,1.36,1.62,0,.135,.095,.1,1.1,sd),(1.36,1.62,0,1.42,2.0,0,.095,.085,.08,1.1,sd),
     (.9,1.06,0,1.2,1.1,0,.09,.08,.08,1.3,wl),(1.2,1.1,0,1.4,1.42,0,.08,.05,.07,1.3,wl),(1.4,1.42,0,1.47,1.78,0,.045,.03,.05,1.2,wl),
     (1.42,2.06,0,1.56,2.05,0,.1,.085,.05,1.1,sd),(1.56,2.04,0,1.76,1.95,0,.075,.055,.05,1.05,sd),(1.76,1.94,0,1.82,1.9,0,.056,.048,.03,1.,sd),(1.5,1.97,0,1.76,1.88,0,.055,.035,.04,1.2,sd),(1.4,2.15,0,1.46,2.17,0,.065,.05,.04,1.2,wl),
     (-.86,1.42,0,-.93,1.1,0,.045,.03,.04,1.,sd),(-.93,1.1,0,-.92,.95,0,.035,.045,.02,1.,wl)]
    c+=both([(.5,1.3,.18,.5,1.0,.2,.17,.11,.1,1.,sd),(.5,1.0,.2,.5,.7,.19,.12,.07,.06,1.,wl),(.5,.7,.19,.5,.62,.19,.075,.07,.04,1.,sd),(.5,.62,.19,.5,.2,.19,.052,.045,.04,1.,sd),(.5,.17,.19,.53,.06,.19,.052,.06,.04,1.,sd),(.5,.03,.19,.6,.03,.19,.085,.08,.04,1.,sd),
      (-.62,1.36,.15,-.58,1.02,.2,.23,.15,.12,1.,sd),(-.58,1.02,.2,-.74,.74,.18,.13,.066,.07,1.,sd),(-.74,.74,.18,-.73,.62,.18,.07,.058,.04,1.,sd),(-.73,.62,.18,-.68,.2,.18,.05,.043,.04,1.,sd),(-.68,.17,.18,-.65,.06,.18,.05,.058,.04,1.,sd),(-.68,.03,.18,-.58,.03,.18,.083,.078,.04,1.,sd),
      (1.38,2.12,.075,1.35,2.18,.1,.025,.014,.02,1.,wl),(1.57,2.085,.07,1.585,2.08,.074,.02,.019,.008,1.,dk),(1.54,2.112,.066,1.61,2.108,.068,.014,.012,.012,1.,wl),(1.805,1.925,.03,1.815,1.918,.032,.011,.008,.006,1.,dk)])
    return sculpt('camel',c,[(1.84,1.885,0,1.72,1.9,.05,.005,.004,.006)],(-1.06,-.06,-.48),(1.96,2.28,.48),.0135,3400,soft=.02)
# ── Поклажа: сложенная кереге, войлок, уыки, сундук и шаңырақ
rd=hexc('#b4231f');rd2=hexc('#8e1a18');fe=hexc('#ece5d5');fe2=hexc('#b9ab8c');rp=hexc('#d8c9a4');bl=hexc('#1e4f8f');gd=hexc('#f2c14a')
def blanket(b):
    for x0,x1,cc in((-.13,.13,bl),):
        for s in(-1,1):
            P=[(0,1.8),(.2,1.78),(.36,1.6),(.42,1.35),(.42,1.0)]
            for i in range(4):
                (z,y),(z2,y2)=P[i],P[i+1];n=np.array([0,z2-z,y-y2])/math.hypot(z2-z,y-y2);n[2]*=s
                b.tri([(x0,y,z*s),(x1,y,z*s),(x1,y2,z2*s),(x0,y2,z2*s)],[n]*4,cc if i<3 else gd,[(0,1,2),(0,2,3)] if s<0 else [(0,2,1),(0,3,2)])
def ropes(b,xs,zz,yb,yt):
    for x in xs:
        P=[(x,yb,-zz),(x,yt,-zz*.55),(x,yt+.03,0),(x,yt,zz*.55),(x,yb,zz)]
        for i in range(4):b.tube(P[i],P[i+1],.014,rp,5)
lr=hexc('#ffffff',1);lr2=hexc('#cfcfcf',1)                       # красится в цвет, который выбрал посетитель
def loadA():
    b=Boxes();blanket(b)
    for s in(-1,1):
        for i in range(9):
            y=1.02+.055*i;t=.10 if i%2 else -.10;b.box((-.02+.03*(i%3),y,s*(.49+.012*(i%2))),(.86,t*.35,0),(-.007*t,.019,0),(0,0,.022),lr if i%3 else lr2)
        b.tube((-.68,1.6,s*.42),(.66,1.6,s*.42),.17,fe,14,fe2)
    ropes(b,(-.5,.0,.48),.58,1.0,1.92);return b.done('loadA')
def loadB():
    b=Boxes();blanket(b)
    for i in range(16):
        s=-1 if i%2 else 1;k=i//2;b.tube((-1.15-.05*(k%3),1.2+.052*(k%4),s*(.45+.05*(k//4))),(.72+.04*(k%2),1.34+.05*(k%4),s*(.45+.05*(k//4))),.021,lr if k%3 else lr2,6)
    b.tube((-.6,1.62,.36),(.6,1.62,.36),.15,fe,12,fe2);b.box((0,1.62,-.42),(.4,0,0),(0,.17,0),(0,0,.15),bl)
    for x in(-.25,.0,.25):b.box((x,1.62,-.572),(.016,0,0),(0,.165,0),(0,0,.004),gd)
    c,u,w=b.ring((0,2.06,0),(.12,1,0),.6,.04,lr2,24)
    for t in(-.16,0,.16):
        for a,e in((u,w),(w,u)):
            l=math.sqrt(.36-t*t);P=[c+a*t+e*l*k+np.array([0,.1*(1-k*k),0]) for k in np.linspace(-1,1,5)]
            for i in range(4):b.tube(P[i],P[i+1],.014,lr,5)
    ropes(b,(-.45,.45),.6,1.2,2.02);return b.done('loadB')
# ── Тазы
tz=hexc('#d9b98c',1);tw=hexc('#efe0c4',1);tb=hexc('#1a1210')
def tazy():
    c=[(.2,.5,0,.05,.5,0,.125,.12,.07,1.25,tz),(.05,.5,0,-.22,.565,0,.12,.07,.09,1.2,tz),(-.18,.58,0,-.27,.57,0,.085,.085,.06,1.15,tz),(.26,.56,0,.4,.76,0,.075,.047,.07,1.15,tz),(.28,.47,0,.3,.52,0,.07,.07,.05,1.1,tw),
      (.42,.785,0,.48,.79,0,.05,.046,.04,1.1,tz),(.48,.785,0,.63,.745,0,.036,.02,.04,1.,tz),(.63,.745,0,.645,.742,0,.016,.015,.008,1.,tb),
      (-.33,.56,0,-.42,.38,0,.024,.018,.03,1.,tz),(-.42,.38,0,-.54,.31,0,.018,.018,.03,1.,tw),(-.54,.31,0,-.63,.37,0,.02,.01,.03,1.,tw)]
    c+=both([(.21,.52,.055,.17,.4,.07,.065,.036,.04,1.,tz),(.17,.4,.07,.2,.23,.065,.034,.022,.03,1.,tz),(.2,.23,.065,.19,.07,.065,.02,.016,.02,1.,tz),(.19,.045,.065,.235,.022,.065,.02,.02,.02,1.,tw),
      (-.25,.53,.06,-.18,.38,.075,.08,.046,.05,1.,tz),(-.18,.38,.075,-.34,.245,.07,.042,.02,.03,1.,tz),(-.34,.245,.07,-.305,.07,.07,.02,.016,.02,1.,tz),(-.305,.045,.07,-.26,.022,.07,.02,.02,.02,1.,tw),
      (.42,.815,.035,.395,.71,.068,.018,.03,.015,1.6,tw),(.505,.8,.032,.508,.799,.033,.009,.009,.004,1.,tb)])
    return sculpt('tazy',c,[],(-.7,-.02,-.16),(.7,.9,.16),.0075,1500,soft=.012)
# ── Курдючная овца
sw=hexc('#ffffff',1);sh=hexc('#3a2a20')
def sheep():
    c=[(.26,.5,0,-.26,.52,0,.2,.215,.1,1.,sw),(-.4,.5,0,-.47,.4,0,.13,.12,.08,.85,sw),(.34,.56,0,.45,.7,0,.12,.085,.08,1.,sw),(.5,.74,0,.56,.71,0,.07,.06,.04,1.1,sh),(.56,.7,0,.67,.61,0,.055,.036,.04,1.,sh)]
    c+=both([(.2,.4,.09,.2,.22,.1,.07,.032,.04,1.,sh),(.2,.22,.1,.2,.05,.1,.026,.022,.02,1.,sh),(.2,.03,.1,.215,.02,.1,.027,.028,.01,1.,tb),(-.24,.42,.1,-.27,.24,.11,.085,.034,.04,1.,sh),(-.27,.24,.11,-.25,.05,.11,.026,.022,.02,1.,sh),(-.25,.03,.11,-.235,.02,.11,.027,.028,.01,1.,tb),
      (.5,.735,.06,.47,.68,.125,.022,.02,.015,1.,sh),(.575,.73,.048,.578,.729,.05,.011,.011,.004,1.,tb)])
    def bump(P):
        x,y,z=P.T;w=np.clip((y-.3)/.08,0,1)*np.clip((.47-x)/.05,0,1);return w*.013*(np.sin(x*62+np.sin(y*41)*1.5)*np.sin(y*57+z*13)*np.sin(z*66+np.sin(x*37)))
    return parts('sheep',c,(-.66,-.02,-.3),(.76,.88,.3),.0085,1300,bump)
# ── Люди: голова общая
sk=hexc('#d9a27c');hr=hexc('#17100d');bt=hexc('#3a2015')
def rgb(v,m=0):return hexc(v,m)
def headc(x,y,k=1,hat='#ffffff',girl=0):
    H=hexc(hat,1);f=lambda a,b,cc,d,e,g,r,q,kk,fl,col:(x+a*k,y+b*k,cc*k,x+d*k,y+e*k,g*k,r*k,q*k,kk*k,fl,col)
    c=[f(0,-.05,0,.0,.05,0,.05,.046,.03,1.,sk),f(0,.15,0,.005,.155,0,.09,.09,.03,1.08,sk),f(.03,.09,0,.035,.08,0,.06,.05,.05,1.,sk),f(.092,.13,0,.1,.112,0,.012,.014,.014,1.,sk),f(-.02,.16,0,-.02,.17,0,.093,.093,.015,1.05,hr),
      f(-.008,.218,0,-.008,.24,0,.103,.09,.012,1.02,H)]
    for s in(-1,1):c+=[f(.082,.142,s*.033,.083,.142,s*.034,.0125,.0125,.004,1.,hr),f(.0,.13,s*.088,.0,.145,s*.088,.016,.016,.01,1.,sk)]
    if girl:
        for s in(-1,1):c+=[f(-.05,.1,s*.06,-.05,-.22,s*.08,.022,.014,.02,1.,hr)]
        c+=[f(0,.29,0,-.02,.37,0,.012,.02,.012,1.,fe)]
    return c
rb=hexc('#ffffff',1)
def rider(name,girl):
    c=[(.02,1.46,0,.03,1.6,0,.16,.145,.07,.95,rb),(.03,1.6,0,.1,1.88,0,.14,.15,.08,.85,rb),(.1,1.93,-.12,.1,1.93,.12,.07,.07,.06,1.,rb),(-.14,1.44,0,.2,1.43,0,.075,.075,.05,.42,rd),(.24,1.44,0,.25,1.5,0,.04,.045,.03,1.,rd2),(-.17,1.46,0,-.2,1.5,0,.05,.05,.03,.6,rd2),
      (.025,1.585,-.115,.025,1.585,.115,.06,.06,.012,1.,gd)]
    c+=both([(.03,1.45,.1,.27,1.2,.3,.1,.075,.06,1.,rb if girl else rgb('#2b2f45')),(.27,1.2,.3,.12,.9,.33,.068,.05,.03,1.,bt),(.12,.88,.33,.25,.83,.34,.045,.032,.03,1.,bt)])
    arms=[(-1,(.44,1.53,-.07)),(1,(.44,1.53,.07))]
    if girl:arms[1]=(1,(.12,2.3,.34))
    for s,h in arms:
        up=h[1]>2;e=(.12,2.02,.42) if up else(.12,1.66,s*.27);c+=[(.1,1.92,s*.17,*e,.062,.05,.04,1.,rb),(*e,h[0]-.03,h[1],h[2],.05,.038,.03,1.,fe if girl else rb),(h[0]-.02,h[1],h[2],h[0]+.02,h[1]+.01,h[2],.032,.028,.012,1.,sk)]
        if up:c+=[(.12,2.28,.34,-.02,2.62,.4,.013,.011,.006,1.,bt),(-.02,2.62,.4,-.34,2.56,.42,.01,.009,.006,1.,bt)]
    c+=headc(.115,2.02,1,'#b4231f' if girl else '#6b4a2b',girl)
    return parts(name,c,(-.44,.76,-.52),(.56,2.72,.52),.0095,1700)
def kid(name,low):
    v=rgb('#ffffff',1);p=rgb('#2b2f45');w=fe
    if not low:
        c=[(0,.56,0,.0,.66,0,.1,.095,.04,.85,p),(0,.64,0,.02,.84,0,.1,.105,.05,.85,v),(.02,.87,-.08,.02,.87,.08,.05,.05,.04,1.,v),(.01,.645,-.07,.01,.645,.07,.05,.05,.01,1.,gd)]
        c+=both([(0,.56,.06,.0,.3,.075,.072,.052,.04,1.,p),(0,.3,.075,0,.1,.075,.048,.042,.02,1.,bt),(0,.05,.075,.09,.035,.078,.04,.034,.03,1.,bt),(.02,.86,.12,.0,.68,.2,.046,.038,.03,1.,w),(.0,.68,.2,.1,.56,.2,.036,.03,.02,1.,w),(.1,.56,.2,.125,.54,.2,.025,.022,.01,1.,sk)])
        return parts(name,c+headc(.03,.94,.92),(-.2,-.02,-.3),(.24,1.32,.3),.0095,1300)
    c=[(-.06,.2,0,.0,.3,0,.115,.1,.05,.85,p),(0,.3,0,.12,.47,0,.1,.105,.05,.85,v),(.13,.5,-.08,.13,.5,.08,.05,.05,.04,1.,v)]
    c+=both([(-.05,.2,.07,.17,.26,.11,.075,.055,.04,1.,p),(.17,.26,.11,.05,.08,.1,.05,.042,.02,1.,bt),(.05,.045,.1,.15,.035,.105,.04,.034,.03,1.,bt)])
    c+=[(.13,.5,-.12,.27,.37,-.16,.046,.038,.03,1.,w),(.27,.37,-.16,.37,.2,-.1,.036,.028,.02,1.,w),(.37,.2,-.1,.39,.17,-.09,.026,.022,.01,1.,sk),(.13,.5,.12,.2,.34,.19,.046,.038,.03,1.,w),(.2,.34,.19,.21,.3,.13,.034,.028,.02,1.,w)]
    return parts(name,c+headc(.17,.57,.92),(-.24,-.02,-.3),(.5,.96,.3),.0095,1200)
put('camel',camel);put('loadA',loadA);put('loadB',loadB);put('tazy',tazy);put('sheep',sheep);put('rider',lambda:rider('rider',0));put('girl',lambda:rider('girl',1));put('kid',lambda:kid('kid',0));put('asyq',lambda:kid('asyq',1))
if __name__=='__main__' and not want:
    head=[];body=b''
    for name,v,n,c,q in R:
        lo,hi=v.min(0),v.max(0);p=np.round((v-lo)/(hi-lo)*65535).astype('<u2');sr=np.where(c[:,:3]<.0031308,c[:,:3]*12.92,1.055*np.clip(c[:,:3],1e-6,1)**(1/2.4)-.055)
        cc=np.concatenate([np.round(np.clip(sr,0,1)*255),np.round(np.clip(c[:,3:],0,1)*255)],1).astype('u1');nn=np.round(n*127).astype('i1')
        head.append([name,len(v),len(q)*3,[round(float(a),4) for a in lo],[round(float(a),4) for a in hi]]);body+=p.tobytes()+q.astype('<u2').tobytes()+cc.tobytes()+nn.tobytes();body+=b'\0'*(-len(body)%4)
    h=json.dumps(head,separators=(',',':')).encode();h+=b' '*(-len(h)%4);open(OUT,'wb').write(struct.pack('<I',len(h))+h+body);print('KB',os.path.getsize(OUT)//1024,round(time.time()-t0,1))
if os.environ.get('LIFE_TMP'):np.save(os.path.join(os.environ['LIFE_TMP'],'life.npy'),np.array(R,dtype=object),allow_pickle=True)   # для просмотра
