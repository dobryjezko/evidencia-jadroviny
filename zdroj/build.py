#!/usr/bin/env python3
"""Zostaví externú (Firebase) verziu evidencie z pôvodnej stránky artefaktu.
Použitie: build.py <orig.html> <config.json> <výstup.html>"""
import sys, json, re
orig, cfgp, out = sys.argv[1:4]
src = open(orig, 'rb').read()
P = lambda n: open('/home/claude/web/parts/' + n, 'rb').read()
cfg = json.load(open(cfgp))

def once(hay, needle):
    i = hay.find(needle)
    assert i >= 0 and hay.find(needle, i + 1) < 0, needle
    return i

# 0. úpravy výpočtu
ns = {}; exec(open('/home/claude/web/parts/patch_prestavka.py', encoding='utf8').read(), ns)
for a, b in ns['R']:
    a, b = a.encode(), b.encode()
    assert src.count(a) == 1, a[:80]
    src = src.replace(a, b)

# 1. hlavička: Firebase knižnice + štýly
i = once(src, b'</title>') + len(b'</title>')
src = src[:i] + b'\n' + P('head.html') + src[i:]
# zrušiť meta značky pre Claude
src = re.sub(rb'<meta name="claude:[^>]*>\n?', b'', src)

# 2. prihlasovacia brána pred hlavnou časťou, riadok účtu pod nadpisom
i = once(src, b'<main class="wrap">')
src = src[:i] + P('gate.html') + b'\n' + src[i:]
h = b'<h1>Danubius Fruct zimn\xc3\xbd rez jadrov\xc3\xadn</h1>'
i = once(src, h) + len(h)
src = src[:i] + b'\n  <div class="acct" id="acct"></div>' + src[i:]

# 3. napojenie databázy pred skript aplikácie
k = once(src, b"window.claude.use('db').then")
s = src.rfind(b'<script>', 0, k)
shim = b'<script>window.FIREBASE_CONFIG=' + json.dumps(cfg).encode() + b';</script>\n<script>\n' + P('shim.js') + b'\n</script>\n'
src = src[:s] + shim + src[s:]

# 4. texty, ktoré odkazovali na claude.ai
src = src.replace('Otvorte stránku v claude.ai.'.encode(), 'Skúste iný prehliadač.'.encode())

# 5. správa používateľov a dát na koniec
i = src.rfind(b'</body>')
src = src[:i] + P('admin.html') + P('fotky.html') + src[i:]
open(out, 'wb').write(src)
print('ok', len(src))
