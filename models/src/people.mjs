// Собирает ../people.bin: семья, молодёжь у качелей, дети и всадники.
// Запуск: npm i three meshoptimizer && node people.mjs
import * as THREE from 'three';import {MeshoptSimplifier as MS} from 'meshoptimizer';import {writeFileSync} from 'fs';import {gzipSync} from 'zlib';
const {Vector3:V3,Quaternion:Q4,Matrix4:M4,Color}=THREE,clamp=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)),lerp=(a,b,t)=>a+(b-a)*t;await MS.ready;
let seed=11;const rnd=()=>(seed=(seed*16807)%2147483647)/2147483647;
/* Упрощение: плоские места получают крупные треугольники, лицо, складки и границы цветов остаются */
let LOSS=.0017;
function slim(g,k=1){const p=g.attributes.position.array,n=g.attributes.normal.array,c=g.attributes.color.array,N=p.length/3,A=new Float32Array(N*6);for(let i=0;i<N;i++)for(let k=0;k<3;k++){A[i*6+k]=n[i*3+k];A[i*6+3+k]=c[i*3+k]}
  const [ix]=MS.simplifyWithAttributes(new Uint32Array(g.index.array),p,3,A,6,[.0035,.0035,.0035,.07,.07,.07],null,0,LOSS*k,['ErrorAbsolute']),m=new Map,I=[],P=[],Q=[],C=[];
  for(const i of ix){let j=m.get(i);if(j===undefined){m.set(i,j=m.size);P.push(...p.subarray(i*3,i*3+3));Q.push(...n.subarray(i*3,i*3+3));C.push(...c.subarray(i*3,i*3+3))}I.push(j)}
  const o=new THREE.BufferGeometry();o.setAttribute('position',new THREE.Float32BufferAttribute(P,3));o.setAttribute('normal',new THREE.Float32BufferAttribute(Q,3));o.setAttribute('color',new THREE.Float32BufferAttribute(C,3));o.setIndex(I);return o}
/* ───────── Лепка: тело задано набором капсул, слитых в одну функцию расстояния ───────── */
const rgb=c=>typeof c==='number'?[c,c,c]:new Color(c).toArray();
function clay(list){                                 // ax,ay,az, bx,by,bz, радиус a, радиус b, цвет, сглаживание, сплющивание по z
  const L=list.map(c=>({c,X:c[3]-c[0],Y:c[4]-c[1],Z:c[5]-c[2],col:rgb(c[8]),k:c[9]||.02,f:c[10]||1})).map(o=>({...o,q:o.X*o.X+o.Y*o.Y+o.Z*o.Z||1}));
  const f=(x,y,z)=>{let d=9,best=9,two=9,A=null,B=null;for(const{c,X,Y,Z,q,col,k,f:fl}of L){const px=x-c[0],py=y-c[1],pz=z-c[2],h=clamp((px*X+py*Y+pz*Z)/q),e=Math.hypot(px-X*h,py-Y*h,(pz-Z*h)*fl)-(c[6]+(c[7]-c[6])*h);
     if(e<best){two=best;B=A;best=e;A=col}else if(e<two){two=e;B=col}const m=Math.max(0,k-Math.abs(d-e))/k;d=Math.min(d,e)-m*m*k*.25}
    if(B&&A!==B&&two-best<.016){const m=.5-(two-best)/.032;f.col=[lerp(A[0],B[0],m),lerp(A[1],B[1],m),lerp(A[2],B[2],m)]}else f.col=A;return d};
  return f}
function surface(f,lo,hi,s,tint=(c)=>c){             // surface nets: по вершине на каждую ячейку, где формула меняет знак
  const n=lo.map((a,i)=>Math.ceil((hi[i]-a)/s)+1),[X,Y,Z]=n,at=(i,j,k)=>i+X*(j+Y*k),D=new Float32Array(X*Y*Z),id=new Int32Array(X*Y*Z).fill(-1),v=[],nr=[],c=[],ix=[];
  for(let k=0;k<Z;k++)for(let j=0;j<Y;j++)for(let i=0;i<X;i++){const d=D[at(i,j,k)]=f(lo[0]+i*s,lo[1]+j*s,lo[2]+k*s);
    for(let q=Math.floor((d/1.3-.04)/s);q>0&&i<X-1;q--)D[at(++i,j,k)]=1}   // далеко от тела считать незачем
  const E=[[0,1],[2,3],[4,5],[6,7],[0,2],[1,3],[4,6],[5,7],[0,4],[1,5],[2,6],[3,7]],q=new Float32Array(8);
  for(let k=0;k<Z-1;k++)for(let j=0;j<Y-1;j++)for(let i=0;i<X-1;i++){let neg=0;for(let m=0;m<8;m++)if((q[m]=D[at(i+(m&1),j+(m>>1&1),k+(m>>2))])<0)neg++;if(!neg||neg===8)continue;
    let a=0,b=0,e=0,cnt=0;for(const[p,r]of E)if(q[p]<0!==q[r]<0){const t=q[p]/(q[p]-q[r]);a+=lerp(p&1,r&1,t);b+=lerp(p>>1&1,r>>1&1,t);e+=lerp(p>>2,r>>2,t);cnt++}
    id[at(i,j,k)]=v.length/3;const x=lo[0]+(i+a/cnt)*s,y=lo[1]+(j+b/cnt)*s,z=lo[2]+(k+e/cnt)*s,h=s*.4;v.push(x,y,z);
    const N=new V3(f(x+h,y,z)-f(x-h,y,z),f(x,y+h,z)-f(x,y-h,z),f(x,y,z+h)-f(x,y,z-h)).normalize();nr.push(N.x,N.y,N.z);f(x,y,z);c.push(...tint(f.col,x,y,z))}
  for(let k=1;k<Z-1;k++)for(let j=1;j<Y-1;j++)for(let i=1;i<X-1;i++){const o=D[at(i,j,k)]<0;
    const quad=(a,b,e,g,flip)=>flip?ix.push(a,e,b,a,g,e):ix.push(a,b,e,a,e,g);
    if(o!==D[at(i+1,j,k)]<0)quad(id[at(i,j-1,k-1)],id[at(i,j,k-1)],id[at(i,j,k)],id[at(i,j-1,k)],!o);
    if(o!==D[at(i,j+1,k)]<0)quad(id[at(i-1,j,k-1)],id[at(i-1,j,k)],id[at(i,j,k)],id[at(i,j,k-1)],!o);
    if(o!==D[at(i,j,k+1)]<0)quad(id[at(i-1,j-1,k)],id[at(i,j-1,k)],id[at(i,j,k)],id[at(i-1,j,k)],!o)}
  const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(v,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(nr,3));g.setAttribute('color',new THREE.Float32BufferAttribute(c,3));g.setIndex(ix);return slim(g)}
/* Копилка: много мелких деталей складываются в одну сетку с цветами в вершинах */
function bag(){const P=[],N=[],C=[],I=[];return{
  add(g,c,m){if(m)g.applyMatrix4(m);const b=P.length/3,p=g.attributes.position.array,n=g.attributes.normal.array,k=c==null?g.attributes.color.array:null,q=k||rgb(c);
    for(let i=0;i<p.length;i++){P.push(p[i]);N.push(n[i]);C.push(k?k[i]:q[i%3])}const ix=g.index;if(ix)for(const i of ix.array)I.push(b+i);else for(let i=0;i<p.length/3;i++)I.push(b+i);return this},
  ball(x,y,z,a,b,e,c,n=10){return this.add(new THREE.SphereGeometry(1,n,Math.ceil(n*.7)),c,new M4().makeScale(a,b,e).setPosition(x,y,z))},
  hair(pts,r,c,seg=5){                               // прядь: сужающаяся трёхгранная трубка вдоль кривой
    const k=new THREE.CatmullRomCurve3(pts.map(p=>new V3(...p))),g=new THREE.CylinderGeometry(1,1,1,4,seg,true),p=g.attributes.position,o=new V3;
    for(let i=0;i<p.count;i++){const t=.5-p.getY(i),w=r*(t<.35?.7+t*.86:1-.85*(t-.35)/.65);k.getPoint(clamp(t),o);p.setXYZ(i,o.x+p.getX(i)*w,o.y,o.z+p.getZ(i)*w)}g.computeVertexNormals();return this.add(g,c)},
  geo(){const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(P,3));g.setAttribute('normal',new THREE.Float32BufferAttribute(N,3));g.setAttribute('color',new THREE.Float32BufferAttribute(C,3));g.setIndex(I);return g}}}

/* ───────── Люди ───────── */
const SKIN='#D9A27C',ROPE=2.5;let cell=.8;
/* Точка на поверхности, если смотреть спереди: так черты лица и кайма ложатся точно на форму */
const front=(f,x,y,z=.6)=>{for(let i=0;i<60;i++){const d=f(x,y,z);if(d<.0008)break;z-=Math.max(.0008,d*.8);if(z<-.3)break}return z};
const line=(B,f,pts,r,c,lift=0)=>{const k=new THREE.CatmullRomCurve3(pts.map(([x,y])=>new V3(x,y,front(f,x,y)+lift)));return B.add(new THREE.TubeGeometry(k,Math.max(6,pts.length*3),r,5),c)};
const ring=(B,y,r,t,c)=>B.add(new THREE.TorusGeometry(r,t,5,28).rotateX(Math.PI/2),c,new M4().makeTranslation(0,y,0));
const turn=(B,pts,c)=>B.add(new THREE.LatheGeometry(pts.map(p=>new THREE.Vector2(...p)),36),c);
/* Голова: начало координат в основании шеи, рост головы около 25 см, взгляд вдоль +z */
function head({E=1,skin=SKIN,hair='#1b1412',kind,old=0,child=0,hat=['#B4231F','#F2C14A']}){const B=bag(),w=child?1.04:1;
  const f=clay([[0,-.06,-.012,0,.07,-.005,.054,.048,skin,.03],[0,.172,-.012,0,.18,-.004,.094*w,.094*w,skin,.03,.96],[0,.12,.018,0,.135,.02,.072,.078,skin,.04],[0,.074,.04,0,.08,.04,child?.032:.036,.036,skin,.04],
    ...[-1,1].flatMap(s=>[[s*.04,.118,.05,s*.042,.12,.048,child?.036:.031,.03,skin,.03],[s*.089*w,.128,-.004,s*.092*w,.15,-.008,.013,.017,skin,.012]]),
    [0,.142,.092,0,.12,.103,.007,.0125,skin,.016],[-.011,.114,.095,.011,.114,.095,.008,.008,skin,.012],[-.012,.09,.075,.012,.09,.075,.014,.014,skin,.02]]);
  B.add(surface(f,[-.12,-.1,-.13],[.12,.29,.15],.0085*cell,(c,x,y,z)=>{const e=Math.hypot(Math.abs(x)-.047,y-.112)/.026,m=z>.03?Math.max(0,1-e)*(child?.5:.3):0;return[c[0],c[1]*(1-m*.45),c[2]*(1-m*.4)]}));
  const ey=.15;for(const s of[-1,1]){const x=s*(.034+.003*(E-1)),z=front(f,x,ey);B.ball(x,ey,z-.0035,.0145*E,(child?.0098:.0078)*E,.007,'#F4EEE6',10);B.ball(x-s*.0005,ey-.0004,z+.0012*E,.0078*E,.0078*E,.0036*E,'#2a150c',10);B.ball(x-s*.0005+.0028*E,ey+.0032*E,z+.0044*E,.0019*E,.0019*E,.0012,'#f2f2f2',5);
    line(B,f,[[s*(.034-.015*E),ey+.002],[x,ey+.0095*E],[s*(.034+.016*E),ey+.003]],.0024*E,'#1c100c',.001);                                // веко
    line(B,f,[[s*.017,ey+.012+.009*E],[s*.034,ey+.018+.009*E],[s*.053,ey+.011+.009*E]],(old?.0036:.0032)*E,old>1?'#d8d2c8':hair,.001);    // бровь
    if(old){line(B,f,[[s*.054,ey-.002],[s*.063,ey+.004]],.0012,'#a87455',0);line(B,f,[[s*.026,.112],[s*.036,.096],[s*.037,.084]],.0014,'#b57f5e',0)}}
  line(B,f,[[-.024,.0945],[-.012,.089],[0,.0875],[.012,.089],[.024,.0945]],.0032,child||kind==='mother'?'#b0463f':'#96503f',.0005);
  const veil=(list,open,c,trim)=>{const v=clay(list),g=(x,y,z)=>Math.max(v(x,y,z),-(Math.hypot(x/open[0],(y-open[2])/open[1],(z-.12)/.13)-1)*.06);g.col=rgb(c);
    B.add(surface(g,[-.2,-.2,-.19],[.2,.31,.19],.011*cell,()=>rgb(c)));const p=[];for(let i=0;i<26;i++){const a=i/26*6.283,x=Math.cos(a)*open[0]*1.0,y=open[2]+Math.sin(a)*open[1]*1.0;p.push(new V3(x,y,front(v,x,y)-.004))}
    B.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p,true),60,.0042,6),trim)};
  const cap=(c,band,y=.195)=>{turn(B,[[.1,y-.004],[.105,y+.004],[.102,y+.04],[.082,y+.066],[.03,y+.078],[0,y+.079]],c);ring(B,y+.006,.1045,.006,band);ring(B,y+.036,.1025,.003,band);
    for(let i=0;i<12;i++){const a=i/12*6.283;B.ball(Math.sin(a)*.105,y+.021,Math.cos(a)*.105,.008,.008,.003+.005*Math.abs(Math.sin(a)),band,6)}};
  if(kind==='grandpa'){B.add(surface(clay([[0,.155,-.03,0,.16,-.03,.093,.093,'#d9d4ca']]),[-.12,.04,-.15],[.12,.28,.0],.012*cell),null);
    turn(B,[[.108,.182],[.137,.186],[.139,.199],[.118,.212],[.1,.262],[.055,.325],[0,.352]],'#F3EEE2');ring(B,.19,.137,.0065,'#1d1b1c');for(let i=0;i<4;i++){const a=i*Math.PI/2+.78,p=[];for(let k=0;k<=6;k++){const t=k/6,r=lerp(.12,.0,Math.pow(t,1.5));p.push([Math.sin(a)*r,.205+t*.15,Math.cos(a)*r])}B.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p.map(q=>new V3(...q))),12,.0036,5),'#1d1b1c')}
    for(let i=0;i<70;i++){const x=(rnd()-.5)*.105,y=.082-rnd()*.022+Math.abs(x)*.75,z=front(f,x,y);B.hair([[x,y,z-.004],[x*.9,y-.035,z+.008],[x*.45,y-.1-rnd()*.05,z+.006-rnd()*.02]],.006,.78+rnd()*.2,4)}   // борода
    for(const s of[-1,1])for(let i=0;i<9;i++){const z=front(f,s*.008,.1);B.hair([[s*(.002+i*.001),.103,z],[s*.02,.0995-i*.0008,z+.003],[s*(.036+rnd()*.008),.084-i*.0012,z-.012]],.0036,.8+rnd()*.18,3)}}
  if(kind==='father'){B.add(surface(clay([[0,.165,-.022,0,.172,-.021,.102,.101,hair,.02],[0,.095,-.05,0,.12,-.052,.062,.074,hair,.03]]),[-.13,0,-.16],[.13,.2,.012],.011*cell),null);cap('#16386f','#F2C14A');
    for(const s of[-1,1])for(let i=0;i<9;i++){const z=front(f,s*.008,.1);B.hair([[s*(.002+i*.001),.1035,z],[s*.018,.101-i*.0008,z+.002],[s*(.03+rnd()*.005),.092-i*.001,z-.008]],.003,.05,3)}}
  if(kind==='guy'){B.add(surface(clay([[0,.165,-.022,0,.172,-.021,.104,.102,hair,.02],[0,.095,-.05,0,.12,-.052,.063,.075,hair,.03]]),[-.13,0,-.16],[.13,.2,.012],.011*cell),null);cap(...hat)}
  if(kind==='grandma'){veil([[0,.175,-.018,0,.185,-.018,.117,.112,'#fff',.04],[0,.03,.0,0,.1,.0,.105,.098,'#fff',.05],[-.075,-.075,.0,.075,-.075,.0,.1,.1,'#fff',.06],[0,-.13,.08,0,-.06,.06,.055,.075,'#fff',.05]],[.064,.082,.13],'#F7F3EA','#B4231F');
    turn(B,[[.1,.222],[.121,.228],[.127,.25],[.12,.276],[.095,.294],[.04,.302],[0,.303]],'#F7F3EA');for(let i=0;i<4;i++)ring(B,.232+i*.014,.1255-Math.abs(i-1.3)*.003,.006,i%2?'#ece5d6':'#F7F3EA')}
  if(kind==='mother'){B.add(surface(clay([[0,.182,-.004,0,.186,-.004,.0985,.0985,hair]]),[-.11,.16,-.11],[.11,.29,.11],.011*cell,c=>c),null);
    veil([[0,.18,-.022,0,.19,-.024,.111,.108,'#fff',.03],[0,.04,-.035,0,.12,-.03,.085,.1,'#fff',.05],[0,-.07,-.075,0,.02,-.06,.06,.08,'#fff',.05]],[.079,.1,.125],'#C4252A','#F2C14A');
    for(const s of[-1,1]){B.ball(s*.083,.086,.022,.005,.012,.005,'#D5D8DE',8);B.ball(s*.083,.07,.022,.004,.006,.004,'#D5D8DE',8)}}
  if(kind==='girl'){B.add(surface(clay([[0,.178,-.014,0,.184,-.012,.1025,.1015,hair,.02],[0,.1,-.045,0,.12,-.045,.066,.078,hair,.03]]),[-.13,0,-.16],[.13,.31,.11],.011*cell,c=>c),null);cap(...hat,.206);
    for(let i=0;i<14;i++){const a=i*2.4,r=.006+i*.0012;B.hair([[0,.282,0],[Math.sin(a)*r,.325,Math.cos(a)*r],[Math.sin(a)*r*2.6,.365+rnd()*.012,Math.cos(a)*r*2.6]],.007,i%3?.88:.35,3)}          // үкі: перья на тақие
    for(const s of[-1,1]){for(let i=0;i<9;i++)B.ball(s*(.07+i*.003),.075-i*.026,-.04+Math.sin(i*.35)*.02+(i%2)*.004,.0155-i*.0006,.017,.0155-i*.0006,hair,8);B.ball(s*.097,-.158,-.028,.013,.012,.013,'#F2C14A',8)}}
  return B.geo()}
/* Тело: сидит, скрестив ноги. Начало координат на подушке */
function body({robe,trim,shirt='#F1E6CE',hands,fat=1,vest}){const B=bag(),H=hands.map(h=>[...h]),sl=vest||robe;
  const L=[[0,.15,-.02,0,.2,-.02,.185*fat,.18*fat,robe,.06],[0,.22,-.025,0,.5,-.03,.165*fat,.14*fat,robe,.08,1.12],[-.12,.525,-.03,.12,.525,-.03,.078,.078,robe,.07],
    ...[-1,1].flatMap((s,i)=>{const h=H[i],e=[s*.3,.27+Math.max(0,h[1]-.25)*.45,.06],d=new V3(h[0]-e[0],h[1]-e[1],h[2]-e[2]).normalize(),w=[h[0]-d.x*.035,h[1]-d.y*.035,h[2]-d.z*.035];
      return[[s*.12,.13,.0,s*.37,.115,.17,.115,.095,robe,.06],[s*.37,.105,.17,s*-.02,.075,.34,.09,.065,robe,.05],[s*.18,.515,-.03,e[0],e[1],e[2],.07,.058,sl,.04],[...e,...w,.058,.05,sl,.04],
        [...w,...h,.026,.03,SKIN,.008],[h[0],h[1],h[2],h[0]-s*.028,h[1]+.004,h[2]+.036,.027,.017,SKIN,.012],[h[0],h[1]+.01,h[2],h[0]-s*.038,h[1]+.026,h[2]+.008,.014,.01,SKIN,.01]]})];
  const f=clay(L);B.add(surface(f,[-.5,-.02,-.26],[.5,.64,.56],.0165*cell));
  const lap=(pts,r=.0085)=>line(B,f,pts,r,trim,.001);                                                // кайма по запаху шапана
  B.add(surface(clay([[0,.5,.02,0,.585,-.01,.075,.06,shirt]]),[-.09,.42,-.09],[.09,.65,.12],.013*cell),null);
  lap([[.062,.585],[.045,.53],[.012,.45],[-.015,.36],[-.02,.27]]);lap([[-.062,.585],[-.045,.53],[-.012,.47],[0,.44]]);
  H.forEach((h,i)=>{const s=i?1:-1,e=new V3(s*.3,.27+Math.max(0,h[1]-.25)*.45,.06),d=new V3(...h).sub(e).normalize(),c=new V3(...h).addScaledVector(d,-.045);
    B.add(new THREE.TorusGeometry(.049,.009,6,24),trim,new M4().compose(c,new Q4().setFromUnitVectors(new V3(0,0,1),d),new V3(1,1,1)))});
  {const p=[];for(let i=0;i<=20;i++){const a=(i/20-.5)*2.5,y=.3;let q=.4;for(let k=0;k<40;k++){const e=f(Math.sin(a)*q,y,Math.cos(a)*q-.025);if(e<.001)break;q-=Math.max(.001,e*.7)}p.push(new V3(Math.sin(a)*q,y,Math.cos(a)*q-.025))}
    if(!vest)B.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p),40,.012,6),trim)}                                       // пояс
  return B.geo()}
const ik=(a,b,l1,l2,pole)=>{a=new V3(...a);const d=new V3(...b).sub(a),L=Math.min(d.length(),(l1+l2)*.999),n=d.normalize(),x=(l1*l1-l2*l2+L*L)/(2*L),p=new V3(...pole);p.addScaledVector(n,-p.dot(n)).normalize();return a.addScaledVector(n,x).addScaledVector(p,Math.sqrt(Math.max(0,l1*l1-x*x))).toArray()};
const hoop=(B,f,y,z0,r,c)=>{const p=[];for(let i=0;i<28;i++){const a=i/28*6.283;let q=.6;for(let k=0;k<40;k++){const e=f(Math.sin(a)*q,y,z0+Math.cos(a)*q);if(e<.0012)break;q-=Math.max(.001,e*.75)}p.push(new V3(Math.sin(a)*q,y,z0+Math.cos(a)*q))}B.add(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(p,true),44,r,6),c)};
/* Стоящая или сидящая фигура: заданы таз, кисти и стопы, локти и колени находит обратная кинематика */
function figure({top,trim,sleeve=top,skirt,pants='#2b2f45',hands,feet,hip=[0,.93,0],lean=0,tail=.2,out=.12,hem=1,belt=1,wide=0}){const B=bag(),[,y,z]=hip,zc=z+lean,L=[[0,y-.02,z,0,y+.13,z+lean*.3,skirt?.128:.122,skirt?.1:.112,top,.05],[0,y+.13,z+lean*.3,0,y+.36,zc,.104,skirt?.122:.138,top,.06,1.1],[-.125,y+.445,zc,.125,y+.445,zc,.062,.062,top,.06]];
  const sit=feet[0][1]<y-.3&&Math.abs(feet[0][2]-z)>.25,kn=[];
  [-1,1].forEach((s,i)=>{const sh=[s*.16,y+.44,zc],h=hands[i],e=ik(sh,h,.27,.26,[s*.7,-1,-.35]),d=new V3(...h).sub(new V3(...e)).normalize(),w=h.map((v,k)=>v-d.getComponent(k)*.04);
   L.push([...sh,...e,.058,.046,sleeve,.03],[...e,...w,.046,.037,sleeve,.03],[...w,...h,.023,.028,SKIN,.008],[...h,h[0]+d.x*.03,h[1]+d.y*.03+.012,h[2]+d.z*.03,.026,.019,SKIN,.012]);
   const hp=[s*.08,y-.03,z],a=feet[i],k=ik(hp,a,.44,.43,[s*out,0,1]),m=k.map((v,q)=>lerp(v,a[q],.38));
   if(!skirt||sit)L.push([...hp,...k,.088,skirt?.09:.062,skirt||pants,.05]);
   kn.push(k);if(!skirt)L.push([...k,...m,.06,.054,pants,.03]);
   L.push([...m,...a,.055,.043,skirt&&sit?skirt:'#3a2015',.01],[a[0],a[1]-.015,a[2],a[0]+s*.015,a[1]-.03,a[2]+.13,.043,.033,'#3a2015',.03])});
  if(skirt&&sit){const[p,q]=kn,m=(p[2]+q[2])/2,b=feet[0][1]+.12,e=feet[0][2]-.03;L.push([p[0],p[1]-.005,m,q[0],q[1]-.005,m,.092,.092,skirt,.07],[0,y-.01,z+.06,0,p[1],m,.12,.1,skirt,.07],[p[0],p[1]-.03,m+.01,p[0]*1.35,b+.01,e,.085,.07,skirt,.07],[q[0],q[1]-.03,m+.01,q[0]*1.35,b+.01,e,.085,.07,skirt,.07],[0,p[1]-.03,m+.01,0,b,e+.015,.085,.075,skirt,.07])}
  if(skirt&&!sit)L.push([0,y-.04,z,0,.42,z,.125,.27,skirt,.05]);if(!skirt)L.push([0,y,z,0,y-tail,z+(sit?.08:0),.125+wide,.13+wide+tail*.14,top,.04]);
  const f0=clay(L),f=(a,b,c)=>{const d=f0(a,b,c);f.col=f0.col;return skirt&&!sit?Math.max(d,b<.3?(.13-b)*(Math.hypot(a,c-z)>.12?1:-9):-9):d};
  B.add(surface(f,[-.62,feet[0][1]-.1,Math.min(z,zc)-.36],[.62,Math.max(y+.53,hands[0][1]+.08,hands[1][1]+.08),Math.max(z+.36,feet[0][2]+.24,hands[0][2]+.1,hands[1][2]+.1)],.0175*cell));
  line(B,f,[[0,y+.47],[0,y+.36],[0,y+.24],[0,y+.14]],.0085,trim,.001);if(belt)hoop(B,f,y+.11,z+lean*.3,.013,trim);
  if(skirt&&!sit){hoop(B,f,.24,z,.012,'#F6F0E2');hoop(B,f,.34,z,.007,trim)}if(!skirt&&hem)hoop(B,f,y-tail,z,.008,trim);
  B.ball(0,y+.5,zc,.058,.05,.055,'#F1E6CE',12);return{geo:B.geo(),neck:[0,y+.478,zc+.004]}}
/* ───────── Список ───────── */
const OUT=[],T=g=>g.index.count/3|0;
/* Семья и молодёжь смотрят вдоль +z, голова отдельно: она поворачивается */
const put=(name,g)=>{g=slim(g,/^[fp]/.test(name)?.45:.3);OUT.push([name,g]);return g};
/* Дети и всадники одной сеткой и лицом вдоль +x, как все звери в life.bin. Белый цвет #ffffff потом красится в цвет одежды */
const whole=(name,b,h,{s=1,hs=1.07,look=0,nod=0,extra}={})=>{const r=figure(b),B=bag();B.add(r.geo,null);const was=LOSS;LOSS=.0018;B.add(head(h),null,new M4().compose(new V3(...r.neck),new Q4().setFromEuler(new THREE.Euler(nod,look,0)),new V3(hs,hs,hs)));LOSS=was;if(extra)extra(B);const g=B.geo();g.scale(s,s,s);g.rotateY(Math.PI/2);put(name,g)};
const FAMILY=[
 {h:{kind:'grandpa',old:2,hair:'#d9d4ca'},b:{robe:'#6B4A2B',trim:'#E8C878',hands:[[-.11,.33,.27],[.11,.33,.27]],fat:1.06}},
 {h:{kind:'grandma',old:1,skin:'#D6A583',hair:'#8d8780'},b:{robe:'#5A2A5E',trim:'#D5D8DE',hands:[[-.3,.2,.27],[.3,.2,.27]],fat:1.08}},
 {h:{kind:'father'},b:{robe:'#1E4F8F',trim:'#F2C14A',hands:[[-.3,.21,.28],[.13,.36,.3]]}},
 {h:{kind:'mother',skin:'#E0AE8A'},b:{robe:'#1F6B52',trim:'#F2C14A',vest:'#F6F0E2',hands:[[-.2,.3,.34],[.12,.24,.3]]}},
 {h:{kind:'girl',child:1,skin:'#E3B08C'},b:{robe:'#C4252A',trim:'#F2C14A',vest:'#F6F0E2',hands:[[-.26,.2,.27],[.16,.3,.33]]}},
];
FAMILY.forEach((p,i)=>{put('f'+i+'b',body(p.b));put('f'+i+'h',head(p.h))});
{const B=bag(),f=clay([[0,0,0,0,.004,0,.062,.062,'#E9B796',.02],[-.02,-.014,.035,.02,-.014,.035,.026,.026,'#E9B796',.03],[0,-.004,.062,0,-.006,.064,.006,.006,'#E9B796',.012]]);   // малыш спит в бесіке
   B.add(surface(f,[-.08,-.08,-.08],[.08,.08,.09],.007*cell,(c,x,y)=>{const m=Math.max(0,1-Math.hypot(Math.abs(x)-.03,y+.016)/.02)*.4;return[c[0],c[1]*(1-m*.4),c[2]*(1-m*.4)]}));
   for(const s of[-1,1]){line(B,f,[[s*.014,.012],[s*.024,.008],[s*.035,.012]],.0018,'#3a2018',.0005);line(B,f,[[s*.013,.024],[s*.024,.027],[s*.036,.023]],.0014,'#6b4636',0)}line(B,f,[[-.009,-.024],[0,-.0265],[.009,-.024]],.0022,'#b8524a',.0005);
   B.add(new THREE.SphereGeometry(.069,20,14,0,Math.PI*2,0,1.62).rotateX(-.75),'#F7F3EA',new M4().makeTranslation(0,.002,-.006));put('baby',B.geo())}
LOSS=.0024;cell=1;
const PALS=[
 [{top:'#B4231F',trim:'#F2C14A',sleeve:'#F6F0E2',skirt:'#A3201D',hip:[0,.11,0],hands:[[-.436,.6,-.07],[.436,.6,-.07]],feet:[[-.08,-.3,.44],[.08,-.3,.4]]},
  {kind:'girl',skin:'#E3B08C',hat:['#B4231F','#F2C14A']}],
 [{top:'#1E4F8F',trim:'#F2C14A',sleeve:'#F6F0E2',hands:[[-.455,1.24,.13],[.455,1.24,.13]],feet:[[-.17,.08,-.02],[.17,.08,-.02]],hip:[0,.88,-.1],lean:.05},
  {kind:'guy',hat:['#16386f','#F2C14A']}],
 [{top:'#1F6B52',trim:'#F2C14A',sleeve:'#F6F0E2',skirt:'#1F6B52',hands:[[-.05,1.24,.29],[.05,1.25,.3]],feet:[[-.09,.06,0],[.09,.06,0]]},
  {kind:'girl',skin:'#DFAA84',hat:['#1F6B52','#D5D8DE']}],
 [{top:'#6B2A2A',trim:'#E8C878',sleeve:'#F1E6CE',hands:[[-.26,.98,.12],[.05,1.25,.28]],feet:[[-.13,.06,0],[.13,.06,.04]]},
  {kind:'guy',hat:['#5A1A1A','#E8C878']}],
 [{top:'#5A2A6E',trim:'#D5D8DE',sleeve:'#F6F0E2',skirt:'#5A2A6E',hands:[[-.05,1.22,.3],[.06,1.23,.3]],feet:[[-.09,.06,0],[.09,.06,0]]},
  {kind:'girl',skin:'#E3B08C',hat:['#5A2A6E','#F2C14A']}],
 [{fold:1,robe:'#23456f',trim:'#E8C878',hands:[[-.09,.3,.27],[.33,.5,.25]]},
  {kind:'guy',hat:['#2b2b33','#E8C878']}],
];
PALS.forEach(([b,h],i)=>{const r=b.fold?{geo:body(b),neck:[0,.6,-.01]}:figure(b);put('p'+i+'b',r.geo);put('p'+i+'h',head({E:1.12,...h}));console.log('шея',i,r.neck.map(v=>+v.toFixed(3)))});
/* Дети: бег рисует шейдер, поэтому здесь они просто стоят, руки чуть в стороны */
LOSS=.0034;cell=1.15;
const run={hands:[[-.27,1.12,.17],[.27,1.12,.17]],feet:[[-.09,.06,0],[.09,.06,0]],tail:.1,wide:.035};
whole('boy',{top:'#1F6B52',trim:'#F2C14A',sleeve:'#F6F0E2',...run},{kind:'guy',child:1,E:1.35,skin:'#DFAA84',hat:['#1F6B52','#F2C14A']},{s:.64,hs:1.34});
whole('sis',{top:'#C4252A',trim:'#F2C14A',sleeve:'#F6F0E2',pants:'#6d2030',...run},{kind:'girl',child:1,E:1.35,skin:'#E3B08C',hat:['#B4231F','#F2C14A']},{s:.62,hs:1.34});
whole('asyq',{top:'#1E4F8F',trim:'#F2C14A',sleeve:'#F6F0E2',hip:[0,.31,-.06],hands:[[-.21,.47,.33],[.13,.36,.42]],feet:[[-.14,.06,.1],[.14,.06,.1]],lean:.15,tail:.08,out:.45,hem:0,belt:0,wide:.02},{kind:'guy',child:1,E:1.35,skin:'#DBA57F',hat:['#1E4F8F','#F2C14A']},{s:.64,hs:1.34,nod:.3,look:.2});
/* Всадники: седло на высоте 1.45, ноги по бокам */
LOSS=.006;cell=1.5;
const seat=B=>{const f=clay([[0,1.44,-.2,0,1.43,.2,.075,.07,'#9C1C1B',.05,.8],[0,1.5,.2,0,1.6,.22,.035,.045,'#7a1817',.03],[-.1,1.5,-.24,.1,1.5,-.24,.05,.05,'#7a1817',.04]]);B.add(surface(f,[-.26,1.3,-.36],[.26,1.7,.34],.02*cell))};
const ride={hip:[0,1.57,-.02],feet:[[-.36,.92,.14],[.36,.92,.14]],lean:.07,tail:.12,out:.9,hem:0};
whole('rider',{top:'#ffffff',trim:'#F2C14A',hands:[[-.07,1.62,.39],[.07,1.62,.39]],...ride},{kind:'guy',E:1.3,hat:['#2b2b33','#E8C878']},{extra:seat});
whole('girl',{top:'#ffffff',trim:'#F2C14A',sleeve:'#F6F0E2',pants:'#6d2030',hands:[[-.33,2.36,.02],[.06,1.62,.38]],...ride},{kind:'girl',E:1.3,skin:'#E3B08C',hat:['#B4231F','#F2C14A']},{extra:B=>{seat(B);B.hair([[-.33,2.3,.0],[-.35,2.5,-.03],[-.36,2.66,-.1]],.016,'#3a2015',4);B.hair([[-.36,2.65,-.1],[-.36,2.7,-.26],[-.34,2.58,-.42]],.01,'#3a2015',5)}});
/* Запись: положения по 12 бит, цвета и нормали по 8 бит */
const srgb=c=>Math.round(255*(c<.0031308?c*12.92:1.055*Math.pow(clamp(c),1/2.4)-.055)),H=[],parts=[];
for(const[name,g]of OUT){const p=g.attributes.position.array,n=g.attributes.normal.array,c=g.attributes.color.array,N=p.length/3,lo=[9,9,9],hi=[-9,-9,-9];for(let i=0;i<N*3;i++){lo[i%3]=Math.min(lo[i%3],p[i]);hi[i%3]=Math.max(hi[i%3],p[i])}
  if(N>65535)throw name;const q=new Uint16Array(N*3).map((_,i)=>Math.round((p[i]-lo[i%3])/(hi[i%3]-lo[i%3])*4095)),ix=new Uint16Array(g.index.array),k=new Uint8Array(N*4),m=new Int8Array(N*3);
  for(let i=0;i<N;i++){const l=Math.hypot(n[i*3],n[i*3+1],n[i*3+2])||1,w=Math.min(c[i*3],c[i*3+1],c[i*3+2])>.985?255:0;for(let j=0;j<3;j++){k[i*4+j]=srgb(c[i*3+j]);m[i*3+j]=Math.round(n[i*3+j]/l*31)*4}k[i*4+3]=w}
  for(let i=N*3-1;i>2;i--)q[i]-=q[i-3];for(let i=ix.length-1;i>0;i--)ix[i]-=ix[i-1];           // разности сжимаются вдвое лучше
  const b=Buffer.concat([q,ix,k,m].map(a=>Buffer.from(a.buffer)));parts.push(b,Buffer.alloc((4-b.length%4)%4));H.push([name,N,ix.length,lo.map(v=>+v.toFixed(5)),hi.map((v,i)=>+(lo[i]+(v-lo[i])*65535/4095).toFixed(5))]);console.log(name,N,ix.length/3)}
let h=JSON.stringify(H);h+=' '.repeat((4-Buffer.byteLength(h)%4)%4);const len=Buffer.alloc(4);len.writeUInt32LE(Buffer.byteLength(h));const all=gzipSync(Buffer.concat([len,Buffer.from(h),...parts]),{level:9});writeFileSync(new URL(process.env.OUT||'../people.bin',import.meta.url),all);console.log('KB',all.length>>10,'треугольников',OUT.reduce((a,[,g])=>a+T(g),0));
