// Tests für das Zusammenführen nach einem Speicherkonflikt (garagenstrom/www/abgleich.js). Start: node --test tests/
const { test } = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const ctx = vm.createContext({ JSON, Map, Set, Array, Object });
vm.runInContext(fs.readFileSync(path.join(__dirname, '..', 'garagenstrom', 'www', 'abgleich.js'), 'utf8'), ctx);
const merge3 = (b, a, t) => JSON.parse(JSON.stringify(vm.runInContext('merge3', ctx)(b, a, t)));

const base = {
  s: { price: 0.3, due: 14 },
  people: [{ id: 'p1', ln: 'A', mail: '' }, { id: 'p2', ln: 'B' }],
  readings: [{ m: 'm1', d: '2026-01-01', v: 100 }],
  pay: { k1: { st: 'offen' } },
};
const copy = x => JSON.parse(JSON.stringify(x));

test('Eigene und fremde Änderungen an verschiedenen Stellen bleiben beide erhalten', () => {
  const mine = copy(base), theirs = copy(base);
  mine.readings.push({ m: 'm1', d: '2026-12-20', v: 500 });
  mine.people[0].mail = 'a@example.com';
  theirs.readings.push({ m: 'm2', d: '2026-12-20', v: 50 });
  theirs.pay.k1.st = 'bezahlt';
  theirs.s.due = 21;
  const r = merge3(base, mine, theirs);
  assert.equal(r.conflicts, 0);
  assert.equal(r.data.readings.length, 3);
  assert.equal(r.data.people[0].mail, 'a@example.com');
  assert.equal(r.data.pay.k1.st, 'bezahlt');
  assert.equal(r.data.s.due, 21);
});

test('Löschen auf einer Seite, Ändern auf der anderen: Änderung gewinnt nicht ungewollt, Löschung wirkt', () => {
  const mine = copy(base), theirs = copy(base);
  mine.people = mine.people.filter(p => p.id !== 'p2');
  theirs.people[0].ln = 'Anders';
  const r = merge3(base, mine, theirs);
  assert.deepEqual(r.data.people.map(p => p.id), ['p1']);
  assert.equal(r.data.people[0].ln, 'Anders');
});

test('Dasselbe Feld auf beiden Geräten geändert: eigene Fassung, als Konflikt gezählt', () => {
  const mine = copy(base), theirs = copy(base);
  mine.readings[0].v = 110;
  theirs.readings[0].v = 120;
  const r = merge3(base, mine, theirs);
  assert.equal(r.conflicts, 1);
  assert.equal(r.data.readings[0].v, 110);
});

test('Ohne eigene Änderung bleibt der Serverstand unverändert', () => {
  const theirs = copy(base);
  theirs.s.price = 0.35;
  const r = merge3(base, copy(base), theirs);
  assert.deepEqual(r.data, theirs);
  assert.equal(r.conflicts, 0);
});
