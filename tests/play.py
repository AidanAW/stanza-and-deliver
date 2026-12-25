"""Plays a 3-phone game against a fake Firebase. Needs playwright and Chrome. Run from the repo root: python3 tests/play.py"""
import functools, http.server, json, pathlib, threading
from playwright.sync_api import sync_playwright
root = pathlib.Path(__file__).resolve().parent.parent
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
sv = http.server.ThreadingHTTPServer(('127.0.0.1', 8767), functools.partial(Q, directory=str(root)))
threading.Thread(target=sv.serve_forever, daemon=True).start()
FAKE = (root / 'tests/fakefirebase.js').read_text(); U = 'http://127.0.0.1:8767/'
results = []
def ok(name, cond): results.append(bool(cond)); print('ok  ' if cond else 'FAIL', name)
with sync_playwright() as pw:
    b = pw.chromium.launch(executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    ctx = b.new_context(viewport=dict(width=390, height=844))
    ctx.route('**/firebasejs/**', lambda r: r.fulfill(body=FAKE if 'app-compat' in r.request.url else '', content_type='text/javascript'))
    errs, P = [], {}
    for who in ['Alex', 'Bea', 'Cal']:
        p = ctx.new_page(); p.add_init_script(f"window.__uid='u{who}';"); p.on('pageerror', lambda e, w=who: errs.append((w, str(e)))); P[who] = p
    A, B, C = P.values(); W = lambda ms=350: A.wait_for_timeout(ms)
    shot = lambda p, n: p.screenshot(path=f'/tmp/s_{n}.png', full_page=True)
    A.goto(U); A.evaluate('localStorage.clear()'); A.reload(); W(600); shot(A, 'home')
    A.fill('#nick', 'Alex'); A.click('text=Start a new room'); A.wait_for_selector('.code'); code = A.inner_text('.code')
    for p, n in ((B, 'Bea'), (C, 'Cal')): p.goto(U + '#' + code); p.wait_for_selector('#nick'); p.fill('#nick', n); p.click('button:has-text("Join")')
    W(700); ok('lobby shows 3 players', A.locator('[data-role=lobby] .chip').count() == 3); shot(A, 'lobby')
    ok('default 2 min to write', A.inner_text('[data-time=write] .on') == '2 min' and '2 min to write' in B.inner_text('#app')); A.click('[data-time=write] button:has-text("3 min")'); W(300)
    ok('friends see the new time', '3 min to write' in B.inner_text('#app'))
    A.click('.seg button:text-is("3")'); A.click('text=Start the game'); W(600)
    ok('timer pinned top right for everyone', all(p.is_visible('#timer') and p.inner_text('#timer')[0] in '23' and p.evaluate("(scrollTo(0,9999),(r=>r.top<20&&innerWidth-r.right<20)(document.getElementById('timer').getBoundingClientRect()))") for p in (A, B, C)))

    DB = lambda: json.loads(A.evaluate('localStorage.fakedb'))['stanza']
    G = lambda: json.loads(DB()['rooms'][code]['game']['json'])
    RAW = lambda: DB()['rooms'][code]['game']
    setg = lambda patch: A.evaluate("([p,j])=>firebase.database().ref(p).set(j)", ['stanza/rooms/' + code + '/game', (lambda r: dict(rev=r['rev'] + 1, json=json.dumps({**json.loads(r['json']), **patch})))(RAW())])
    g = G(); poem = A.evaluate(f"STANZA_POEMS.find(p=>p.id==='{g['poemId']}')")
    ok('3 different poems', len(set(g['order'])) == 3); ok('poem marked played', g['poemId'] in DB()['played'])
    ok('poet not shown while writing', poem['poet'] not in A.inner_text('body') and poem['title'] not in A.inner_text('#app'))
    def write(p, a, z): p.fill('#line0', a); p.fill('#line1', z); p.click('text=Hand in my lines'); W(150)
    B.click('text=Hand in my lines'); ok('needs both lines', 'both lines' in B.inner_text('[data-role=liemsg]'))
    write(A, 'my heart is like a wooden spoon,', 'and stirs the porridge of the moon.')
    write(B, poem['t'][0].lower(), poem['t'][1])
    if B.locator('#line0').count(): B.click('text=Hand in my lines')
    write(C, "'tis sad to see the crumpitts burn", 'when no one gave the toast a turn')
    ok('spelling warning', 'crumpitts' in C.inner_text('[data-role=liemsg]')); shot(C, 'write'); W(900); ok('waits for the last player, no way to skip', G()['phase'] == 'write' and A.locator('[data-role=hostbtn]').count() == 0); d = G()['deadline']; A.click('text=+30s'); W(200); ok('host adds 30s, others can\'t', G()['deadline'] == d + 30000 and B.locator('text=+30s').count() == 0); shot(A, 'done'); C.click('text=Hand in my lines'); W(500)
    W(700); g = G(); ok('moves on by itself when everyone is in', g['phase'] == 'vote')
    ok('Bea knew the poem', g['truthers'] == ['uBea']); ok('4 verses, 1 from the house', len(g['options']) == 4 and sum(o['kind'] == 'house' for o in g['options']) == 1)
    ok('verses tidied', any(o['lines'] == ['My heart is like a wooden spoon', 'And stirs the porridge of the moon'] for o in g['options']))
    ok('poet not shown while voting', poem['poet'] not in A.inner_text('body') and poem['poet'] not in A.locator('#app').inner_html())
    oid = {('truth' if o['kind'] == 'truth' else o['authors'][0] if o['authors'] else 'house'): o['oid'] for o in g['options']}
    ok('no buttons on own verse', A.locator(f'[data-oid={oid["uAlex"]}] button').count() == 0)
    ok('Bea only picks a favourite', B.locator('.pick.real').count() == 0 and B.locator('.pick.fav').count() == 4)
    vote = lambda p, k, o: (p.click(f'[data-oid={oid[o]}] .pick.{k}'), W(150))
    vote(A, 'real', 'uCal'); vote(A, 'fav', 'uCal'); shot(A, 'vote'); vote(B, 'fav', 'uCal'); vote(C, 'real', 'truth')
    W(300); ok('Cal still needs a favourite', C.locator('.hostbar .btn').is_disabled()); vote(C, 'fav', 'uAlex')
    for p in (A, B): p.click('text=Lock in my votes')
    W(900); ok('waits for the last vote', G()['phase'] == 'vote'); C.click('text=Lock in my votes'); W(1100); g = G(); ok('reveals by itself', g['phase'] == 'reveal')
    ok('scores: Alex 2, Bea 3, Cal 2+4+3', g['scores'] == {'uAlex': 2, 'uBea': 3, 'uCal': 9})
    tot = lambda p: p.evaluate("[...document.querySelectorAll('.trow')].map(r=>[r.dataset.id,+r.querySelector('.thead b').textContent,[...r.querySelectorAll('.src b')].reduce((a,b)=>a+(+b.textContent||0),0)])")
    ok('every new point is explained', all(got == G()['results']['deltas'].get(i, 0) and t == G()['scores'].get(i, 0) for i, t, got in tot(A)) and len(tot(A)) == 3)
    ok('no prizes until the end', B.locator('.prize').count() == 0); ok('poet revealed', poem['poet'] in B.inner_text('.attrib')); shot(A, 'reveal')
    ok('no timer on the reveal', not A.is_visible('#timer')); setg({'times': {'write': 4, 'vote': 2}}); W(300)
    A.click('text=Next poem'); W(600); rec = list(DB()['answers'].values())
    ok('round logged without names', len(rec) == 1 and len(rec[0]['verses']) == 4 and 'Alex' not in json.dumps(rec) and 'uAlex' not in json.dumps(rec))
    ok('round 2, new poem, blank lines', G()['round'] == 2 and G()['poemId'] != poem['id'] and C.input_value('#line0') == '')
    C.fill('#line0', 'half a thought'); write(B, 'a quick line here', 'another line there'); W(300); ok('typing survives other players\' moves', C.input_value('#line0') == 'half a thought')
    C.reload(); W(800); ok('rejoins after reload', C.locator('#line0').count() == 1)
    C.fill('#line0', 'a line in progress'); C.fill('#line1', 'and its other half')
    A.wait_for_timeout(6500); g = G()
    ok('time runs out: unfinished lines go in', g['phase'] in ('vote', 'reveal') and any('uCal' in o['authors'] for o in g['options']) and not any('uAlex' in o['authors'] for o in g['options']))
    A.wait_for_timeout(4500); ok('time runs out on the vote', G()['phase'] == 'reveal')
    C.click('text=Take over hosting'); C.click('.modal button:has-text("Take over")'); W(500); ok('take over hosting', G()['hostId'] == 'uCal')
    C.click('text=End the game now'); W(500); shot(B, 'final'); ok('final names the winner', 'Cal wins' in B.inner_text('#app')); ok('laureate announced at the end', 'Cal' in B.inner_text('[data-prize=fans]') and 'crumpitts' in B.inner_text('#app'))
    ok('final scores shown, all points explained', len(tot(B)) == 3 and all(t == got for i, t, got in tot(B)))
    C.click('text=Play again'); W(500); ok('back in the lobby, players kept', G()['phase'] == 'lobby' and C.locator('[data-role=lobby] .chip').count() == 3)
    B.click('#notesBtn'); B.fill('#notedraft', 'testing'); B.click('text=Save note'); W(300); ok('note saved', 'testing' in json.dumps(DB()['notes']))
    for w in (320, 1200):
        B.set_viewport_size(dict(width=w, height=800)); W(150); ok(f'no sideways scroll at {w}', B.evaluate('document.documentElement.scrollWidth<=innerWidth'))
    ok('no page errors', not errs); print(errs[:3]); b.close()
print(sum(results), 'of', len(results), 'passed')
