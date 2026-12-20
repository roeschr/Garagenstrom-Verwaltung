// Garagenstrom – Zusammenführen von Änderungen nach einem Speicherkonflikt.
// Wird im Browser vor dem Hauptskript geladen und von den Tests (tests/) direkt ausgeführt.
//
// merge3(base, mine, theirs): base = zuletzt vom Server geladener Stand, mine = Stand dieses Geräts (verworfen),
// theirs = neuer Serverstand. Ergebnis: theirs plus alle eigenen Änderungen gegenüber base. Listen mit Einträgen,
// die eine id haben (Nutzer, Garagen, Zähler) oder Zähler+Datum (Zählerstände), werden Eintrag für Eintrag
// zusammengeführt. Haben beide Seiten dasselbe Feld geändert, gilt die eigene Änderung; gezählt in conflicts.
function merge3(base, mine, theirs) {
  let conflicts = 0;
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  const isObj = x => x !== null && typeof x === 'object' && !Array.isArray(x);
  const keyOf = x => isObj(x) ? (x.id != null ? 'id:' + x.id : x.m != null && x.d != null ? 'md:' + x.m + '|' + x.d : null) : null;
  const keyed = a => Array.isArray(a) && a.every(x => keyOf(x) !== null);
  function m(b, a, t) {
    if (same(a, b)) return t;
    if (same(t, b) || same(a, t)) return a;
    if (isObj(a) && isObj(t)) {
      const bo = isObj(b) ? b : {}, out = {};
      for (const k of new Set([...Object.keys(t), ...Object.keys(a)])) {
        const v = m(bo[k], a[k], t[k]);
        if (v !== undefined) out[k] = v;
      }
      return out;
    }
    if (keyed(a) && keyed(t) && (b === undefined || keyed(b))) {
      const B = new Map((b || []).map(x => [keyOf(x), x])), A = new Map(a.map(x => [keyOf(x), x])), out = [];
      for (const x of t) { const k = keyOf(x), v = m(B.get(k), A.get(k), x); if (v !== undefined) out.push(v) }
      const T = new Set(t.map(keyOf));
      for (const x of a) { const k = keyOf(x); if (!T.has(k) && !B.has(k)) out.push(x) }
      return out;
    }
    conflicts++;
    return a;
  }
  return { data: m(base, mine, theirs), conflicts };
}
