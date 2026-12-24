// Run: node tests/rules.js
const assert = require('assert'); require('../js/poems.js'); const R = require('../js/rules.js'), P = globalThis.STANZA_POEMS;
const seed = s => () => (s = (s * 16807) % 2147483647) / 2147483647;
assert.equal(R.tidyLine("  'tis the “worst” line--ever, "), '’Tis the ‘worst’ line – ever');
assert.equal(R.tidyLine("he said, 'fish fiddle de-dee!'"), 'He said, ‘fish fiddle de-dee!’');
for (const p of P) {
  assert(R.isTruth(p.t, p), p.id);
  p.f.forEach(f => assert(!R.isTruth(f, p), p.id));
  const all = [p.t, ...p.f].map(R.tidy); assert.equal(new Set(all.map(String)).size, 4);
}
assert(R.isTruth(['he bit an angleworm in half', 'and ate the fellow raw'], P[0]));
for (const [n, want] of [[1, 5], [2, 5], [3, 5], [4, 5], [5, 6], [8, 9]]) {
  const v = Array.from({ length: n }, (_, i) => ({ id: 'p' + i, lines: ['line one number ' + i, 'second ' + i] }));
  assert.equal(R.buildOptions(P[0], v, n, seed(n + 5)).options.length, want);
}
for (const k of [0, 1, 2, 3]) {   // three players, only k of them forging
  const v = Array.from({ length: k }, (_, i) => ({ id: 'p' + i, lines: ['line one number ' + i, 'second ' + i] }));
  assert.equal(R.buildOptions(P[0], v, 3, seed(9)).options.filter(o => o.kind === 'house').length, 1);
}
let bad = 0, tot = 0;
for (let s = 1; s < 3000; s++) for (const n of [3, 5, 8]) {
  const g = R.pickPoems(P, {}, n, seed(s * 7919)); assert.equal(new Set(g).size, n);
  assert.equal(new Set(g.map(i => { const p = P.find(p => p.id === i); return p.poet + p.title; })).size, n);
  bad += g.filter(i => P.find(p => p.id === i).bad).length; tot += n;
}
assert(Math.abs(bad / tot - .25) < .01, bad / tot);
const o = [{ oid: 'o0', kind: 'truth', authors: [] }, { oid: 'o1', kind: 'forged', authors: ['a'] }, { oid: 'o2', kind: 'forged', authors: ['b'] }, { oid: 'o3', kind: 'house', authors: [] }];
let r = R.scoreRound(o, { a: 'o0', b: 'o1', c: 'o1', k: 'o1' }, { a: 'o1', b: 'o1', c: 'o1', k: 'o0' }, ['k']);
assert.deepEqual(r.deltas, { k: 3, a: 3 + 2 + 2 + 2 + 2 });
r = R.scoreRound(o, {}, { a: 'o0', b: 'o1' }, []); assert.deepEqual(r.deltas, { a: 2 });
r = R.scoreRound(o, {}, { a: 'o2', b: 'o1', c: 'o1' }, []); const g1 = { poemId: 'x', options: o.map(x => Object.assign({ lines: [x.oid] }, x)) };
const b1 = R.bestLoved(g1, r.rows); assert.deepEqual([b1.n, b1.authors], [2, ['a']]);
assert.equal(R.bestLoved(Object.assign({ best: { n: 2, authors: ['z'] } }, g1), r.rows).authors[0], 'z');
assert.deepEqual(R.awards(r.stats).laureate, { ids: ['a'], value: 2 });
console.log('rules ok; terrible share', (bad / tot).toFixed(3));
