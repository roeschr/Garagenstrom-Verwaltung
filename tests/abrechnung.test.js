// Tests der Abrechnungslogik (garagenstrom/www/abrechnung.js). Start: node --test tests/
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const SRC = fs.readFileSync(path.join(__dirname, '..', 'garagenstrom', 'www', 'abrechnung.js'), 'utf8');

// Lädt die Rechenlogik in eine eigene Umgebung mit dem App-Zustand S.
function app(S) {
  const ctx = vm.createContext({ S, Intl, Date, Math, Number, String, JSON, RegExp, Error });
  vm.runInContext(SRC, ctx);
  const f = n => vm.runInContext(n, ctx);
  return { S, readSpread: f('readSpread'), prevPeriod: f('prevPeriod'), estStand: f('estStand'), eichDue: f('eichDue'), vdState: f('vdState'), payState: f('payState'), paidSum: f('paidSum'), fixCred: f('fixCred'), coverage: f('coverage'), newFix: f('newFix'), calc: f('calc'), calcFor: f('calcFor'), calcStich: f('calcStich'), cons: f('cons'), effS: f('effS'), parseTariff: f('parseTariff'), r2: f('r2'), statYear: f('statYear'), statAll: f('statAll'), statFc: f('statFc') };
}

// Einstellungen wie in der App, aber ohne Pauschalen und ohne MwSt, damit die Erwartungen leicht nachzurechnen sind.
function settings(o = {}) {
  return { price: 0.30, base: 120, mess: 0, mtype: 'manual', fees: [], diff: 'consumption', vatOn: false, vat: 19, vatMode: 'incl', group: 'garage', ...o };
}

// Zwei Garagen, Hauptzähler und je ein Garagenzähler; readings: {meterId: [[datum, stand], ...]}
function state(readings, o = {}) {
  const S = {
    s: settings(o.s),
    people: [{ id: 'p1', fn: 'Anna', ln: 'A' }, { id: 'p2', fn: 'Ben', ln: 'B' }],
    garages: [{ id: 'g1', no: 'G001', pid: 'p1' }, { id: 'g2', no: 'G002', pid: 'p2' }],
    meters: [{ id: 'main', g: 'main', nr: 'H1' }, { id: 'm1', no: 'Z001', g: 'g1', nr: '111' }, { id: 'm2', no: 'Z002', g: 'g2', nr: '222' }],
    readings: [],
    tariffs: [],
    period: { from: '2025-01-01', to: '2025-12-31' },
    pmode: 'year',
    pay: {},
    ...o.S,
  };
  for (const [m, rs] of Object.entries(readings)) for (const [d, v] of rs) S.readings.push({ m, d, v });
  return S;
}

const YEAR = {
  main: [['2025-01-01', 1000], ['2026-01-01', 1500]],
  m1: [['2025-01-01', 100], ['2026-01-01', 300]],
  m2: [['2025-01-01', 500], ['2026-01-01', 750]],
};
const doc = (c, gid) => c.docs.find(d => d.rows.some(r => r.g.id === gid));

test('Jahresabrechnung: Verbrauch, Grundpreis und Verluste nach Verbrauch', () => {
  const c = app(state(YEAR)).calc();
  assert.equal(c.main.kwh, 500);
  assert.equal(c.sum, 450);
  assert.equal(c.diff, 50);
  const a = doc(c, 'g1'), b = doc(c, 'g2');
  assert.equal(a.kwh, 200);
  assert.equal(b.kwh, 250);
  // Garage 1: 200 kWh × 0,30 = 60,00; Grundpreis 120/2 = 60,00; Verlust 50 × 200/450 = 22,22 kWh × 0,30 = 6,67
  assert.equal(a.rows[0].energy, 60);
  assert.equal(a.rows[0].base, 60);
  assert.equal(a.rows[0].dc, 6.67);
  assert.equal(a.gross, 126.67);
  // Garage 2: 75,00 + 60,00 + 27,78 kWh × 0,30 = 8,33
  assert.equal(b.gross, 143.33);
  // Zusammen genau die Kosten des Hauptzählers: 500 × 0,30 + 120
  assert.equal(app(state(YEAR)).r2(a.gross + b.gross), 270);
});

test('Verluste gleichmäßig verteilt', () => {
  const c = app(state(YEAR, { s: { diff: 'equal' } })).calc();
  assert.equal(doc(c, 'g1').rows[0].dk, 25);
  assert.equal(doc(c, 'g2').rows[0].dk, 25);
});

test('Garagenzähler zeigen mehr als der Hauptzähler: Gutschrift', () => {
  const r = { ...YEAR, main: [['2025-01-01', 1000], ['2026-01-01', 1440]] };
  const c = app(state(r)).calc();
  assert.equal(c.diff, -10);
  assert.ok(doc(c, 'g1').rows[0].dc < 0);
});

test('Stand bis 60 Tage neben dem Stichtag zählt, weiter weg nicht', () => {
  const near = { ...YEAR, m1: [['2025-01-01', 100], ['2026-01-10', 300]] };
  assert.equal(doc(app(state(near)).calc(), 'g1').kwh, 200);
  const far = { ...YEAR, m1: [['2025-01-01', 100], ['2026-03-15', 300]] };
  const c = app(state(far)).calc();
  assert.ok(doc(c, 'g1').bad);
  assert.match(c.rows.find(r => r.g.id === 'g1').rs[0].miss, /Endstand/);
});

test('Fehlender Garagenstand hält alle Abrechnungen zurück', () => {
  const r = { ...YEAR, m2: [['2025-01-01', 500]] };
  const c = app(state(r)).calc();
  assert.deepEqual(c.pend, ['G002']);
  assert.ok(doc(c, 'g1').bad, 'Garage 1 wartet, weil die Verluste von allen Zählern abhängen');
});

test('Fehlender Hauptzählerstand: Abrechnung ohne Verlustanteil', () => {
  const r = { ...YEAR, main: [['2025-01-01', 1000]] };
  const c = app(state(r)).calc();
  assert.ok(c.main.bad);
  assert.equal(c.diff, 0);
  assert.equal(doc(c, 'g1').gross, 120); // 60 Strom + 60 Grundpreis
});

test('Zählerwechsel im Jahr: alter und neuer Zähler werden addiert', () => {
  const S = state({ ...YEAR, m1: [['2025-01-01', 100], ['2025-06-30', 180]], m3: [['2025-06-30', 0], ['2026-01-01', 120]] });
  S.meters.find(m => m.id === 'm1').out = '2025-06-30';
  S.meters.push({ id: 'm3', no: 'Z003', g: 'g1', nr: '333', in: '2025-06-30' });
  const c = app(S).calc();
  assert.equal(doc(c, 'g1').kwh, 200); // 80 alt + 120 neu
  assert.equal(c.diff, 50);
});

test('Zählerwechsel ohne Ausbaustand wird gemeldet', () => {
  const S = state({ ...YEAR, m1: [['2025-01-01', 100]], m3: [['2025-06-30', 0], ['2026-01-01', 120]] });
  S.meters.find(m => m.id === 'm1').out = '2025-06-30';
  S.meters.push({ id: 'm3', no: 'Z003', g: 'g1', nr: '333', in: '2025-06-30' });
  const c = app(S).calc();
  assert.equal(c.rows.find(r => r.g.id === 'g1').rs[0].miss, 'Ausbaustand');
});

test('Neuer Stand kleiner als alter: Abrechnung gesperrt', () => {
  const c = app(state({ ...YEAR, m1: [['2025-01-01', 300], ['2026-01-01', 100]] })).calc();
  assert.ok(doc(c, 'g1').bad);
});

test('Zwischenabrechnung: Grundpreis anteilig nach Tagen', () => {
  const S = state({
    main: [['2025-01-01', 1000], ['2025-04-01', 1100]], m1: [['2025-01-01', 100], ['2025-04-01', 140]], m2: [['2025-01-01', 500], ['2025-04-01', 550]],
  }, { S: { pmode: 'custom', period: { from: '2025-01-01', to: '2025-03-31' } } });
  const c = app(S).calc();
  assert.equal(c.days, 90);
  assert.equal(doc(c, 'g1').rows[0].base, app(S).r2(60 * 90 / 365));
});

test('MwSt in den Preisen enthalten: Preise brutto, keine eigene MwSt-Zeile', () => {
  const c = app(state(YEAR, { s: { vatOn: true, vatMode: 'incl', vat: 19 } })).calc();
  assert.equal(c.s.price, 0.357);
  assert.equal(c.s.base, 142.8);
  assert.equal(doc(c, 'g1').vat, 0);
});

test('MwSt als eigene Zeile', () => {
  const c = app(state(YEAR, { s: { vatOn: true, vatMode: 'sep', vat: 19 } })).calc();
  const a = doc(c, 'g1');
  assert.equal(a.net, 126.67);
  assert.equal(a.vat, 24.07);
  assert.equal(a.gross, 150.74);
});

test('Pauschalen: je Garage und je Nutzer, mit und ohne MwSt', () => {
  const fees = [{ n: 'Bearbeitung', a: 4.5, per: 'contact', vat: false }, { n: 'Eigenverbrauch', a: 0.16, per: 'garage', vat: true }];
  const S = state(YEAR, { s: { fees, group: 'contact' } });
  S.garages[1].pid = 'p1'; // beide Garagen gehören Anna
  const c = app(S).calc();
  assert.equal(c.docs.length, 1);
  const d = c.docs[0];
  assert.equal(d.kwh, 450);
  assert.equal(d.fee, 4.5, 'Bearbeitung nur einmal je Nutzer');
  assert.equal(d.gross, app(S).r2(270 + 2 * 0.16 + 4.5));
});

test('Tarif: es gilt der jüngste, der am ersten Tag schon gültig ist', () => {
  const S = state(YEAR, { s: { psrc: 'tariff' } });
  S.tariffs = [
    { name: 'Alt', from: '2024-01-01', price: 0.25, base: 100 },
    { name: 'Neu', from: '2025-01-01', price: 0.30, base: 120 },
    { name: 'Nächstes Jahr', from: '2026-01-01', price: 0.40, base: 150 },
  ];
  const s = app(S).effS(500);
  assert.equal(s.tn, 'Neu');
  assert.equal(s.price, 0.30);
  assert.equal(s.tsplit, undefined);
});

test('Preisänderung im Jahr: Preise zeitanteilig nach Tagen', () => {
  const S = state(YEAR, { s: { psrc: 'tariff', mtype: 'mod' } });
  S.tariffs = [
    { name: 'Alt', from: '2024-01-01', price: 0.25, base: 100, mod: 20 },
    { name: 'Neu', from: '2025-07-01', price: 0.40, base: 150, mod: 30 },
  ];
  const s = app(S).effS(500);
  // 01.01.–30.06.: 181 Tage, 01.07.–31.12.: 184 Tage
  assert.deepEqual(JSON.parse(JSON.stringify(s.tsplit.map(g => [g.name, g.from, g.to, g.days]))), [['Alt', '2025-01-01', '2025-06-30', 181], ['Neu', '2025-07-01', '2025-12-31', 184]]);
  assert.equal(s.price, Math.round((0.25 * 181 + 0.40 * 184) / 365 * 1e6) / 1e6);
  assert.equal(s.base, Math.round((100 * 181 + 150 * 184) / 365 * 100) / 100);
  assert.equal(s.mess, Math.round((20 * 181 + 30 * 184) / 365 * 100) / 100);
  const c = app(S).calc();
  assert.equal(c.s.price, s.price);
});

test('Zählerüberlauf: bestätigter Überlauf zählt eine volle Umdrehung dazu', () => {
  const S = state({ ...YEAR, m1: [['2025-01-01', 99850], ['2026-01-01', 120]] });
  const A = app(S);
  assert.ok(doc(A.calc(), 'g1').bad, 'ohne Bestätigung bleibt der kleinere Stand ein Fehler');
  S.readings.find(r => r.m === 'm1' && r.d === '2026-01-01').ovf = 1;
  assert.equal(doc(A.calc(), 'g1').kwh, 270);
  S.meters.find(m => m.id === 'm1').dig = 6;
  assert.equal(doc(A.calc(), 'g1').kwh, 900270);
});

test('Stichtagsmethode: Stände werden für die Abrechnung auf den Stichtag umgerechnet', () => {
  const r = { ...YEAR, m1: [['2025-01-01', 100], ['2025-12-15', 1000], ['2026-01-10', 1170]] };
  const near = app(state(r)).calc();
  assert.equal(doc(near, 'g1').kwh, 1070); // nächstgelegener Stand: 10.01.
  const S = state(r, { s: { stich: 'lin' } });
  const lin = app(S).calc();
  assert.equal(doc(lin, 'g1').kwh, Math.round((1000 + 170 * 17 / 26) * 100) / 100 - 100);
  assert.equal(doc(lin, 'g1').rows[0].rs[0].b.virt, 'i');
});

test('Stichtagsmethode schreibt in der Abrechnung nie fort', () => {
  const S = state({ ...YEAR, m1: [['2024-12-01', 50], ['2025-01-01', 100], ['2025-12-20', 290]] }, { s: { stich: 'lin' } });
  const b = doc(app(S).calc(), 'g1').rows[0].rs[0].b;
  assert.equal(b.d, '2025-12-20');
  assert.equal(b.virt, undefined);
});

test('Abstand der Ablesetage und Vorjahreszeitraum', () => {
  const A = app(state({ ...YEAR, m1: [['2025-01-01', 100], ['2025-12-10', 300]] }));
  const sp = A.readSpread(A.calc());
  assert.equal(sp.end.days, 22);
  assert.equal(sp.start.days, 0);
  assert.deepEqual({ ...A.prevPeriod() }, { from: '2024-01-01', to: '2024-12-31' });
});

test('Stichtagsvergleich: Stand wird linear auf den Stichtag umgerechnet', () => {
  // 1.000 am 15.12. und 1.170 am 10.01. ergeben zum 01.01. 1.000 + 170 × 17/26
  const S = state({ ...YEAR, m1: [['2025-01-01', 100], ['2025-12-15', 1000], ['2026-01-10', 1170]] });
  const x = app(S).calcStich();
  const v = 1000 + 170 * 17 / 26;
  assert.equal(doc(x, 'g1').kwh, Math.round(v * 100) / 100 - 100);
  assert.equal(S.readings.length, 7, 'Stichtagsvergleich ändert die gespeicherten Stände nicht');
});

test('calcFor rechnet einen anderen Zeitraum und lässt den gewählten unverändert', () => {
  const S = state(YEAR);
  const c = app(S).calcFor({ from: '2025-01-01', to: '2025-06-30' });
  assert.ok(c.docs.every(d => d.bad));
  assert.deepEqual(S.period, { from: '2025-01-01', to: '2025-12-31' });
});

test('Produktblatt wird ausgelesen', () => {
  const t = app(state({})).parseTariff([
    'Produktblatt', 'Garagenstrom Fix', 'Arbeitspreis: 30,12 Cent/kWh', 'Grundpreis: 1 20,00 Euro/ Jahr',
    'gültig ab 1. Januar 2026', 'Preisgarantie bis zum 31. Dezember 2027', 'Moderne Messeinrichtung 21,01 Euro',
  ]);
  assert.equal(t.name, 'Garagenstrom Fix');
  assert.equal(t.price, 0.3012);
  assert.equal(t.base, 120);
  assert.equal(t.from, '2026-01-01');
  assert.equal(t.until, '2027-12-31');
  assert.equal(t.mod, 21.01);
});

test('Festschreiben: Kopie bleibt gleich, auch wenn Stände später korrigiert werden', () => {
  const S = state(YEAR), A = app(S);
  const c = A.calc(), d = doc(c, 'g1');
  const f = A.newFix(c, d, '2026-001', '2026-01-15', null, false);
  assert.equal(f.no, '2026-001');
  assert.equal(f.amt, 126.67);
  assert.equal(f.pay, 126.67);
  assert.equal(f.cred, 0);
  S.readings.find(r => r.m === 'm1' && r.d === '2026-01-01').v = 400;
  assert.equal(doc(A.calc(), 'g1').kwh, 300);
  assert.equal(f.snap.d.kwh, 200);
  assert.equal(f.snap.d.gross, 126.67);
});

test('Festschreiben ohne Hauptzählerstand wird vermerkt', () => {
  const A = app(state({ ...YEAR, main: [['2025-01-01', 1000]] }));
  const c = A.calc();
  assert.equal(A.newFix(c, doc(c, 'g1'), '2026-001', '2026-01-15', null, false).noMain, 1);
});

test('Korrekturabrechnung: alte noch offen, neue ersetzt sie ganz', () => {
  const A = app(state(YEAR)), c = A.calc();
  const old = A.newFix(c, doc(c, 'g1'), '2026-001', '2026-01-15', null, false);
  const k = A.newFix(c, { ...doc(c, 'g1'), gross: 150 }, '2026-007', '2026-02-01', old, false);
  assert.equal(k.corr, '2026-001');
  assert.equal(k.cred, 0);
  assert.equal(k.pay, 150);
});

test('Korrekturabrechnung: alte schon bezahlt, nur die Differenz ist offen oder wird erstattet', () => {
  const A = app(state(YEAR)), c = A.calc();
  const old = A.newFix(c, doc(c, 'g1'), '2026-001', '2026-01-15', null, false);
  const more = A.newFix(c, { ...doc(c, 'g1'), gross: 150 }, '2026-007', '2026-02-01', old, true);
  assert.equal(more.cred, 126.67);
  assert.equal(more.pay, 23.33);
  const less = A.newFix(c, { ...doc(c, 'g1'), gross: 100 }, '2026-008', '2026-02-01', old, true);
  assert.equal(less.pay, -26.67);
  // zweite Korrektur nach bezahlter erster: angerechnet wird alles bisher Gezahlte
  const again = A.newFix(c, { ...doc(c, 'g1'), gross: 160 }, '2026-009', '2026-03-01', more, true);
  assert.equal(again.cred, 150);
  assert.equal(again.pay, 10);
});

test('Schätzung: fehlender Endstand aus dem Durchschnitt, gekennzeichnet, Ausgleich im Folgejahr', () => {
  // m1: 2024 (366 Tage) 366 kWh verbraucht, also 1 kWh/Tag; Ende 2025 fehlt der Stand
  const S = state({ main: [['2025-01-01', 0], ['2026-01-01', 1000]], m1: [['2024-01-01', 0], ['2025-01-01', 366], ['2025-07-01', 547]], m2: [['2025-01-01', 0], ['2026-01-01', 400]] });
  const A = app(S);
  let c = A.calc();
  const x = c.rows[0].rs[0];
  assert.equal(x.kwh, null);
  assert.equal(x.estD, '2026-01-01');
  assert.equal(c.pend.length, 1);
  const q = A.estStand(S.meters[1], x.estD);
  assert.equal(q.est, 1);
  assert.equal(q.f, '2024-01-01');
  assert.equal(q.l, '2025-07-01');
  // 547 kWh in 547 Tagen = 1 kWh/Tag, 184 Tage bis 01.01.2026
  assert.equal(q.v, 731);
  S.readings.push({ m: q.m, d: q.d, v: q.v, est: 1 });
  c = A.calc();
  assert.equal(c.rows[0].kwh, 365);
  assert.equal(c.rows[0].rs[0].b.est, 1);
  assert.equal(c.pend.length, 0);
  // Folgejahr: Anfangsstand ist die Schätzung, der echte Stand gleicht aus
  S.readings.push({ m: 'm1', d: '2027-01-01', v: 1000 }, { m: 'm2', d: '2027-01-01', v: 800 }, { m: 'main', d: '2027-01-01', v: 2000 });
  S.period = { from: '2026-01-01', to: '2026-12-31' };
  c = A.calc();
  assert.equal(c.rows[0].kwh, 269);
  assert.equal(c.rows[0].rs[0].a.est, 1);
});

test('Schätzung: zu wenige echte Stände ergeben keine Schätzung', () => {
  const S = state({ m1: [['2025-01-01', 100]] });
  const A = app(S);
  assert.equal(A.estStand(S.meters[1], '2026-01-01'), null);
  S.readings.push({ m: 'm1', d: '2025-01-05', v: 110 });
  assert.equal(A.estStand(S.meters[1], '2026-01-01'), null);
  // eine frühere Schätzung zählt nicht als Grundlage
  S.readings.push({ m: 'm1', d: '2025-06-01', v: 300, est: 1 });
  assert.equal(A.estStand(S.meters[1], '2026-01-01'), null);
});

test('Eichfrist: abgelaufene und bald ablaufende Zähler, ausgebaute nicht', () => {
  const S = state({}, { S: { meters: [{ id: 'main', g: 'main' }, { id: 'm1', no: 'Z001', g: 'g1', eich: '2024' }, { id: 'm2', no: 'Z002', g: 'g2', eich: '2026' }, { id: 'm3', no: 'Z003', g: 'g2', eich: '2020', out: '2023-01-01' }, { id: 'm4', no: 'Z004', g: 'g1', eich: '2030' }] } });
  const A = app(S);
  const e = A.eichDue(2026).map(x => [x.m.no, x.y, x.abgelaufen]);
  assert.deepEqual(JSON.parse(JSON.stringify(e)), [['Z001', 2024, true], ['Z002', 2026, false]]);
});

test('Ablesetag Versorger: Erinnerung vorher, am Tag und danach, bis der Hauptzählerstand da ist', () => {
  const S = state({}, { S: { abl: { vdate: '2026-12-31' } } });
  const A = app(S);
  assert.equal(A.vdState('2026-12-20'), null);
  assert.equal(A.vdState('2026-12-24').k, 'soon');
  assert.equal(A.vdState('2026-12-24').days, 7);
  assert.equal(A.vdState('2026-12-31').k, 'today');
  assert.equal(A.vdState('2027-01-14').k, 'late');
  assert.equal(A.vdState('2027-01-15'), null);
  S.readings.push({ m: 'main', d: '2027-01-02', v: 5 });
  assert.equal(A.vdState('2026-12-31'), null);
});

test('Zahlungen: Teilzahlung, Rest, Überzahlung', () => {
  const A = app(state({}));
  assert.deepEqual({ ...A.payState({ st: 'offen' }, 100) }, { paid: 0, rest: 100, st: 'offen', last: '', over: 0 });
  assert.equal(A.payState({ st: 'bezahlt', d: '2026-02-01' }, 100).rest, 0);
  const p = { st: 'offen', pays: [{ a: 40, d: '2026-02-01' }, { a: 20.5, d: '2026-01-15' }] };
  const s = A.payState(p, 100);
  assert.equal(s.paid, 60.5);
  assert.equal(s.rest, 39.5);
  assert.equal(s.st, 'offen');
  assert.equal(s.last, '2026-02-01');
  p.pays.push({ a: 45, d: '2026-03-01' });
  const o = A.payState(p, 100);
  assert.equal(o.st, 'bezahlt');
  assert.equal(o.over, 5.5);
});

test('Korrektur nach Teilzahlung rechnet genau das Gezahlte an', () => {
  const A = app(state({}));
  assert.equal(A.fixCred({ pay: 100, cred: 0 }, 30), 30);
  assert.equal(A.fixCred({ pay: 100, cred: 10 }, true), 110);
  assert.equal(A.fixCred({ pay: 100 }, false), 0);
});

test('Abgleich Versorgerrechnung: umgelegt gegen Rechnung, ohne eigene Pauschalen', () => {
  const S = state(YEAR, { s: { fees: [{ n: 'Bearbeitung', a: 5, per: 'contact', vat: false }] } });
  const A = app(S), c = A.calc();
  const g = A.coverage(c, { kwh: 520, amt: 300 });
  // Hauptzähler 500 kWh × 0,30 + 120 Grundpreis = 270, Pauschalen nicht enthalten
  assert.equal(g.umlage, 270);
  assert.equal(g.diff, -30);
  assert.equal(g.kwhMain, 500);
  assert.equal(g.dKwh, -20);
  assert.equal(A.coverage(c, {}).diff, null);
});

test('Statistik: abgeschlossenes Jahr mit Verbrauch, Verlusten, Kosten und Zahlungen', () => {
  const S = state({ main: [['2025-01-01', 0], ['2026-01-01', 1000]], m1: [['2025-01-01', 0], ['2026-01-01', 500]], m2: [['2025-01-01', 0], ['2026-01-01', 400]] });
  S.pay['2025-01-01|2025-12-31|g1'] = { st: 'offen', sent: '2026-01-10', lvl: 1, pays: [{ a: 300, d: '2026-02-09' }] };
  S.pay['2025-01-01|2025-12-31|g2'] = { st: 'offen', sent: '2026-01-10', lvl: 2 };
  S.vr = { '2025-01-01|2025-12-31': { kwh: 1000, amt: 400 } };
  const A = app(S), s = A.statYear(2025, '2026-06-01');
  assert.equal(s.main, 1000);
  assert.equal(s.sum, 900);
  assert.equal(s.loss, 100);
  assert.equal(s.lossP, 10);
  // G001: 500 kWh + 55,56 kWh Verlust = 555,56 × 0,30 + 60 Grundpreis = 226,67; G002: 444,44 × 0,30 + 60 = 193,33
  assert.equal(s.gar.g1.kwh, 500);
  assert.equal(s.gar.g1.cost, 226.67);
  assert.equal(s.total, 420);
  assert.equal(s.vr.umlage, 420);
  assert.equal(s.vr.diff, 20);
  assert.equal(s.pay.n, 2);
  assert.equal(s.pay.paid, 1);
  assert.equal(s.pay.avg, 30);
  assert.equal(s.pay.rem, 2);
  assert.equal(s.pay.dun, 1);
  assert.equal(s.pay.open, 193.33);
});

test('Statistik: verschickte Abrechnung zählt mit festgeschriebenem Betrag', () => {
  const S = state({ main: [['2025-01-01', 0], ['2026-01-01', 1000]], m1: [['2025-01-01', 0], ['2026-01-01', 500]], m2: [['2025-01-01', 0], ['2026-01-01', 400]] });
  S.pay['2025-01-01|2025-12-31|g1'] = { st: 'bezahlt', d: '2026-01-20', fix: { no: '2025-001', date: '2026-01-10', amt: 250, pay: 250, cred: 0 } };
  const s = app(S).statYear(2025, '2026-06-01');
  assert.equal(s.total, 443.33);
  assert.equal(s.pay.avg, 10);
});

test('Statistik: laufendes Jahr wird erst ab 90 Tagen Daten hochgerechnet', () => {
  const R = { main: [['2026-01-01', 0], ['2026-03-01', 100]], m1: [['2026-01-01', 0], ['2026-03-01', 50]], m2: [['2026-01-01', 0], ['2026-03-01', 30]] };
  const A = app(state(R));
  assert.equal(A.statYear(2026, '2026-03-05').fc, null);
  const B = app(state({ main: [['2026-01-01', 0], ['2026-07-02', 182]], m1: [['2026-01-01', 0], ['2026-07-02', 91]], m2: [['2026-01-01', 0]] }));
  const f = B.statYear(2026, '2026-07-10').fc;
  assert.equal(f.main, 365);
  assert.equal(f.gar.g1.kwh, 183);
  assert.equal(f.gar.g2.kwh, null);
  assert.equal(f.sum, null);
  assert.equal(f.days, 182);
  assert.equal(B.statYear(2027, '2026-07-10'), null);
});

test('Statistik: Jahresliste ohne Jahre ganz ohne Daten', () => {
  const A = app(state({ main: [['2025-01-01', 0], ['2026-01-01', 1000]], m1: [['2025-01-01', 0], ['2026-01-01', 500]], m2: [['2025-01-01', 0], ['2026-01-01', 400]] }));
  const L = A.statAll('2026-02-01');
  assert.equal(JSON.stringify(L.map(x => x.y)), '[2025]');
});
