// Stanza and Deliver rules. Pure functions: no Firebase, no screen. Runs in the browser and in Node for tests.
(function (root) {
  const RULES = { truthPoints: 3, foolPoints: 2, favPoints: 2, maxLine: 100, maxPlayers: 8, writeSecs: 120, voteSecs: 90, minOptions: 5, badShare: 0.25 };

  const norm = s => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f’‘'`]/g, '').replace(/[^a-z0-9]+/g, ' ').trim();

  // How every line is shown, whoever wrote it, so punctuation habits give nothing away: capital first letter,
  // curly quotes, spaced dashes, and nothing at the end of a line except ! or ?.
  const ELIDED = /^(tis|twas|twill|twere|twixt|til|em|ere|er|e|im|is|ad|ave|as|at|ow|ome|orse|ouse|ot|neath|gainst|mongst|cause|bout|gin)\b/i;
  function tidyLine(s) {
    s = String(s || '').replace(/\s+/g, ' ').trim().slice(0, RULES.maxLine);
    s = s.replace(/[“”"]/g, '"').replace(/[‘’`]/g, "'").replace(/\s*(--+|—)\s*|\s+[-–]\s+/g, ' – ').trim();
    s = s.replace(/[\s.,;:–-]+$/, '').replace(/^[\s.,;:–-]+/, '');
    s = s.replace(/(^|[\s(])["']/g, (m, a, i, all) => a + (m.endsWith("'") && ELIDED.test(all.slice(i + m.length)) ? '’' : '‘')).replace(/["']/g, '’');
    return s.replace(/^([^A-Za-zÀ-ÿ]*)([a-zà-ÿ])/, (m, a, b) => a + b.toUpperCase());
  }
  const tidy = two => two.map(tidyLine);

  function shuffle(arr, rand) {
    const a = arr.slice();
    for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(rand() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; }
    return a;
  }

  // Did this player know the poem? Compares letters, so small slips of memory or spelling still count as the real lines.
  function isTruth(two, poem) {
    const a = norm(two.join(' ')).replace(/ /g, ''), b = norm(poem.t.join(' ')).replace(/ /g, '');
    let row = new Array(b.length + 1).fill(0);
    for (const c of a) { const next = [0]; for (let j = 1; j <= b.length; j++) next[j] = c === b[j - 1] ? row[j - 1] + 1 : Math.max(row[j], next[j - 1]); row = next; }
    return row[b.length] / Math.max(a.length, b.length) >= 0.85;
  }

  // A game of three always gets exactly one house fake. Otherwise the house tops up to five verses, counting the real one.
  const houseCount = (nForged, nPlayers) => nPlayers === 3 ? 1 : Math.max(0, RULES.minOptions - 1 - nForged);

  // verses: [{id, lines: [a, b]}]. Returns the verses to vote on, and who wrote the real lines.
  function buildOptions(poem, verses, nPlayers, rand) {
    rand = rand || Math.random;
    const truthers = [], groups = [];
    for (const v of verses) {
      const lines = tidy(v.lines);
      if (!lines[0] || !lines[1]) continue;
      if (isTruth(lines, poem)) { truthers.push(v.id); continue; }
      const g = groups.find(x => norm(x.lines.join(' ')) === norm(lines.join(' ')));
      if (g) g.authors.push(v.id); else groups.push({ lines, authors: [v.id] });
    }
    const options = [{ kind: 'truth', lines: tidy(poem.t), authors: [] }];
    groups.forEach(g => options.push({ kind: 'forged', lines: g.lines, authors: g.authors }));
    shuffle(poem.f, rand).slice(0, houseCount(groups.length, nPlayers)).forEach(f => options.push({ kind: 'house', lines: tidy(f), authors: [] }));
    return { options: shuffle(options, rand).map((o, i) => Object.assign(o, { oid: 'o' + i })), truthers };
  }

  // guesses and favs: {playerId: oid}. truthers wrote the real lines: they score at once and don't guess, but still pick a favourite.
  function scoreRound(options, guesses, favs, truthers) {
    const by = {}, row = {}, deltas = {}, stats = {};
    const rows = options.map(o => { by[o.oid] = o; return row[o.oid] = { oid: o.oid, voters: [], fans: [], points: {}, writers: o.kind === 'truth' ? truthers.slice() : [] }; });
    const pay = (oid, id, n) => { deltas[id] = (deltas[id] || 0) + n; row[oid].points[id] = (row[oid].points[id] || 0) + n; };
    const st = (id, k) => { stats[id] = stats[id] || { fooled: 0, found: 0, fans: 0 }; stats[id][k]++; };
    const real = options.find(o => o.kind === 'truth').oid;
    truthers.forEach(id => pay(real, id, RULES.truthPoints));
    for (const id of Object.keys(guesses)) {
      const o = by[guesses[id]];
      if (!o || truthers.includes(id) || o.authors.includes(id)) continue;
      row[o.oid].voters.push(id);
      if (o.kind === 'truth') { pay(o.oid, id, RULES.truthPoints); st(id, 'found'); }
      else o.authors.forEach(a => { pay(o.oid, a, RULES.foolPoints); st(a, 'fooled'); });
    }
    for (const id of Object.keys(favs)) {
      const o = by[favs[id]];
      if (!o || o.authors.includes(id)) continue;
      row[o.oid].fans.push(id);
      o.authors.forEach(a => { pay(o.oid, a, RULES.favPoints); st(a, 'fans'); });
    }
    return { deltas, rows, stats };
  }

  const addUp = (a, b) => { const o = Object.assign({}, a || {}); for (const k in b || {}) o[k] = (o[k] || 0) + b[k]; return o; };
  function addStats(a, b) { const o = Object.assign({}, a || {}); for (const id in b || {}) o[id] = addUp(o[id], b[id]); return o; }

  // Picks a game's poems: about a quarter terrible, never-played ones first, then those played longest ago.
  // The same poem never comes up twice in a game, even where the bank has two extracts from it.
  function pickPoems(poems, played, n, rand) {
    rand = rand || Math.random;
    const order = list => shuffle(list.filter(p => !played[p.id]), rand).concat(list.filter(p => played[p.id]).sort((a, b) => played[a.id] - played[b.id]));
    const nBad = Math.floor(n * RULES.badShare + rand()), titles = new Set(), out = [];
    const take = (list, k) => { for (const p of order(list)) { if (k <= 0) break; const t = p.poet + p.title.replace(/, (Canto|LXII).*/, ''); if (titles.has(t)) continue; titles.add(t); out.push(p.id); k--; } };
    take(poems.filter(p => p.bad), nBad);
    take(poems.filter(p => !p.bad), n - out.length);
    return shuffle(out, rand);
  }

  // Words that aren't in the dictionary. Numbers and one-letter words are fine.
  function oddWords(text, dict) {
    if (!dict) return [];
    const out = [];
    for (let w of String(text).toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/[’‘]/g, "'").split(/[^a-z0-9']+/)) {
      w = w.replace(/^'+|'+$/g, '').replace(/'s$/, '');
      if (w.length < 2 || /\d/.test(w) || dict.has(w) || dict.has(w.replace(/'/g, '')) || dict.has(w.replace(/'d$/, 'ed')) || dict.has(w.replace(/in$/, 'ing'))) continue;
      if (!out.includes(w)) out.push(w);
    }
    return out;
  }

  // The player-written verse with the most favourite votes so far this game. The earlier one keeps it on a tie.
  function bestLoved(G, rows) {
    let top = G.best || null;
    for (const o of G.options) { const n = rows.find(r => r.oid === o.oid).fans.length; if (o.authors.length && n > (top ? top.n : 0)) top = { id: G.poemId, lines: o.lines, authors: o.authors, n }; }
    return top;
  }

  // End-of-game titles. Ties share. The laureate has the most favourite votes over the whole game.
  function awards(stats) {
    const best = k => { const v = Math.max(0, ...Object.values(stats || {}).map(s => s[k] || 0)); return v ? { ids: Object.keys(stats).filter(id => stats[id][k] === v), value: v } : null; };
    return { laureate: best('fans'), forger: best('fooled'), scholar: best('found') };
  }

  // One round's verses, for a bank of human-written fakes. No names.
  function roundRecord(gid, round, poem, G, nPlayers) {
    return { gid, round, poemId: poem.id, at: Date.now(), players: nPlayers, knewIt: (G.truthers || []).length,
      verses: G.options.map(o => { const r = G.results.rows.find(x => x.oid === o.oid); return { kind: o.kind, lines: o.lines.join(' / '), guessed: r.voters.length, favourite: r.fans.length }; }) };
  }

  const api = { RULES, norm, tidy, tidyLine, shuffle, isTruth, houseCount, buildOptions, scoreRound, bestLoved, addUp, addStats, pickPoems, oddWords, awards, roundRecord };
  root.Stanza = api;
  if (typeof module !== 'undefined') module.exports = api;
})(typeof window !== 'undefined' ? window : globalThis);
