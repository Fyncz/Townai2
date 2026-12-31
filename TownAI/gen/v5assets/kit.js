// Toolkit: maths, materials, Roblox-style avatars, props
import * as T from 'three';
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js';
import {mergeGeometries} from 'three/addons/utils/BufferGeometryUtils.js';
T.BufferGeometry.prototype.nix=function(){return this.index?this.toNonIndexed():this};
export const cl=(x,a=0,b=1)=>Math.min(b,Math.max(a,x)), S=(t,a,b)=>{const x=cl((t-a)/(b-a));return x*x*(3-2*x)}, mix=(a,b,u)=>a+(b-a)*u, lin=(t,a,b)=>cl((t-a)/(b-a));
export const back=(t,a,b)=>{const x=cl((t-a)/(b-a))-1;return 1+2.7*x*x*x+1.7*x*x};
export const hash=n=>{const s=Math.sin(n*127.1)*43758.5453;return s-Math.floor(s)}, noise=(t,s=0)=>{const i=Math.floor(t),f=t-i,u=f*f*(3-2*f);return mix(hash(i+s*57.3),hash(i+1+s*57.3),u)*2-1};
const mc={};
export function mat(c,o={}){const k=c+JSON.stringify(o);return mc[k]??=new T.MeshStandardMaterial({color:c,roughness:o.r??.55,metalness:o.m??0,emissive:o.e??0,emissiveIntensity:o.ei??1,transparent:!!o.a,opacity:o.a??1,side:o.ds?T.DoubleSide:T.FrontSide})}
export const neon=(c,k=2)=>{const id='n'+c+k;if(!mc[id]){mc[id]=new T.MeshBasicMaterial({color:c});mc[id].color.multiplyScalar(k)}return mc[id]};
const gc={};
export const rb=(w,h,d,r=.07)=>gc[[w,h,d,r]]??=new RoundedBoxGeometry(w,h,d,2,Math.min(r,w/2.1,h/2.1,d/2.1)).nix();
export const bx=(w,h,d)=>gc['b'+[w,h,d]]??=new T.BoxGeometry(w,h,d).nix();
export const cy=(r1,r2,h,n=24)=>gc['c'+[r1,r2,h,n]]??=new T.CylinderGeometry(r1,r2,h,n).nix();
export const sp=(r,a=20,b=14)=>gc['s'+[r,a,b]]??=new T.SphereGeometry(r,a,b).nix();
const E=new T.Euler,Q=new T.Quaternion;
export class Build{ // collects parts and merges them per material
  constructor(){this.m=new Map}
  add(geo,material,x=0,y=0,z=0,rx=0,ry=0,rz=0,s=1){const g=geo.clone();const sc=Array.isArray(s)?new T.Vector3(...s):new T.Vector3(s,s,s);g.applyMatrix4(new T.Matrix4().compose(new T.Vector3(x,y,z),Q.setFromEuler(E.set(rx,ry,rz)),sc));if(this.M)g.applyMatrix4(this.M);if(!this.m.has(material))this.m.set(material,[]);this.m.get(material).push(g);return this}
  to(group,{cast=true,recv=true}={}){for(const[m,l]of this.m){for(const g of l)for(const k of Object.keys(g.attributes))if(!['position','normal','uv'].includes(k))g.deleteAttribute(k);const me=new T.Mesh(mergeGeometries(l),m);me.castShadow=cast&&!m.isMeshBasicMaterial&&!m.transparent;me.receiveShadow=recv;group.add(me)}return group}
}
export function canvasTex(w,h,fn){const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');fn(g,w,h);const t=new T.CanvasTexture(c);t.colorSpace=T.SRGBColorSpace;t.anisotropy=4;t.g=g;return t}
// ---------- faces
const fc={};
export function faceMat(exp,girl){const k=exp+(girl?1:0);if(fc[k])return fc[k];const open=exp.endsWith('_o'),e=exp.replace('_o','');
 const tex=canvasTex(512,440,g=>{g.scale(2,2);g.lineCap='round';g.lineJoin='round';const K='#17120f';
  const eye=(x,y,rx,ry,hl=1)=>{g.fillStyle=K;g.beginPath();g.ellipse(x,y,rx,ry,0,0,7);g.fill();if(hl){g.fillStyle='#fff';g.beginPath();g.ellipse(x-rx*.3,y-ry*.42,rx*.36,ry*.28,0,0,7);g.fill()}
    if(girl){g.strokeStyle=K;g.lineWidth=4.5;const s=x<128?-1:1;for(const a of[0,.45]){g.beginPath();g.moveTo(x+s*rx*.75,y-ry*(.55+a*.6));g.lineTo(x+s*(rx+9),y-ry*(.75+a*1.1));g.stroke()}}};
  const wide=(x,y,r,p)=>{g.fillStyle='#fff';g.strokeStyle=K;g.lineWidth=5;g.beginPath();g.ellipse(x,y,r,r*1.15,0,0,7);g.fill();g.stroke();g.fillStyle=K;g.beginPath();g.arc(x,y,p,0,7);g.fill()};
  const brow=(a,b,w=7)=>{g.strokeStyle=K;g.lineWidth=w;for(const s of[-1,1]){g.beginPath();g.moveTo(128+s*24,a);g.lineTo(128+s*56,b);g.stroke()}};
  const mouth=f=>{g.strokeStyle=K;g.lineWidth=7;g.beginPath();f(g);g.stroke()};
  const om=(rx,ry,y=158)=>{g.fillStyle='#3a0f12';g.strokeStyle=K;g.lineWidth=5;g.beginPath();g.ellipse(128,y,rx,ry,0,0,7);g.fill();g.stroke();g.save();g.clip();g.fillStyle='#e0606a';g.beginPath();g.ellipse(128,y+ry*.85,rx*.8,ry*.5,0,0,7);g.fill();g.restore()};
  const X=[90,166];
  if(e=='smile'){X.forEach(x=>eye(x,96,12,18));brow(64,66,5);open?om(17,14):mouth(g=>g.arc(128,128,36,.5,Math.PI-.5))}
  if(e=='happy'){X.forEach(x=>eye(x,96,13,19));brow(60,64,5);g.fillStyle='#3a0f12';g.strokeStyle=K;g.lineWidth=5;g.beginPath();g.moveTo(92,140);g.quadraticCurveTo(128,146,164,140);g.quadraticCurveTo(158,186,128,186);g.quadraticCurveTo(98,186,92,140);g.closePath();g.fill();g.stroke();g.fillStyle='#fff';g.fillRect(101,144,54,10)}
  if(e=='flat'){X.forEach(x=>eye(x,96,12,18));brow(66,66,6);open?om(15,12):mouth(g=>{g.moveTo(104,158);g.lineTo(152,158)})}
  if(e=='scared'){X.forEach(x=>wide(x,98,21,8));brow(56,70,6);open?om(18,16,164):mouth(g=>{g.moveTo(98,164);for(let i=1;i<=6;i++)g.lineTo(98+i*10,164+(i%2?-7:5))})}
  if(e=='shock'){X.forEach(x=>wide(x,94,24,7));brow(48,54,6);om(19,24,166)}
  if(e=='angry'){X.forEach(x=>eye(x,102,13,16));brow(88,66,10);open?om(22,14,164):mouth(g=>g.arc(128,186,34,Math.PI+.6,-.6))}
  if(e=='sad'||e=='cry'){X.forEach(x=>eye(x,100,14,20));brow(62,78,6);open?om(18,17,164):mouth(g=>g.arc(128,184,30,Math.PI+.5,-.5));if(e=='cry'){g.fillStyle='#8fd8ff';g.strokeStyle='#4aa8e0';g.lineWidth=2;for(const x of X){g.beginPath();g.moveTo(x-8,120);g.quadraticCurveTo(x-13,170,x-3,196);g.quadraticCurveTo(x+13,170,x+8,120);g.closePath();g.fill();g.stroke()}}}
  if(e=='sly'){X.forEach(x=>{eye(x,100,13,15)});g.strokeStyle=K;g.lineWidth=8;for(const x of X){g.beginPath();g.moveTo(x-20,90);g.lineTo(x+20,90);g.stroke()}brow(72,60,6);mouth(g=>{g.moveTo(94,154);g.quadraticCurveTo(130,176,168,146)})}
  if(e=='sus'){X.forEach(x=>eye(x,100,14,9));brow(82,76,8);mouth(g=>{g.moveTo(104,160);g.quadraticCurveTo(128,154,152,162)})}
  if(e=='puzzled'){eye(90,98,13,19);eye(166,96,14,20);g.strokeStyle=K;g.lineWidth=7;g.beginPath();g.moveTo(70,70);g.lineTo(106,72);g.stroke();g.beginPath();g.moveTo(148,56);g.quadraticCurveTo(168,42,188,54);g.stroke();mouth(g=>{g.moveTo(108,162);g.quadraticCurveTo(122,152,134,160);g.quadraticCurveTo(144,166,154,156)})}
  if(e=='evil'){for(const x of X){const s=x<128?-1:1;g.fillStyle='#c65bff';g.beginPath();g.moveTo(x-s*22,110);g.quadraticCurveTo(x,72,x+s*24,78);g.quadraticCurveTo(x+s*20,122,x-s*22,110);g.fill();g.fillStyle='#fff';g.beginPath();g.ellipse(x,98,4,11,0,0,7);g.fill()}g.fillStyle='#c65bff';g.beginPath();g.moveTo(70,140);g.quadraticCurveTo(128,172,186,140);g.quadraticCurveTo(170,196,128,198);g.quadraticCurveTo(86,196,70,140);g.fill();g.fillStyle='#12041c';for(let i=0;i<9;i++){g.beginPath();g.moveTo(80+i*12,148+8*Math.sin(i/8*3.14));g.lineTo(86+i*12,176);g.lineTo(92+i*12,148+8*Math.sin(i/8*3.14));g.fill()}}
  if(e=='eyes'){for(const x of X){g.fillStyle='#c65bff';g.beginPath();g.ellipse(x,97,14,20,0,0,7);g.fill();g.fillStyle='#fff';g.beginPath();g.ellipse(x,97,4,13,0,0,7);g.fill()}brow(60,64,5);mouth(g=>g.arc(128,128,36,.5,Math.PI-.5))}
 });
 const glow=e=='evil';const m=glow?new T.MeshBasicMaterial({map:tex,transparent:true}):new T.MeshStandardMaterial({map:tex,transparent:true,roughness:.6});if(glow)m.color.multiplyScalar(2.2);if(e=='eyes'){m.emissiveMap=tex;m.emissive=new T.Color(0xffffff);m.emissiveIntensity=1.6}
 m.polygonOffset=true;m.polygonOffsetFactor=-2;return fc[k]=m}
const headGeo=(()=>{const p=[],r=.62,h=.6,c=.17;p.push(new T.Vector2(0,-h));for(let i=0;i<=5;i++){const a=i/5*Math.PI/2;p.push(new T.Vector2(r-c+c*Math.sin(a),-h+c-c*Math.cos(a)))}for(let i=0;i<=5;i++){const a=i/5*Math.PI/2;p.push(new T.Vector2(r-c+c*Math.cos(a),h-c+c*Math.sin(a)))}p.push(new T.Vector2(0,h));return new T.LatheGeometry(p,32).nix()})();
const faceGeo=new T.CylinderGeometry(.632,.632,1.02,28,1,true,-.95,1.9);
export function helmet(color){const g=new T.Group,b=new Build;b.add(new T.SphereGeometry(.98,32,20,Math.PI/2+.82,Math.PI*2-1.64).nix(),mat(color,{r:.3,ds:1}),0,0,0);b.add(new T.TorusGeometry(.7,.13,10,28).nix(),mat(0xdfe6ee,{r:.35}),0,-.7,0,Math.PI/2);b.add(cy(.22,.22,.18,16),mat(0xffc93a),.95,0,0,0,0,Math.PI/2).add(cy(.22,.22,.18,16),mat(0xffc93a),-.95,0,0,0,0,Math.PI/2);return b.to(g)}
export function tagSprite(txt,color){const t=canvasTex(512,128,(g,w,h)=>{g.font='800 64px Mont';g.textAlign='center';g.textBaseline='middle';g.lineWidth=14;g.lineJoin='round';g.strokeStyle='rgba(10,12,20,.9)';g.strokeText(txt,w/2,h/2);g.fillStyle=color;g.fillText(txt,w/2,h/2)});const s=new T.Sprite(new T.SpriteMaterial({map:t,transparent:true,depthWrite:false}));s.scale.set(4,1,1);s.renderOrder=5;return s}
export class Avatar{
 constructor(c){Object.assign(this,c);const g=this.g=new T.Group,suit=mat(c.color,{r:.5}),dark=mat(new T.Color(c.color).multiplyScalar(.55).getHex(),{r:.6}),glove=mat(0xe9eef4,{r:.5}),boot=mat(0x2b303b,{r:.6}),grey=mat(0x9aa6b5,{r:.4,m:.3});this.scale=c.s??1;
  const limb=(x,y)=>{const p=new T.Group;p.position.set(x,y,0);g.add(p);return p};
  this.body=new T.Group;g.add(this.body);this.body.position.y=2;
  const b=new Build;b.add(rb(2,2,1),suit,0,1,0).add(rb(2.05,.3,1.07,.05),boot,0,.22,0).add(rb(.4,.26,.1,.04),mat(0xffc93a,{r:.3,m:.5}),0,.22,.55).add(rb(1.25,.24,1.06,.08),glove,0,1.92,0)
   .add(rb(.86,.56,.12,.05),glove,.42,1.28,.53).add(cy(.07,.07,.06,12),neon(0xff4040,1.6),.18,1.38,.6,Math.PI/2).add(cy(.07,.07,.06,12),neon(0x40ff80,1.6),.42,1.38,.6,Math.PI/2).add(cy(.07,.07,.06,12),neon(0x40b0ff,1.6),.66,1.38,.6,Math.PI/2).add(rb(.6,.1,.05,.02),boot,.42,1.14,.6)
   .add(rb(1.5,1.55,.62,.16),dark,0,1.05,-.78).add(cy(.24,.24,1.3,16),grey,.38,1.08,-1.12).add(cy(.24,.24,1.3,16),grey,-.38,1.08,-1.12);
  if(c.coat){const w=mat(0xf4f7fa,{r:.7});b.add(rb(.62,2.02,1.1,.06),w,.72,1,0).add(rb(.62,2.02,1.1,.06),w,-.72,1,0).add(rb(2.1,.9,.2,.06),w,0,-.3,-.52).add(rb(.55,.9,.2,.06),w,.76,-.3,.5).add(rb(.55,.9,.2,.06),w,-.76,-.3,.5).add(rb(.3,.09,.06,.02),neon(0x30e070,1.6),-.7,1.35,.58).add(rb(.09,.3,.06,.02),neon(0x30e070,1.6),-.7,1.35,.58)}
  b.to(this.body);
  const mkArm=x=>{const p=new T.Group;p.position.set(x,1.8,0);this.body.add(p);const q=new T.Group;p.add(q);new Build().add(rb(.96,2,.96),c.coat?mat(0xf4f7fa,{r:.7}):suit,0,-.8,0).add(rb(1.04,.42,1.04,.1),c.coat?mat(0xe3eaf0):dark,0,.02,0).add(rb(1.03,.52,1.03,.1),glove,0,-1.56,0).to(q);p.q=q;return p};
  this.lA=mkArm(1.5);this.rA=mkArm(-1.5);
  const mkLeg=x=>{const p=limb(x,2);new Build().add(rb(.97,2,.97),suit,0,-1,0).add(rb(1.03,.6,1.1,.1),boot,0,-1.7,.02).add(rb(1,.12,1,.04),dark,0,-1,0).to(p);return p};
  this.lL=mkLeg(.5);this.rL=mkLeg(-.5);
  const h=this.head=new T.Group;h.position.y=2;this.body.add(h);const hb=new Build().add(headGeo,mat(c.skin,{r:.6}),0,.6,0);c.hat?.(hb);hb.to(h);
  this.face=new T.Mesh(faceGeo,faceMat('smile',c.girl));this.face.position.y=.6;h.add(this.face);
  this.helm=helmet(c.color);this.helm.position.y=.62;h.add(this.helm);
  this.tag=tagSprite(c.name,'#fff');this.tag.position.y=6.35;g.add(this.tag);g.scale.setScalar(this.scale);this.seed=c.i*7.7}
 reset(){const z=o=>o.rotation.set(0,0,0);[this.lA,this.rA,this.lL,this.rL,this.head,this.body,this.g].forEach(z);this.lA.q.position.y=this.rA.q.position.y=0;this.g.position.set(0,0,0);this.g.scale.setScalar(this.scale);this.body.position.y=2;this.g.visible=false;this.helm.visible=false;this.tag.visible=false;this.exp('smile')}
 exp(e){this.face.material=faceMat(e,this.girl);return this}
 at(x,z,ry=0,e){this.g.visible=true;this.g.position.set(x,0,z);this.g.rotation.y=ry;if(e)this.exp(e);return this}
 idle(t){t+=this.seed;const b=Math.sin(t*2.1);this.body.position.y=2+b*.025;this.lA.rotation.set(b*.04,0,.06+b*.015);this.rA.rotation.set(-b*.04,0,-.06-b*.015);this.head.rotation.set(noise(t*.5,1)*.06,noise(t*.4,2)*.14,0);return this}
 walk(p,a=.75){const s=Math.sin(p);this.lL.rotation.x=s*a;this.rL.rotation.x=-s*a;this.lA.rotation.x=-s*a*.9;this.rA.rotation.x=s*a*.9;this.g.position.y=Math.abs(Math.cos(p))*.14;this.body.rotation.x=a*.1;return this}
 arm(w,rx,rz=0,ry=0){this[w].rotation.set(rx,ry,rz);return this}
 look(rx,ry,rz=0){this.head.rotation.set(rx,ry,rz);return this}
}
const cap=(b,m,y=.92,s=1)=>b.add(new T.SphereGeometry(.68,24,12,0,Math.PI*2,0,Math.PI/2).nix(),m,0,y-.12,-.02,0,0,0,[1.02*s,.72,1.04*s]).add(rb(1.3,.75,.5,.2),m,0,.72,-.42);
export const hairMax=b=>{const m=mat(0x6b3f1f,{r:.7});cap(b,m);b.add(rb(1.02,.26,.3,.1),m,0,1.05,.5);for(let i=0;i<9;i++){const a=i*2.4,r=.12+.4*(i/9);b.add(cy(.02,.24,.62,8),m,Math.cos(a)*r,1.38-r*.35,Math.sin(a)*r-.05,Math.sin(a)*.7,0,-Math.cos(a)*.7)}for(let i=-2;i<3;i++)b.add(cy(.02,.17,.42,8),m,i*.21,1.08,.52-Math.abs(i)*.06,2.2,0,i*.1)};
export const hairLily=b=>{const m=mat(0x7a4522,{r:.7}),p=mat(0xffe14d);cap(b,m);b.add(rb(1.1,.28,.3,.12),m,0,1.04,.5);for(const s of[-1,1])b.add(sp(.3),m,s*.92,.95,-.1).add(sp(.24),m,s*1.06,.55,-.12).add(sp(.15),m,s*1.12,.24,-.12).add(cy(.02,.2,.3,10),p,s*.72,1.18,-.05,0,0,1.57).add(cy(.02,.2,.3,10),p,s*.72+.2*s,1.18,-.05,0,0,-1.57)};

// ---------- monster
export function makeMonster(){const g=new T.Group,sk=mat(0x2a1640,{r:.35}),sk2=mat(0x160a24,{r:.4}),cw=mat(0xd9c8ff,{r:.3}),pu=neon(0xb030ff,3),sl=mat(0x9a35ff,{r:.15,e:0x5a10b0,ei:.8});const M={g};
 const b=new Build;b.add(rb(3.6,3.2,2.4,.3),sk,0,0,0,.25).add(rb(2.6,1.6,2.1,.25),sk2,0,-1.9,-.1);for(let i=0;i<5;i++)b.add(cy(.01,.32,1.3,8),cw,0,1.4-i*.75,-1.3-.1*i,-1.1);for(let i=0;i<7;i++)b.add(sp(.2+.13*hash(i)),sl,(hash(i+9)-.5)*3,(hash(i+4)-.3)*2.4,1.15);M.body=new T.Group;M.body.position.y=5;b.to(M.body);g.add(M.body);
 const hd=M.head=new T.Group;hd.position.set(0,2,.9);M.body.add(hd);const h=new Build;h.add(rb(2.7,1.5,2.3,.25),sk,0,.65,.2);for(const[x,y,r]of[[-.75,.85,.26],[.75,.85,.26],[-.3,1.12,.15],[.3,1.12,.15],[-1.1,1.15,.12],[1.1,1.15,.12]])h.add(sp(r),pu,x,y,1.33);for(let i=0;i<8;i++)h.add(cy(.17,.01,.62,6),cw,-1.05+i*.3,-.25,1.2);for(const s of[-1,1])h.add(cy(.01,.3,1.4,8),cw,s*1.1,1.7,-.2,-.3,0,-s*.5);h.to(hd);
 const jw=M.jaw=new T.Group;jw.position.set(0,-.05,-.6);hd.add(jw);const j=new Build;j.add(rb(2.5,.6,2.2,.2),sk2,0,-.45,.9).add(rb(1.7,.1,1.7,.04),sl,0,-.13,.85);for(let i=0;i<7;i++)j.add(cy(.01,.16,.55,6),cw,-.95+i*.32,.05,1.8);j.to(jw);
 M.arms=[-1,1].map(s=>{const p=new T.Group;p.position.set(s*2.2,1,.1);M.body.add(p);const u=new Build;u.add(rb(1.1,2.6,1.1,.2),sk,0,-1.1,0).add(sp(.75),sk2,0,0,0);u.to(p);const f=new T.Group;f.position.set(0,-2.3,0);p.add(f);const q=new Build;q.add(rb(.95,2.6,.95,.18),sk2,0,-1.1,0).add(rb(1.3,.7,1.2,.2),sk,0,-2.5,0);for(let i=0;i<4;i++)q.add(cy(.17,.01,1.25,6),cw,-.48+i*.32,-3.3,.25,-.25);q.to(f);p.f=f;return p});
 M.legs=[-1,1].map(s=>{const p=new T.Group;p.position.set(s*.9,3.2,-.1);g.add(p);new Build().add(rb(1.1,3.2,1.2,.2),sk,0,-1.4,0).add(rb(1.3,.5,1.7,.15),sk2,0,-2.95,.25).to(p);return p});
 M.tent=[];for(let k=0;k<4;k++){const s=k%2?1:-1;let par=new T.Group;par.position.set(s*1.1,1-(k>1?1.3:0),-1.2);par.rotation.set(-.6,0,-s*(k>1?1.5:.8));M.body.add(par);const ch=[];for(let i=0;i<8;i++){const w=.6*(1-i/9);const o=new T.Group;o.position.y=i?.78:0;par.add(o);new Build().add(rb(w,.95,w,.12),i%2?sk:sk2,0,.4,0).add(sp(w*.28),sl,0,.4,w*.5).to(o);ch.push(o);par=o}M.tent.push(ch)}
 M.pose=(t,o=1)=>{M.tent.forEach((c,k)=>c.forEach((q,i)=>q.rotation.set(Math.sin(t*3+k*2-i*.6)*.2,0,Math.sin(t*2.4+k*1.7-i*.5)*.24)));M.jaw.rotation.x=.12+.5*o;M.head.rotation.set(-.1*o,Math.sin(t*1.7)*.12,Math.sin(t*2.3)*.06);M.body.rotation.set(.1,0,Math.sin(t*1.4)*.03);M.body.position.y=5+Math.sin(t*2.6)*.08;M.arms.forEach((a,i)=>{const s=i?1:-1;a.rotation.set(-.35+Math.sin(t*2+i)*.08,0,s*.4);a.f.rotation.set(-.6,0,-s*.25)});M.legs.forEach(l=>l.rotation.set(0,0,0))};
 g.visible=false;return M}
export {T,headGeo,faceGeo,cap};
