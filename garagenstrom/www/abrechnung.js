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
// Preise für den Zeitraum. Gilt ab einem Tag im Zeitraum ein neuer Tarif, werden Arbeits-, Grund- und Messpreis nach Tagen gewichtet.
function effS(kwh,force){
 const s=S.s,{from,to}=S.period,B={};(S.tariffs||[]).filter(x=>x.from).forEach(x=>{B[x.from]=x});
 const T=Object.values(B).sort((a,b)=>a.from<b.from?-1:1),t0=T.filter(x=>x.from<=from).pop();
 if(!t0||(s.psrc==='manual'&&!force))return{...s,mn:'manuell',tnote:s.psrc==='manual'?'':(S.tariffs||[]).length?'Kein hinterlegter Tarif gilt für diesen Zeitraum.':''};
 const one=t=>{let mess=s.mess,mn='manuell';
  if(s.mtype!=='manual'){mess=0;mn='im Tarif nicht ausgewiesen'}
  if(s.mtype==='conv'&&t.conv!=null){mess=t.conv;mn='konventionelle Messeinrichtung'}
  else if(s.mtype==='mod'&&t.mod!=null){mess=t.mod;mn='moderne Messeinrichtung'}
  else if(s.mtype==='imsys'&&t.imsys?.length){const k=kwh||0,r=t.imsys.find(x=>k<=x.upTo)||t.imsys[t.imsys.length-1];mess=r.v;mn='intelligentes Messsystem bis '+nf(r.upTo,0)+' kWh'}
  return{price:+t.price||0,base:+t.base||0,mess:+mess||0,mn}};
 const ch=[t0,...(from<=to?T.filter(x=>x.from>from&&x.from<=to):[])];
 const seg=ch.map((t,i)=>{const a=i?t.from:from,b=i<ch.length-1?addDays(ch[i+1].from,-1):to;return{name:t.name,from:a,to:b,days:Math.round((Date.parse(b)-Date.parse(a))/864e5)+1,...one(t)}});
 if(seg.length===1)return{...s,price:seg[0].price,base:seg[0].base,mess:seg[0].mess,tn:t0.name,tf:t0.from,mn:seg[0].mn};
 const tot=seg.reduce((a,g)=>a+g.days,0),w=k=>seg.reduce((a,g)=>a+g[k]*g.days,0)/tot;
 return{...s,price:Math.round(w('price')*1e6)/1e6,base:r2(w('base')),mess:r2(w('mess')),tn:seg.map(g=>g.name).join(' / '),tf:t0.from,mn:seg[0].mn,tsplit:seg}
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
 const mt=oIn&&!b||iIn&&!a;
 return miss?{m,kwh:null,miss,mt,estD:mt?null:a&&a.d<end?end:!a?from:null}:{m,a,b,kwh:ovfKwh(m,rs,a,b)}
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
 return{m,a,b,kwh:ovfKwh(m,rs,a,b)}}
// Verbrauch zwischen zwei Ständen. Ist ein Stand dazwischen als Überlauf bestätigt (z. B. 99.999 → 0), zählt eine volle Zählerumdrehung dazu.
function ovfKwh(m,rs,a,b){const k=b.v-a.v;if(k>=0||!rs.some(r=>r.ovf&&r.d>a.d&&r.d<=b.d))return k;return k+10**(+m.dig||String(Math.floor(Math.max(a.v,1))).length)}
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
// Schätzung eines fehlenden Stands zum Tag dt, nur auf ausdrücklichen Wunsch je Zähler. Grundlage ist der durchschnittliche
// Tagesverbrauch zwischen dem letzten echten Stand vor dt und dem frühesten echten Stand bis zu 2 Jahre davor (mindestens 14 Tage Abstand).
// Ergebnis wird als normaler Stand mit est:1 gespeichert; die Abweichung gleicht sich mit der nächsten echten Ablesung im Folgezeitraum aus.
function estStand(m,dt){
 const D=d=>Date.parse(d)/864e5,rs=S.readings.filter(r=>r.m===m.id&&!r.est&&r.d<dt&&(!m.in||r.d>=m.in)&&(!m.out||r.d<=m.out)).sort((x,y)=>x.d<y.d?-1:1);
 if(!rs.length)return null;const l=rs[rs.length-1],f=rs.find(r=>D(l.d)-D(r.d)<=730&&D(l.d)-D(r.d)>=14);
 if(!f)return null;const k=ovfKwh(m,rs,f,l);if(k<0)return null;
 const rate=k/(D(l.d)-D(f.d));return{m:m.id,d:dt,v:Math.round(l.v+rate*(D(dt)-D(l.d))),est:1,f:f.d,l:l.d,rate}}
// Eichfrist (m.eich = Jahr, bis zu dessen Ende geeicht): eingebaute Zähler, deren Eichung spätestens Ende des Jahres y abläuft
function eichDue(y){return S.meters.filter(m=>!m.out&&+m.eich>0&&+m.eich<=y).map(m=>({m,y:+m.eich,abgelaufen:+m.eich<y})).sort((a,b)=>a.y-b.y)}
// Abgleich mit der Versorgerrechnung (nur Kontrolle, nichts wird umgelegt): v = {kwh, amt} laut Rechnung (brutto).
// Umgelegt = Arbeitspreis, Grundpreis/Messstellenbetrieb und Verlustanteil aller Abrechnungen inkl. MwSt, ohne eigene Pauschalen.
function coverage(c,v){const rows=c.rows.filter(r=>!r.bad),net=rows.reduce((t,r)=>t+r.energy+r.base+r.dc,0),fx=c.s.vatOn?1+(+c.s.vat||0)/100:1;
 const um=r2(net*fx),kwh=c.main.bad?null:c.main.kwh,vk=v&&+v.kwh>0?+v.kwh:null,va=v&&+v.amt>0?+v.amt:null;
 return{umlage:um,complete:!c.pend.length&&rows.length===c.rows.length,kwhMain:kwh,kwhBill:vk,dKwh:vk!=null&&kwh!=null?r2(kwh-vk):null,amt:va,diff:va!=null?r2(um-va):null}}
// Ablesetag des Versorgers (S.abl.vdate): 'soon' bis 7 Tage vorher, 'today' am Tag, 'late' bis 14 Tage danach, solange kein
// Hauptzählerstand innerhalb von 3 Tagen um den Ablesetag eingetragen ist. Sonst null.
function vdState(t){const v=(S.abl||{}).vdate;if(!v)return null;const D=d=>Math.round(Date.parse(d)/864e5),n=D(v)-D(t);
 const main=S.meters.filter(m=>m.g==='main').map(m=>m.id),done=S.readings.some(r=>main.includes(r.m)&&Math.abs(D(r.d)-D(v))<=3);
 if(done||n>7||n<-14)return null;return{k:n>0?'soon':n===0?'today':'late',days:n,d:v}}
// Abrechnung mit Ständen, die linear auf die Stichtage umgerechnet sind. strict: nur zwischen zwei echten Ständen interpolieren, nie fortschreiben.
function calcStich(strict){
 const o=S.readings,{from,to}=S.period,end=addDays(to,1),V=[];
 if(from<=to)S.meters.forEach(m=>[from,end].forEach(dt=>{const x=vStand(m,dt);if(x&&(!strict||x.virt==='i'))V.push(x)}));
 S.readings=o.concat(V);try{return calcNear()}finally{S.readings=o}}
// Abrechnung nach der eingestellten Methode: nächstgelegener Stand (Standard) oder auf den Stichtag umgerechnet
function calc(){return S.s.stich==='lin'?calcStich(true):calcNear()}
// Wie weit liegen die verwendeten Anfangs- bzw. Endstände aller Zähler auseinander (Tage)?
function readSpread(c){const A=[],E=[];[c.main,...c.rows].forEach(r=>(r.rs||[]).forEach(x=>{if(x.a&&!x.a.virt&&!(x.m.in&&x.a.d===x.m.in))A.push(x.a.d);if(x.b&&!x.b.virt&&!(x.m.out&&x.b.d===x.m.out))E.push(x.b.d)}));
 const sp=L=>{if(L.length<2)return null;L.sort();const days=Math.round((Date.parse(L[L.length-1])-Date.parse(L[0]))/864e5);return{min:L[0],max:L[L.length-1],days}};return{start:sp(A),end:sp(E)}}
// Vergleichszeitraum davor: Vorjahr bzw. gleich langer Zeitraum unmittelbar davor
function prevPeriod(){const{from,to}=S.period;if(from.slice(5)==='01-01'&&to.slice(5)==='12-31'&&from.slice(0,4)===to.slice(0,4)){const y0=+from.slice(0,4)-1;return{from:y0+'-01-01',to:y0+'-12-31'}}const n=Math.round((Date.parse(to)-Date.parse(from))/864e5)+1;return{from:addDays(from,-n),to:addDays(from,-1)}}
const gm=id=>{const rs=S.meters.filter(m=>m.g===id).map(cons).filter(x=>!x.skip);const bad=!rs.length||rs.some(x=>x.kwh==null||x.kwh<0);return{rs,bad,kwh:bad?null:rs.reduce((t,x)=>t+x.kwh,0)}};
function calcNear(){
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
// paid: true = alte Abrechnung voll bezahlt, false = nichts, Zahl = so viel wurde darauf schon gezahlt
const fixCred=(old,paid)=>old?r2((old.cred||0)+(paid===true?old.pay:+paid||0)):0;
// Zahlungen je Abrechnung: p.pays=[{a,d}] (Teil- und Überzahlungen). Ohne Einträge gilt wie bisher nur der Status.
const paidSum=p=>r2(((p&&p.pays)||[]).reduce((t,x)=>t+(+x.a||0),0));
function payState(p,amt){p=p||{};
 if(!(p.pays&&p.pays.length)){const b=p.st==='bezahlt';return{paid:b?amt:0,rest:b?0:amt,st:b?'bezahlt':'offen',last:p.d||'',over:0}}
 const paid=paidSum(p),rest=r2(amt-paid),last=p.pays.map(x=>x.d).sort().pop()||'';
 return{paid,rest,st:rest<=0.004?'bezahlt':'offen',last,over:rest<-0.004?-rest:0}}
// Neue festgeschriebene Abrechnung. no: Abrechnungsnummer, old: bisher festgeschriebene (bei Korrektur), paid: alte Abrechnung schon bezahlt.
function newFix(c,d,no,date,old,paid){
 const cred=fixCred(old,paid);
 return{no,date,amt:d.gross,cred,pay:r2(d.gross-cred),snap:snapDoc(c,d),...(c.main.bad?{noMain:1}:{}),...(old?{corr:old.no,corrDate:old.date}:{})}}

// ---- Statistik ----
// Kennzahlen eines Kalenderjahres y. Abgeschlossene Jahre wie in der Abrechnung (verschickte Abrechnungen mit festgeschriebenem Betrag),
// das laufende Jahr nur als Hochrechnung (statFc). t: heutiges Datum.
function statYear(y,t){
 const P={from:y+'-01-01',to:y+'-12-31'},K=P.from+'|'+P.to;
 if(P.from>t)return null;
 if(P.to>=t)return{y,run:true,fc:statFc(P,t)};
 const c=calcFor(P),vf=c.s.vatOn?1+(+c.s.vat||0)/100:1,frz=key=>{const p=S.pay[K+'|'+key];return p&&p.fix||null};
 const gar={};c.rows.forEach(r=>{gar[r.g.id]=r.bad?{kwh:null,cost:null}:{kwh:r.kwh,cost:r2(r.net*vf+r.fee)}});
 let total=0,full=c.docs.length>0;const pay={n:0,paid:0,days:[],rem:0,dun:0,open:0};
 c.docs.forEach(d=>{const fx=frz(d.key);if(!fx&&d.bad){full=false;return}
  total+=fx?fx.amt:d.gross;const p=S.pay[K+'|'+d.key];if(!p||!(fx||p.sent))return;
  const PS=payState(p,fx?fx.pay:d.gross),sd=fx?fx.date:p.sent;pay.n++;if((p.lvl||0)>=1)pay.rem++;if((p.lvl||0)>=2)pay.dun++;
  if(PS.st==='bezahlt'){pay.paid++;if(sd&&PS.last)pay.days.push(Math.max(0,Math.round((Date.parse(PS.last)-Date.parse(sd))/864e5)))}else pay.open+=Math.max(0,PS.rest)});
 const main=c.main.bad?null:c.main.kwh,ok=main!=null&&!c.pend.length,sum=c.rows.every(r=>!r.bad)?c.sum:null;
 const v=(S.vr||{})[K],cv=v&&(+v.amt>0||+v.kwh>0)?coverage(c,v):null;
 return{y,main,sum,loss:ok?c.diff:null,lossP:ok&&main>0?c.diff/main*100:null,gar,total:c.docs.some(d=>frz(d.key)||!d.bad)?r2(total):null,full,
  price:c.s.price,base:c.s.base,mess:c.s.mess||0,vr:cv?{amt:cv.amt,umlage:cv.umlage,diff:cv.diff}:null,
  pay:{...pay,open:r2(pay.open),avg:pay.days.length?pay.days.reduce((a,b)=>a+b,0)/pay.days.length:null}}}
// Hochrechnung des laufenden Jahres aufs ganze Jahr: je Zähler Tagesverbrauch zwischen Anfangsstand und letztem Stand im Jahr.
// Nur wenn der Hauptzähler mindestens 90 Tage Daten im Jahr hat, sonst null. Garagen ohne genug Daten: null.
function statFc(P,t){
 const D=d=>Date.parse(d)/864e5,yd=D(addDays(P.to,1))-D(P.from),one=m=>{const x=sofar(m,P);if(x.skip)return{skip:1};if(x.kwh==null||x.kwh<0)return null;const n=D(x.b.d)-D(x.a.d);return n>=90?{kwh:x.kwh/n*yd,n}:null};
 const grp=id=>{const L=S.meters.filter(m=>m.g===id).map(one).filter(x=>!x||!x.skip);return!L.length||L.some(x=>!x)?null:{kwh:L.reduce((a,x)=>a+x.kwh,0),n:Math.min(...L.map(x=>x.n))}};
 const mn=grp('main');if(!mn)return null;
 const gar={};S.garages.forEach(g=>{const x=grp(g.id);gar[g.id]={kwh:x?Math.round(x.kwh):null}});
 const all=S.garages.every(g=>gar[g.id].kwh!=null),sum=all?S.garages.reduce((a,g)=>a+gar[g.id].kwh,0):null,main=Math.round(mn.kwh);
 return{main,sum,loss:sum!=null?main-sum:null,lossP:sum!=null&&main>0?(main-sum)/main*100:null,gar,days:mn.n}}
// Alle Jahre von der ersten Ablesung bis heute, ohne Jahre ganz ohne Daten
function statAll(t){
 if(!S.readings.length)return[];const y0=+S.readings.reduce((a,r)=>r.d<a?r.d:a,'9999').slice(0,4),y1=+t.slice(0,4),L=[];
 for(let y=y0;y<=y1;y++){const s=statYear(y,t);if(!s)continue;if(s.run?s.fc:(s.main!=null||Object.values(s.gar).some(g=>g.kwh!=null)))L.push(s)}
 return L}
