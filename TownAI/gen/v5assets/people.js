// Cast: the four astronauts, civilians, the watcher, static crowds, crawlers, plasma gun, slime strands
import {T,cl,S,mix,lin,hash,noise,mat,neon,rb,bx,cy,sp,Build,Avatar,headGeo,faceGeo,faceMat,cap,hairMax,hairLily,makeMonster} from './kit.js';
const PI=Math.PI,V=(x,y,z)=>new T.Vector3(x,y,z);
const glass=new T.MeshStandardMaterial({color:0xbfe6ff,transparent:true,opacity:.13,roughness:.04,metalness:.2,depthWrite:false});
const visor=new T.SphereGeometry(.93,28,18,PI/2-.86,1.72);
const roundHeadGeo=new T.SphereGeometry(.68,24,16).nix();
const suit=c=>{const a=new Avatar(c);a.vis=new T.Mesh(visor,glass);a.vis.renderOrder=4;a.helm.add(a.vis);return a};
const shortHair=(c,y=.92)=>b=>{const m=mat(c,{r:.75});cap(b,m,y);b.add(rb(1.08,.24,.3,.1),m,0,1.06,.46)};
const beard=(b,c)=>{const m=mat(c,{r:.85});b.add(rb(1.04,.3,.24,.1),m,0,.1,.5).add(rb(.2,.55,.6,.08),m,.56,.36,.12).add(rb(.2,.55,.6,.08),m,-.56,.36,.12)};
export const Max=suit({name:'Max',color:0xe23b3b,skin:0xf2c49b,hat:hairMax,i:0});
export const Mark=suit({name:'Mark',color:0x2f6fe0,skin:0xd9a071,i:1,hat:b=>{shortHair(0x2a1c14)(b);b.add(rb(.9,.3,.5,.12),mat(0x2a1c14,{r:.75}),.1,1.28,.12,0,0,-.12);beard(b,0x2a1c14)}});
export const Josh=suit({name:'Josh',color:0x38a84e,skin:0x9a6238,i:2,hat:b=>{const m=mat(0x17110e,{r:.9});cap(b,m);b.add(rb(.96,.34,.9,.12),m,0,1.28,-.02).add(cy(.7,.7,.16),mat(0xffd42e),0,.98,0)}});
export const Ash=suit({name:'Ash',color:0xff8a1e,skin:0xf6cda8,girl:1,i:3,hat:b=>{const m=mat(0xa83a1e,{r:.6});cap(b,m);b.add(rb(.8,.28,.3,.12),m,-.18,1.06,.5,0,0,.22).add(rb(.3,1.0,.5,.12),m,.6,.55,-.05).add(rb(.3,1.0,.5,.12),m,-.6,.55,-.05).add(rb(.55,1.5,.45,.2),m,0,.35,-.78,.25).add(cy(.2,.2,.2),mat(0x35c8f5),0,1.02,-.72,.6)}});
export const CREW4=[Max,Mark,Josh,Ash];
const torus=(r,q,a=6.3)=>new T.TorusGeometry(r,q,8,22,a).nix();
function torso(b,c){const s=mat(c.shirt,{r:.75}),p=mat(c.pants,{r:.8});b.add(rb(2,2,1),s,0,1,0).add(rb(2.03,.3,1.04,.05),p,0,.12,0);
 if(c.coat){const k=mat(c.coat,{r:.7});b.add(rb(.72,2.06,1.12,.06),k,.68,1,0).add(rb(.72,2.06,1.12,.06),k,-.68,1,0).add(rb(2.06,2.06,.3,.06),k,0,1,-.44);if(c.long)b.add(rb(2.1,1.7,.24,.06),k,0,-.75,-.46).add(rb(.62,1.7,.24,.06),k,.75,-.75,.44).add(rb(.62,1.7,.24,.06),k,-.75,-.75,.44).add(rb(.24,1.7,.9,.06),k,.98,-.75,0).add(rb(.24,1.7,.9,.06),k,-.98,-.75,0);b.add(rb(.2,.9,.08,.03),k,.32,1.5,.56,0,0,.32).add(rb(.2,.9,.08,.03),k,-.32,1.5,.56,0,0,-.32)}
 if(c.tie){const k=mat(c.tie,{r:.5});b.add(rb(.3,.22,.12,.04),k,0,1.82,.54).add(rb(.32,1.25,.1,.04),k,0,1.12,.53)}
 if(c.hood){const k=mat(new T.Color(c.shirt).multiplyScalar(.75).getHex(),{r:.8});b.add(rb(1.3,.5,.16,.08),k,0,.6,.5).add(rb(1.5,.5,.6,.2),k,0,1.95,-.42).add(rb(.07,.6,.06,.02),mat(0xffffff),.22,1.55,.53).add(rb(.07,.6,.06,.02),mat(0xffffff),-.22,1.55,.53)}}
const specs=b=>{const g=mat(0x0c0d10,{r:.3});for(const s of[-1,1])b.add(torus(.22,.045),g,s*.25,.68,.68).add(rb(.05,.05,.7,.02),g,s*.6,.7,.35);b.add(rb(.12,.05,.05,.02),g,0,.7,.71)};
export function civ(c){const o=Object.create(Avatar.prototype);Object.assign(o,{shirt:0xffffff,pants:0x2f3a52,shoe:0x24262c,skin:0xf2c49b,s:1,i:5},c);const g=o.g=new T.Group;o.body=new T.Group;o.body.position.y=2;g.add(o.body);const b=new Build;torso(b,o);b.to(o.body);
 const sl=mat(o.coat??o.shirt,{r:.75}),sk=mat(o.skin,{r:.6});const arm=x=>{const p=new T.Group,q=new T.Group;p.position.set(x,1.8,0);o.body.add(p);p.add(q);p.q=q;new Build().add(rb(.94,1.6,.94),sl,0,-.6,0).add(rb(.9,.62,.9,.12),sk,0,-1.5,0).to(q);return p};o.lA=arm(1.48);o.rA=arm(-1.48);
 const leg=x=>{const p=new T.Group;p.position.set(x,2,0);g.add(p);new Build().add(rb(.97,1.7,.97),mat(o.pants,{r:.8}),0,-.82,0).add(rb(1,.42,1.2,.1),mat(o.shoe,{r:.4}),0,-1.8,.1).to(p);return p};o.lL=leg(.5);o.rL=leg(-.5);
 const h=o.head=new T.Group;h.position.y=2;o.body.add(h);const hb=new Build().add(headGeo,sk,0,.6,0);o.hat?.(hb);if(o.glasses)specs(hb);if(o.beard)beard(hb,o.beard);hb.to(h);o.face=new T.Mesh(faceGeo,faceMat('smile',o.girl));o.face.position.y=.6;h.add(o.face);o.helm=new T.Group;o.tag=new T.Group;o.scale=o.s;g.scale.setScalar(o.s);o.seed=o.i*7.7;return o}
const longHair=c=>b=>{const m=mat(c,{r:.7});cap(b,m);b.add(rb(1.36,1.6,.42,.2),m,0,.3,-.5).add(rb(.3,1.2,.6,.12),m,.62,.5,-.05).add(rb(.3,1.2,.6,.12),m,-.62,.5,-.05).add(rb(.9,.26,.3,.12),m,0,1.06,.5)};
export const MaxH=civ({shirt:0xe23b3b,hood:1,pants:0x31456e,shoe:0xf2f2f2,hat:hairMax,i:0});
export const MaxS=civ({shirt:0xffffff,coat:0x1c2744,tie:0xe23b3b,pants:0x1c2744,hat:hairMax,i:0});
export const Mum=civ({shirt:0x2fa39a,pants:0x3c3350,hat:longHair(0x6b3f1f),girl:1,i:6});
export const Dad=civ({shirt:0x3b5f9a,coat:0x5a4634,pants:0x33302c,hat:shortHair(0x6b3f1f),beard:0x6b3f1f,i:7});
export const Lily=civ({shirt:0xff7fc0,pants:0x7a3f8a,hat:hairLily,skin:0xf6cda8,girl:1,s:.8,i:8});
export const Rep1=civ({shirt:0xf4f4f4,coat:0x3f4654,tie:0x2f6fe0,pants:0x3f4654,hat:shortHair(0x111015),skin:0xc98a5a,i:9});
export const Rep2=civ({shirt:0xf4f4f4,coat:0xb0304a,pants:0x25222c,hat:longHair(0xe8b84a),girl:1,i:10});
export const Cams=[0x45505e,0x6a4a8a].map((c,i)=>civ({shirt:c,pants:0x22262e,hat:shortHair(i?0x8a5a2a:0x222222),i:11+i}));
// the watcher = the user's avatar (curly black hair, dark headband, pale face, red clown nose, black hoodie with a crown badge) + green tie + black glasses
const curls=b=>{const m=mat(0x14110f,{r:.85});cap(b,m,.94,1.06);b.add(cy(.665,.665,.2,30),mat(0x24201f,{r:.9}),0,.99,0);for(let i=0;i<30;i++){const a=i*2.4,q=(i+.5)/30,r=.74*Math.sqrt(q),y=1.42-.5*q*q;if(Math.sin(a)*r>.42&&y<1.22)continue;b.add(new T.SphereGeometry(.25+.07*hash(i),10,8).nix(),m,Math.cos(a)*r,y,Math.sin(a)*r-.06)}for(const s of[-1,1])for(let i=0;i<3;i++)b.add(new T.SphereGeometry(.23,10,8).nix(),m,s*.66,.98-i*.24,-.02-i*.1);for(let i=-2;i<3;i++)b.add(new T.SphereGeometry(.24,10,8).nix(),m,i*.24,1.2,.42-Math.abs(i)*.05)};
export const Watcher=civ({shirt:0x0b0d15,hood:1,tie:0x12c04a,pants:0x0b0d15,shoe:0xffffff,skin:0xe3e6ea,hat:curls,i:13});
{const h=new Build,k=mat(0x050507,{r:.25}),d=mat(0x08080b,{r:.12});for(const s of[-1,1])h.add(rb(.44,.34,.09,.05),k,s*.27,.74,.66,0,s*.2).add(rb(.34,.24,.1,.04),d,s*.27,.74,.675,0,s*.2).add(rb(.06,.07,.7,.02),k,s*.62,.78,.32);h.add(rb(.16,.08,.08,.02),k,0,.78,.69);h.add(new T.SphereGeometry(.235,18,14).nix(),mat(0x16060a,{r:.6}),0,.46,.68).add(new T.SphereGeometry(.21,20,16).nix(),mat(0xff1616,{r:.35}),0,.46,.74).to(Watcher.head);
const b=new Build,y=mat(0xf2b02c,{r:.5});b.add(cy(.3,.3,.06,28),y,-.6,1.12,.52,PI/2).add(cy(.235,.235,.08,28),mat(0x3f8cff,{r:.5}),-.6,1.12,.525,PI/2).add(bx(.27,.07,.05),y,-.6,1.04,.56);for(const q of[-1,0,1])b.add(cy(.0,.055,.16,4),y,-.6+q*.1,1.14,.56);b.to(Watcher.body);
const p=Watcher.ph=new T.Group;new Build().add(rb(.62,1.15,.1,.06),mat(0x14161e,{r:.3}),0,0,0).to(p);const cv=document.createElement('canvas');cv.width=300;cv.height=580;p.g=cv.getContext('2d');p.tex=new T.CanvasTexture(cv);p.tex.colorSpace=T.SRGBColorSpace;p.tex.anisotropy=8;const sc=new T.Mesh(new T.PlaneGeometry(.52,1.0),new T.MeshBasicMaterial({map:p.tex}));sc.material.color.setScalar(1.35);sc.position.z=.06;p.add(sc);p.visible=false;p.position.set(0,-1.95,.35);p.rotation.set(1.35,0,0);Watcher.rA.q.add(p)}
export const CIVS=[MaxH,MaxS,Mum,Dad,Lily,Rep1,Rep2,...Cams,Watcher];
// microphones and TV cameras
const mic=(o,c)=>{const g=new T.Group;new Build().add(cy(.12,.09,1),mat(0x15171c),0,0,0).add(sp(.24),mat(0x2a2d34,{r:.9}),0,.62,0).add(rb(.42,.36,.42,.05),mat(c),0,.28,0).to(g);g.position.set(0,-1.75,.35);g.rotation.x=1.9;o.rA.q.add(g)};mic(Rep1,0x2f6fe0);mic(Rep2,0xffc21a);
Cams.forEach(o=>{const g=new T.Group;new Build().add(rb(.9,1,1.7,.1),mat(0x1b1e25),0,0,0).add(cy(.36,.42,.7),mat(0x0a0b0e,{r:.2}),0,0,1.1,PI/2).add(cy(.3,.3,.06),mat(0x3a6fb0,{r:.05,m:.6}),0,0,1.46,PI/2).add(sp(.1),neon(0xff2020,2),.3,.4,.88).to(g);g.position.set(-.95,2.75,.75);o.body.add(g)});
// ---- static crowds: people merged by material, arms in three poses
const SK=[0xf2c49b,0xd9a071,0x9a6238,0xf6cda8,0xc98a5a,0x6e4428],SH=[0xe05a4a,0x3f7fd0,0x46a86a,0xf0b43c,0x8a5cd0,0xf2f2f2,0x2f3a52,0xd86a9a,0x3fb0b8,0x7a6a5a],HR=[0x2a1c14,0x6b3f1f,0xd8a040,0x111015,0x8a3a20,0xb8b8b8];
export function crowd(list,{seat=0,faces=['smile','flat','happy'],ph=4}={}){const g=new T.Group,P=[];for(let p=0;p<ph;p++){const o=new T.Group;g.add(o);const b=new Build,dn=new Build,op=new Build,cl_=new Build;
  list.forEach(([x,y,z,ry,sc=1],i)=>{if(i%ph!=p)return;const r=k=>hash(i*3.7+k+x),M=new T.Matrix4().compose(V(x,y-(seat?1.25*sc:0),z),new T.Quaternion().setFromEuler(new T.Euler(0,ry,0)),V(sc,sc,sc));[b,dn,op,cl_].forEach(q=>q.M=M);const s=mat(SH[Math.floor(r(1)*10)],{r:.8}),k=mat(SK[Math.floor(r(2)*6)],{r:.65}),h=mat(HR[Math.floor(r(3)*6)],{r:.8}),pa=mat(0x2a3040,{r:.85}),gl=r(4)>.55;
   b.add(rb(2,2,1),s,0,3,0).add(headGeo,k,0,4.6,0).add(new T.SphereGeometry(.7,14,8,0,PI*2,0,PI/2).nix(),h,0,4.82,-.03,0,0,0,[1,.74,1.03]).add(rb(1.02,.24,.3,.1),h,0,5.05,.46).add(faceGeo.nix(),faceMat(faces[Math.floor(r(5)*faces.length)],gl),0,4.6,0);if(gl)b.add(rb(1.34,1.5,.4,.18),h,0,4.35,-.5);else b.add(rb(1.28,.7,.45,.18),h,0,4.62,-.42);
   if(!seat)for(const q of[-1,1])b.add(rb(.97,2,.97),pa,q*.5,1,0);else b.add(rb(.95,.9,1.6),pa,-.5,1.95,.6).add(rb(.95,.9,1.6),pa,.5,1.95,.6);
   for(const q of[-1,1]){dn.add(rb(.92,1.9,.92),s,q*1.46,2.95,0).add(rb(.88,.4,.88,.1),k,q*1.46,1.9,0);op.add(rb(.9,1.8,.9),s,q*1.3,3.2,.85,-1.35,0,0).add(rb(.86,.45,.86,.1),k,q*1.15,3.45,1.85,-1.35);cl_.add(rb(.9,1.8,.9),s,q*.98,3.2,.8,-1.35,-q*.42,0).add(rb(.86,.45,.86,.1),k,q*.48,3.45,1.75,-1.35)}});
  b.to(o);const A=[dn,op,cl_].map(q=>{const z=new T.Group;q.to(z);o.add(z);return z});P.push({o,A})}
 g.clap=(t,on)=>P.forEach(({o,A},p)=>{const s=on?1+(Math.sin(t*22+p*1.9)>0?1:0):0;A.forEach((a,i)=>a.visible=i==s);o.position.y=on?Math.abs(Math.sin(t*7+p*1.4))*.16:Math.sin(t*1.7+p)*.02});g.clap(0,0);return g}
// ---- crawlers: hundreds of small monsters
const sk=mat(0x4a2a78,{r:.38}),sk2=mat(0x1d0f30,{r:.45}),ey=neon(0xb838ff,2.4),cw=mat(0xd9c8ff,{r:.3}),sl=mat(0x9a35ff,{r:.12,e:0x5a10b0,ei:.9});
const NC=420,CR=[0,1].map(p=>{const b=new Build;b.add(bx(1.5,.95,2.1),sk,0,1.05,-.2).add(bx(1.1,.5,1.5),sk2,0,1.7,-.3).add(bx(1.25,.8,1),sk,0,1.15,1.25,.15).add(bx(1.05,.3,.9),sk2,0,.62,1.35,.3).add(sp(.2,8,6),sl,.4,1.95,-.6).add(sp(.26,8,6),sl,-.35,1.9,.1).add(sp(.16,8,6),sl,.7,1.2,-.9);for(const s of[-1,1])b.add(sp(.2,8,6),ey,s*.33,1.35,1.76).add(sp(.1,8,6),ey,s*.52,1.6,1.6);for(let i=0;i<5;i++)b.add(cy(.09,.01,.36,4),cw,-.44+i*.22,.82,1.74);for(let i=0;i<3;i++)b.add(cy(.01,.16,.7,4),cw,0,2.2,.3-i*.7,-.6);
 for(const s of[-1,1])for(let k=0;k<3;k++){const f=((k+(s>0?1:0)+p)%2?1:-1)*.42,z=.8-k*.95;b.add(bx(1.25,.3,.32),sk2,s*1.2,1.25,z+f*.4,0,-s*f*.6,s*.45).add(bx(.26,1.6,.26),sk,s*1.85,.75,z+f,f*.4,0,s*.18).add(cy(.13,.01,.5,4),cw,s*2,-.02,z+f*1.2,f*.3)}
 const g=new T.Group;b.to(g);return g.children.map(m=>{const q=new T.InstancedMesh(m.geometry,m.material,NC);q.count=0;q.frustumCulled=false;q.castShadow=false;return q})});
export const SWARM=new T.Group;CR.flat().forEach(m=>SWARM.add(m));
const m4=new T.Matrix4,qa=new T.Quaternion,ax=V(0,0,0),ay=V(0,0,0),az=V(0,0,0),sv=V(1,1,1),pv=V(0,0,0),cn=[0,0];
export function crawl(p,up,f,s,step){const k=Math.floor(step)&1;if(cn[k]>=NC)return;ay.set(...up);az.set(...f);ax.crossVectors(ay,az).normalize();az.crossVectors(ax,ay);m4.makeBasis(ax,ay,az);qa.setFromRotationMatrix(m4);m4.compose(pv.set(...p),qa,sv.set(s,s,s));CR[k].forEach(m=>m.setMatrixAt(cn[k],m4));cn[k]++}
// a tube full of them: x within ±w, height h, front edge at zf, running towards +z
let DR=1;export const setDir=d=>{DR=d};
export function tube(t,zf,depth,n,w=4.6,h=9.2,sp_=1,seed=0){for(let i=0;i<n;i++){const q=i+seed*97,u=((i+hash(q+.3))/n)**.82,s=.78+.62*hash(q+5),z=zf-DR*(depth*u+Math.sin(t*2.2+q)*.8),k=hash(q+9),l=hash(q+2)*2-1,wv=Math.sin(t*3.1+q*2)*.45,st=t*9*sp_+q*3.3,yaw=Math.cos(t*3.1+q*2)*.3;
  if(k<.46)crawl([l*(w-.8)+wv,Math.abs(Math.sin(st*1.57))*.18+(hash(q+4)>.86?1.35*s:0),z],[0,1,0],[yaw,0,DR],s,st);else if(k<.66)crawl([-w,1.2+(l*.5+.5)*(h-2.4)+wv*.6,z],[1,0,0],[0,yaw,DR],s,st);else if(k<.86)crawl([w,1.2+(l*.5+.5)*(h-2.4)+wv*.6,z],[-1,0,0],[0,yaw,DR],s,st);else crawl([l*(w-.8)+wv,h,z],[0,-1,0],[yaw,0,DR],s,st)}}
// ---- slime strands
const NS=520,stG=new T.InstancedMesh(new T.SphereGeometry(1,9,7),mat(0x8d2df5,{r:.07,e:0x5010b0,ei:.8}),NS);stG.frustumCulled=false;stG.castShadow=true;export const STR=stG;let sn=0;
export function strand(a,b,r0,r1,t,seed=0,sway=.35,n=16){let p=null;for(let i=0;i<=n;i++){const u=i/n,w=Math.sin(u*PI)*sway,q=[mix(a[0],b[0],u)+Math.sin(t*2.6+seed+u*5)*w,mix(a[1],b[1],u),mix(a[2],b[2],u)+Math.cos(t*2.1+seed*2+u*4)*w];if(p&&sn<NS){az.set(q[0]-p[0],q[1]-p[1],q[2]-p[2]);const L=az.length();qa.setFromUnitVectors(ay.set(0,1,0),az.normalize());const r=mix(r0,r1,u)*(1+.28*Math.sin(u*17+seed*3-t*5));m4.compose(pv.set((q[0]+p[0])/2,(q[1]+p[1])/2,(q[2]+p[2])/2),qa,sv.set(r,L*.72,r));stG.setMatrixAt(sn++,m4)}p=q}}
export function blob(x,y,z,r,sx=1,sy=1,sz=1){if(sn>=NS)return;m4.compose(pv.set(x,y,z),qa.identity(),sv.set(r*sx,r*sy,r*sz));stG.setMatrixAt(sn++,m4)}
export function beginP(){cn[0]=cn[1]=0;sn=0}
export function endP(){CR.forEach((l,k)=>l.forEach(m=>{m.count=cn[k];m.visible=cn[k]>0;m.instanceMatrix.needsUpdate=true}));stG.count=sn;stG.visible=sn>0;stG.instanceMatrix.needsUpdate=true}
// ---- plasma gun, barrel along -y in the hand
export const Gun=new T.Group;{const w=mat(0xe9eef4,{r:.35}),d=mat(0x232833,{r:.4,m:.3}),c=neon(0x30d8f0,1.5);new Build().add(rb(.62,2.5,.8,.14),w,0,-.6,0).add(rb(.7,.8,.92,.12),d,0,.35,0).add(cy(.2,.26,1.1),d,0,-2.2,0).add(cy(.3,.3,.18),c,0,-2.0,0).add(cy(.3,.3,.18),c,0,-2.45,0).add(cy(.14,.14,.3),c,0,-2.75,0).add(rb(.1,1.5,.14,.04),c,.3,-.7,.12).add(rb(.1,1.5,.14,.04),c,-.3,-.7,.12).add(rb(.34,.4,.9,.08),d,0,.2,-.7).add(cy(.24,.24,.9),c,0,-.4,.52).to(Gun)}
export const muzzle=()=>{Gun.updateWorldMatrix(true,false);return Gun.localToWorld(V(0,-2.95,0)).toArray()};
export const M=makeMonster(),M2=makeMonster(),M3=makeMonster();
