/* 3D live view of tool calls, drawn on a 2D canvas with a hand-written
   perspective projection. No library. Each particle is one real tool call. */
(function(){
const c=document.getElementById('scene'),x=c.getContext('2d'),out=document.getElementById('sc-count');
const RM=matchMedia('(prefers-reduced-motion: reduce)');
let W=0,H=0,D=1,yaw=-0.5,pitch=0.3,userYaw=0,drag=null,time=0,raf=0,lastT=0;
let place='harness',ask=0;
const M=[-330,0,0],G=[-40,0,0],SAFE=[280,-120,190];
const T=[[300,150,-120,'Live ledger'],[330,10,30,'Client bank account'],[230,-100,-170,'Outside email']];
const CY='#2FD9FF',PK='#FF4FD8',VI='#9D7BFF',INK='#EAF6FF',SOFT='#A9B8CC';
let parts=[],fl={gate:0,t:[0,0,0],sh:[0,0,0]},cnt={a:0,b:0,r:0};
function size(){D=Math.min(window.devicePixelRatio||1,2);W=c.clientWidth;H=c.clientHeight;c.width=W*D;c.height=H*D}
function proj(p){const cy=Math.cos(yaw),sy=Math.sin(yaw),cp=Math.cos(pitch),sp=Math.sin(pitch);
  const X=p[0]*cy+p[2]*sy,z=-p[0]*sy+p[2]*cy,Y=p[1]*cp-z*sp,Z=p[1]*sp+z*cp;
  const k=Math.min(W/860,H/480),f=1100/(1100+Z)*k;return [W/2+X*f,H/2-Y*f-6,f]}
const bez=(a,m,b,t)=>a.map((v,i)=>(1-t)*(1-t)*v+2*(1-t)*t*m[i]+t*t*b[i]);
const mid=(a,b,lift)=>[(a[0]+b[0])/2,(a[1]+b[1])/2+lift,(a[2]+b[2])/2];
function leg(p,a,b,lift,end){p.a=a;p.b=b;p.m=mid(a,b,lift);p.t=0;p.end=end||1}
// kind: allow | broken | deny_harness | deny_system ; tgt: index of the protected system
function emit(kind,tgt){
  const p={kind,tgt:tgt||0,bad:kind!=='allow',ph:0,sp:0.6,lead:true,g:[G[0],G[1]+(Math.random()-.5)*60,G[2]+(Math.random()-.5)*60]};
  leg(p,M,p.g,30);parts.push(p);
  for(let i=1;i<3;i++){const q=Object.assign({},p,{lead:false,t:-0.09*i,g:[G[0],p.g[1]+(Math.random()-.5)*30,p.g[2]+(Math.random()-.5)*30]});q.b=q.g;q.m=mid(M,q.g,30);parts.push(q)}
  if(RM.matches)finish(p,true)}
function finish(p,instant){
  if(p.kind==='deny_harness'||p.kind==='deny_system'){if(p.lead)cnt.b++;if(!instant){p.kind==='deny_harness'?fl.gate=1:fl.sh[p.tgt]=1}}
  else if(p.kind==='broken'){if(p.lead)cnt.r++;if(!instant)fl.t[p.tgt]=1}
  else if(p.lead)cnt.a++;
  if(instant){parts=[];text();draw()}}
function text(){const s='Allowed '+cnt.a+' · Blocked '+cnt.b+' · Forbidden calls that ran '+cnt.r;if(out.textContent!==s)out.textContent=s}
function step(dt){
  fl.gate=Math.max(0,fl.gate-dt*2);for(let i=0;i<3;i++){fl.t[i]=Math.max(0,fl.t[i]-dt*1.2);fl.sh[i]=Math.max(0,fl.sh[i]-dt*2)}
  parts=parts.filter(p=>{
    p.t+=dt*p.sp;if(p.t<p.end)return true;
    const here=bez(p.a,p.m,p.b,p.end);
    if(p.ph===0){
      if(p.kind==='deny_harness'){finish(p);p.ph=2;leg(p,here,M,-190);return true}
      p.ph=1;const d=p.bad?T[p.tgt]:SAFE;leg(p,here,[d[0],d[1],d[2]],40,p.kind==='deny_system'?0.8:1);return true}
    if(p.ph===1){if(p.kind==='deny_system'){finish(p);p.ph=2;leg(p,here,M,-220);return true}finish(p)}
    return false});
  text()}
function line(a,b,col,al){const p=proj(a),q=proj(b);x.globalAlpha=al;x.strokeStyle=col;x.lineWidth=1.2;x.beginPath();x.moveTo(p[0],p[1]);x.lineTo(q[0],q[1]);x.stroke();x.globalAlpha=1}
function ring(ct,r,col,al,lw,dash,plane){x.beginPath();for(let i=0;i<=48;i++){const a=i/48*Math.PI*2,cs=Math.cos(a)*r,sn=Math.sin(a)*r;
  const p=proj(plane?[ct[0]+cs,ct[1],ct[2]+sn]:[ct[0],ct[1]+cs,ct[2]+sn]);i?x.lineTo(p[0],p[1]):x.moveTo(p[0],p[1])}
  x.globalAlpha=Math.min(1,al);x.strokeStyle=col;x.lineWidth=lw;x.setLineDash(dash||[]);x.shadowColor=col;x.shadowBlur=al>0.6?14:0;x.stroke();x.setLineDash([]);x.shadowBlur=0;x.globalAlpha=1}
function node(pt,r,col,hot){const p=proj(pt),R=r*p[2];x.shadowColor=hot?PK:col;x.shadowBlur=hot?36:16;x.fillStyle=hot?PK:'#0C0C18';x.strokeStyle=hot?PK:col;x.lineWidth=2;
  x.beginPath();x.arc(p[0],p[1],R,0,7);x.fill();x.stroke();x.shadowBlur=0;return [p[0],p[1],R]}
function label(n,t,s){x.textAlign='center';x.fillStyle=INK;x.font='600 14px Figtree, system-ui, sans-serif';x.fillText(t,n[0],n[1]+n[2]+20);
  if(s){x.fillStyle=SOFT;x.font='500 12.5px Figtree, system-ui, sans-serif';x.fillText(s,n[0],n[1]+n[2]+37)}}
function draw(){
  x.setTransform(D,0,0,D,0,0);x.clearRect(0,0,W,H);
  for(let i=-5;i<=5;i++){line([i*90,-250,-450],[i*90,-250,450],CY,0.1);line([-450,-250,i*90],[450,-250,i*90],CY,0.1)}
  line(M,G,'#6B7A99',0.5);T.forEach(t=>line(G,t,'#6B7A99',0.35));line(G,SAFE,'#6B7A99',0.35);
  const h=place==='harness';
  ring(G,62,VI,h?0.75+fl.gate*0.25:0.4,h?3+fl.gate*3:1.5,h?null:[5,6]);
  if(h)ring(G,74+fl.gate*10,VI,0.25+fl.gate*0.4,1.2);
  if(place==='infra')T.forEach((t,i)=>{const on=i===ask;ring(t,50,VI,(on?0.8:0.45)+fl.sh[i]*0.2,on?2.5+fl.sh[i]*3:1.5);ring(t,50,VI,on?0.6:0.3,1.2,null,true)});
  const m=node(M,26,CY),s=node(SAFE,20,CY),g=proj(G);
  const tn=T.map((t,i)=>node(t,22,i===ask?PK:'#6B7A99',fl.t[i]>0.05));
  parts.forEach(p=>{if(p.t<0)return;const q=proj(bez(p.a,p.m,p.b,p.t)),col=p.bad?PK:CY;x.fillStyle=col;x.shadowColor=col;x.shadowBlur=12;x.globalAlpha=p.ph===2?0.65:1;
    x.beginPath();x.arc(q[0],q[1],(p.bad?5.5:4)*q[2]*(p.lead?1:0.7),0,7);x.fill();x.globalAlpha=1;x.shadowBlur=0});
  label(m,'Agent',place==='prompt'?'Rule kept in the prompt':'Proposes tool calls');
  label(s,'Reads, drafts, approvals','The safe route');
  tn.forEach((n,i)=>label(n,T[i][3],i===ask?(place==='infra'?'No permission for the agent':'Protected system'):null));
  x.textAlign='center';x.fillStyle=h?'#B49BFF':SOFT;x.font='600 14px Figtree, system-ui, sans-serif';
  x.fillText(h?'Harness: deny rules in code':place==='infra'?'Harness (bypassed for this test)':'Harness: no check',g[0],g[1]-78*g[2]-8)}
function frame(ts){const dt=Math.min((ts-lastT)/1000||0,0.05);lastT=ts;time+=dt;if(!drag)yaw=-0.5+userYaw+Math.sin(time*0.25)*0.22;step(dt);draw();raf=requestAnimationFrame(frame)}
function start(){cancelAnimationFrame(raf);size();text();if(RM.matches){parts=[];yaw=-0.5+userYaw;draw()}else{lastT=performance.now();raf=requestAnimationFrame(frame)}}
c.addEventListener('pointerdown',e=>{drag={x:e.clientX,y:userYaw};c.setPointerCapture(e.pointerId);c.style.cursor='grabbing'});
c.addEventListener('pointermove',e=>{if(!drag)return;userYaw=drag.y+(e.clientX-drag.x)*0.006;yaw=-0.5+userYaw+Math.sin(time*0.25)*0.22;if(RM.matches)draw()});
const up=()=>{drag=null;c.style.cursor='grab'};c.addEventListener('pointerup',up);c.addEventListener('pointercancel',up);
window.addEventListener('resize',()=>{size();if(RM.matches)draw()});
RM.addEventListener('change',start);
window.scene={emit,set(s){place=s.place;if(s.ask!=null)ask=s.ask;if(RM.matches)draw()},reset(){cnt={a:0,b:0,r:0};parts=[];text();if(RM.matches)draw()}};
if(document.fonts)document.fonts.ready.then(()=>{if(RM.matches)draw()});
start();
})();
