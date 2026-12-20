// Garagenstrom – Rechenlogik der Abrechnung.
// Wird im Browser vor dem Hauptskript geladen und von den Tests (tests/) direkt ausgeführt.
// Alle Funktionen lesen den App-Zustand aus der globalen Variablen S.
const nf=(n,d=2)=>new Intl.NumberFormat('de-DE',{minimumFractionDigits:d,maximumFractionDigits:d}).format(n);
const eur=n=>nf(n)+' €';
const r2=n=>Math.round((n+Number.EPSILON)*100)/100;
const fd=d=>d?d.split('-').reverse().join('.'):'';
const today=()=>{const d=new Date();return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
const rd=(m,d)=>{let b=null;for(const r of S.readings)if(r.m===m&&r.d<=d&&(!b||r.d>b.d))b=r;return b};
const last=m=>{let b=null;for(const r of S.readings)if(r.m===m&&(!b||r.d>b.d))b=r;return b};
const pn=id=>S.people.find(p=>p.id===id);
const gg=id=>S.garages.find(g=>g.id===id);
const mAt=(m,d)=>(!m.in||d>=m.in)&&(!m.out||d<=m.out);
const addDays=(iso,n)=>new Date(Date.parse(iso)+n*864e5).toISOString().slice(0,10);
const MON={januar:1,februar:2,märz:3,maerz:3,april:4,mai:5,juni:6,juli:7,august:8,september:9,oktober:10,november:11,dezember:12};
const num=s=>parseFloat(String(s).replace(/\./g,'').replace(',','.'));
const dt=m=>m?m[3]+'-'+String(MON[m[2].toLowerCase()]||1).padStart(2,'0')+'-'+m[1].padStart(2,'0'):'';
function parseTariff(lines){
 const t=lines.map(l=>l.replace(/([\d,.])\s+(?=[\d,.])/g,'$1').replace(/Euro\/\s*Jahr/g,'Euro/Jahr')).join('\n');
 const g=(re)=>{const m=t.match(re);return m?m[1]:null};
 const price=g(/Arbeitspreis\s*:?\s*([\d.,]+)\s*Cent\/kWh/),base=g(/Grundpreis\s*:?\s*([\d.,]+)\s*Euro\/Jahr/);
 if(!price||!base)throw new Error('Arbeitspreis oder Grundpreis nicht gefunden');
 const D=/(\d{1,2})\.\s*([A-Za-zäöüÄÖÜ]+)\s*(\d{4})/.source;
 const c=g(/Konventionelle Messeinrichtung\s*([\d.,]+)\s*Euro/),m=g(/Moderne Messeinrichtung\s*([\d.,]+)\s*Euro/);
 return{id:Math.random().toString(36).slice(2,9),name:(g(/Produktblatt\s*\n(.+)/)||'Stromtarif').trim(),
  from:dt(t.match(new RegExp('gültig ab\\s*'+D))),until:dt(t.match(new RegExp('Preisgarantie bis(?: zum)?\\s*'+D))),
  price:num(price)/100,base:num(base),conv:c?num(c):null,mod:m?num(m):null,
  imsys:[...t.matchAll(/bis\s*([\d.]+)\s*kWh\s*([\d.,]+)\s*Euro/g)].map(x=>({upTo:num(x[1]),v:num(x[2])}))}
}
function effS(kwh,force){
 const s=S.s,to=S.period.from,T=(S.tariffs||[]).filter(x=>x.from&&x.from<=to).sort((a,b)=>a.from<b.from?1:-1),t=T[0];
 if(!t||(s.psrc==='manual'&&!force))return{...s,mn:'manuell',tnote:s.psrc==='manual'?'':(S.tariffs||[]).length?'Kein hinterlegter Tarif gilt für diesen Zeitraum.':''};
 let mess=s.mess,mn='manuell';
 if(s.mtype!=='manual'){mess=0;mn='im Tarif nicht ausgewiesen'}
 if(s.mtype==='conv'&&t.conv!=null){mess=t.conv;mn='konventionelle Messeinrichtung'}
 else if(s.mtype==='mod'&&t.mod!=null){mess=t.mod;mn='moderne Messeinrichtung'}
 else if(s.mtype==='imsys'&&t.imsys?.length){const k=kwh||0,r=t.imsys.find(x=>k<=x.upTo)||t.imsys[t.imsys.length-1];mess=r.v;mn='intelligentes Messsystem bis '+nf(r.upTo,0)+' kWh'}
 return{...s,price:t.price,base:t.base,mess,tn:t.name,tf:t.from,mn}
}
function cons(m){
 const{from,to}=S.period,end=addDays(to,1),len=(Date.parse(end)-Date.parse(from))/864e5,W=Math.min(60,Math.floor(len/2));
 if(m.out&&m.out<=from||m.in&&m.in>to)return{skip:1};
 const rs=S.readings.filter(r=>r.m===m.id&&(!m.in||r.d>=m.in)&&(!m.out||r.d<=m.out));
 const near=dt=>{let b=null,bd=1e9;const z=Date.parse(dt);for(const r of rs){const x=Math.abs(Date.parse(r.d)-z)/864e5;if(x<bd||(x===bd&&r.d<b.d)){b=r;bd=x}}return bd<=W?b:null};
 const at=dt=>rs.find(r=>r.d===dt);
 const oIn=m.out&&m.out>from&&m.out<=to,iIn=m.in&&m.in>from&&m.in<=to;
 const a=iIn?at(m.in):near(from),b=oIn?at(m.out):near(end);
 const miss=oIn&&!b?'Ausbaustand':iIn&&!a?'Einbaustand':!a?'Anfangsstand um den '+fd(from):!b?'Endstand um den '+fd(to):a===b||a.d>=b.d?'Zweiter Zählerstand im Zeitraum':'';
 return miss?{m,kwh:null,miss,mt:oIn&&!b||iIn&&!a}:{m,a,b,kwh:b.v-a.v}
}
function sofar(m,P){
 const{from,to}=P&&P.from?P:S.period,end=addDays(to,1),len=(Date.parse(end)-Date.parse(from))/864e5,W=Math.min(60,Math.floor(len/2));
 if(m.out&&m.out<=from||m.in&&m.in>to)return{skip:1};
 const rs=S.readings.filter(r=>r.m===m.id&&(!m.in||r.d>=m.in)&&(!m.out||r.d<=m.out)).sort((x,y)=>x.d<y.d?-1:1);
 const near=dt=>{let b=null,bd=1e9;const z=Date.parse(dt);for(const r of rs){const x=Math.abs(Date.parse(r.d)-z)/864e5;if(x<bd){b=r;bd=x}}return bd<=W?b:null},at=dt=>rs.find(r=>r.d===dt);
 const iIn=m.in&&m.in>from&&m.in<=to,oIn=m.out&&m.out>from&&m.out<=to,a=iIn?at(m.in):near(from);
 if(!a)return{m,miss:'Anfangsstand'};
 let b=oIn?at(m.out):near(end);if(!b||b.d<=a.d)b=rs.filter(r=>r.d>a.d&&r.d<=end).pop();
 if(!b)return{m,a,miss:'neuer Stand'};
 return{m,a,b,kwh:b.v-a.v}}
function vStand(m,dt){
 if(m.in&&dt<m.in||m.out&&dt>m.out)return null;
 const rs=S.readings.filter(r=>r.m===m.id&&(!m.in||r.d>=m.in)&&(!m.out||r.d<=m.out)).sort((x,y)=>x.d<y.d?-1:1);
 if(rs.some(r=>r.d===dt))return null;
 const D=d=>Date.parse(d)/864e5,lo=rs.filter(r=>r.d<dt),hi=rs.filter(r=>r.d>dt);let p,q,k;
 if(lo.length&&hi.length){p=lo[lo.length-1];q=hi[0];k='i'}
 else if(lo.length>=2){p=lo[lo.length-2];q=lo[lo.length-1];k='x'}
 else if(hi.length>=2){p=hi[0];q=hi[1];k='x'}
 else return null;
 return{m:m.id,d:dt,v:Math.round((p.v+(q.v-p.v)*(D(dt)-D(p.d))/(D(q.d)-D(p.d)))*100)/100,virt:k,p:p.d,q:q.d}}
function calcStich(){
 const o=S.readings,{from,to}=S.period,end=addDays(to,1),V=[];
 if(from<=to)S.meters.forEach(m=>[from,end].forEach(dt=>{const x=vStand(m,dt);if(x)V.push(x)}));
 S.readings=o.concat(V);try{return calc()}finally{S.readings=o}}
const gm=id=>{const rs=S.meters.filter(m=>m.g===id).map(cons).filter(x=>!x.skip);const bad=!rs.length||rs.some(x=>x.kwh==null||x.kwh<0);return{rs,bad,kwh:bad?null:rs.reduce((t,x)=>t+x.kwh,0)}};
function calc(){
 const n=S.garages.length,main=gm('main'),s0=effS(main.kwh),pc=s0.group==='contact',inc=s0.vatOn&&s0.vatMode==='incl',fx=1+(+s0.vat||0)/100;
 const s=inc?{...s0,price:Math.round(s0.price*fx*1e4)/1e4,base:r2(s0.base*fx),mess:r2((s0.mess||0)*fx),fees:s0.fees.map(f=>f.vat?{...f,a:r2(f.a*fx)}:f),vatOn:false,incl:true}:{...s0,vatTax:s0.vatOn};
 const days=Math.round((Date.parse(S.period.to)-Date.parse(S.period.from))/864e5)+1,pf=S.pmode==='custom'?Math.max(0,Math.min(1,days/365)):1,badP=!(S.period.from<=S.period.to);
 const rows=S.garages.map(g=>badP?{g,p:pn(g.pid),rs:[],bad:true,kwh:null}:{g,p:pn(g.pid),...gm(g.id)});
 const ok=rows.filter(r=>!r.bad),sum=ok.reduce((t,r)=>t+r.kwh,0);
 const diff=main.bad?0:main.kwh-sum,pend=main.bad?[]:rows.filter(r=>r.bad).map(r=>r.g.no),eq=s.diff==='equal'||!sum;
 rows.forEach(r=>{
  if(r.bad)return;
  r.energy=r2(r.kwh*s.price);
  r.base=n?r2((s.base+(s.mess||0))/n*pf):0;
  r.dk=eq?(ok.length?diff/ok.length:0):diff*r.kwh/sum;
  r.dc=r2(r.dk*s.price);
  r.fees=s.fees.filter(f=>!(pc&&f.per==='contact')).map(f=>({n:f.n,a:+f.a||0,vat:!!f.vat}));
  r.net=r2(r.energy+r.base+r.dc+r.fees.reduce((t,f)=>t+(f.vat?f.a:0),0));r.fee=r2(r.fees.reduce((t,f)=>t+(f.vat?0:f.a),0));
 });
 const dfees=pc?s.fees.filter(f=>f.per==='contact').map(f=>({n:f.n,a:+f.a||0,vat:!!f.vat})):[],docs=[],map={};
 rows.forEach(r=>{const key=pc&&r.g.pid?'p:'+r.g.pid:r.g.id;let d=map[key];if(!d){d=map[key]={key,p:r.p,rows:[]};docs.push(d)}d.rows.push(r)});
 docs.forEach(d=>{
  d.bad=d.rows.some(r=>r.bad);d.wait=!d.bad&&pend.length?pend:null;if(d.bad||d.wait){d.bad=true;return}
  d.dfees=dfees;d.kwh=d.rows.reduce((t,r)=>t+r.kwh,0);
  d.net=r2(d.rows.reduce((t,r)=>t+r.net,0)+dfees.reduce((t,f)=>t+(f.vat?f.a:0),0));
  d.fee=r2(d.rows.reduce((t,r)=>t+r.fee,0)+dfees.reduce((t,f)=>t+(f.vat?0:f.a),0));
  d.vat=s.vatOn?r2(d.net*s.vat/100):0;d.gross=r2(d.net+d.vat+d.fee)});
 return{main,rows,docs,sum,diff,n,s,pf,days,pend,badP}
}
function calcFor(P){const o=S.period;S.period=P;try{return calc()}finally{S.period=o}}

// ---- Festschreiben verschickter Abrechnungen ----
// Kopie von Abrechnung und Rechengrundlage zum Zeitpunkt des Versands. Spätere Änderungen an Ständen oder Tarif ändern sie nicht.
function snapDoc(c,d){return JSON.parse(JSON.stringify({c:{s:c.s,main:{bad:c.main.bad,kwh:c.main.kwh},sum:c.sum,diff:c.diff,n:c.n,pf:c.pf,days:c.days},d}))}
// Bereits gezahlter Betrag, der auf eine Korrekturabrechnung angerechnet wird: alles, was bis zur alten Abrechnung gezahlt wurde.
const fixCred=(old,paid)=>old?r2((old.cred||0)+(paid?old.pay:0)):0;
// Neue festgeschriebene Abrechnung. no: Abrechnungsnummer, old: bisher festgeschriebene (bei Korrektur), paid: alte Abrechnung schon bezahlt.
function newFix(c,d,no,date,old,paid){
 const cred=fixCred(old,paid);
 return{no,date,amt:d.gross,cred,pay:r2(d.gross-cred),snap:snapDoc(c,d),...(c.main.bad?{noMain:1}:{}),...(old?{corr:old.no,corrDate:old.date}:{})}}
