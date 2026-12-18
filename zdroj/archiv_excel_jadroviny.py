#!/usr/bin/env python3
"""Excel master archív – Danubius Fruct, zimný rez jadrovín.

Zostaví .xlsx zo všetkých údajov webovej evidencie (export databázy) tak, aby sa s nimi dalo
pracovať aj mimo Claude. Súhrny sú vzorce (SUMIFS) nad listom Riadky, normy na rad sú vzorce
nad listom Normy: keď v Exceli zmeníš normu, plnenie sa prepočíta.

Použitie:
    python3 archiv_excel_jadroviny.py <priecinok_s_json> <vystup.xlsx>
    python3 archiv_excel_jadroviny.py <export.json> <vystup.xlsx>      (celý export z evidencie)

Priečinok obsahuje parcely.json, zaznamy.json, strihaci.json, dni.json, nastavenia_global.json
(každý = zoznam {"id": ..., "data": {...}}), alebo sa zadá priamo súbor exportu evidencie
({"format": "evidencia-jadroviny-export", "kolekcie": {...}}).

Model (rovnaký ako webová evidencia od 18. 12. 2026):
 - obedná prestávka 0,5 h sa odpočíta len ak osoba v daný deň odpracovala aspoň 6 h (súčet od–do
   vrátane iných rezov), a to v okne 11:30–12:00 – len tá časť okna, v ktorej pracovala;
   odpočíta sa z riadkov, ktoré okno pokrývajú;
 - rady segmentu sa pri dvojici delia rovným dielom, hodiny sa počítajú každému členovi;
 - norma na 1 rad = norma [vrchy|spody] h/ha ÷ r/ha (r/ha odrody prepíše r/ha parcely);
 - plnenie = hodiny podľa normy ÷ hodiny netto; odmena podľa modelu = sadzba × hodiny podľa normy
   (= hodiny × sadzba × plnenie). Záväzná je odmena v evidencii (list Schválené dni).
"""
import collections
import datetime as dt
import json
import os
import sys

from openpyxl import Workbook
from openpyxl.comments import Comment
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

OBED_H, OKNO_OD, OKNO_DO, MIN_H = 0.5, 11.5, 12.0, 6.0
PID_NA_KOD = {'p10': '01', 'p11': '02', 'p01': '10', 'p02': '11'}   # ostatné pNN -> NN

D, OUT = sys.argv[1], sys.argv[2]
EXPORT = None
if os.path.isfile(D):
    EXPORT = json.load(open(D, encoding='utf8')).get('kolekcie', {})


def load(n):
    if EXPORT is not None:
        key = 'nastavenia' if n == 'nastavenia_global' else n
        return {d['id']: d['data'] for d in EXPORT.get(key, [])}
    p = os.path.join(D, n + '.json')
    return {d['id']: d['data'] for d in json.load(open(p, encoding='utf8'))} if os.path.exists(p) else {}


P, Z, S, DNI, NAST = load('parcely'), load('zaznamy'), load('strihaci'), load('dni'), load('nastavenia_global')
nast = NAST.get('global', {})
SADZBA = nast.get('sadzba_default') or 8.5
if isinstance(nast.get('prestavka_h'), (int, float)):
    OBED_H = nast['prestavka_h']


def kod(pid):
    return PID_NA_KOD.get(pid, pid[1:])


def t(s):
    h, m = s.split(':')
    return int(h) + int(m) / 60


def dden(s):
    return dt.date.fromisoformat(s)


def okno(a, b):
    return max(0.0, min(b, OKNO_DO) - max(a, OKNO_OD))


# ---------------------------------------------------------------- normy (riadky odrôd)
odrody = []          # (rid, kod_odrody, parcela, odroda, ha, rha, vrchy, spody, pozn, sadzba)
rid_info = {}
for pid, p in sorted(P.items(), key=lambda x: kod(x[0])):
    for n, r in enumerate(p.get('riadky', []), 1):
        rha = r.get('radov_ha') or p.get('radov_ha')
        k = kod(pid) + chr(64 + n)
        sad = p.get('sadzba') if isinstance(p.get('sadzba'), (int, float)) else SADZBA
        odrody.append((r['id'], k, p['nazov'], r.get('odroda', ''), r.get('ha'), rha,
                       r.get('vrchy'), r.get('spody'), r.get('pozn', ''), sad))
        rid_info[r['id']] = (k, p['nazov'], r.get('odroda', ''))

# ---------------------------------------------------------------- riadky osoba × segment
recs = []
for zid, z in Z.items():
    if z.get('ukazka'):
        continue
    for sg in z.get('segmenty', []):
        if not sg.get('rid') or not sg.get('od') or not sg.get('do') or sg.get('rady') is None:
            continue
        mem = sg.get('clenovia') or z.get('strihaci', [])
        if not mem:
            continue
        for m in mem:
            recs.append(dict(den=z['datum'], os=m, rid=sg['rid'], cast=sg.get('cast', 'vrchy'), od=sg['od'], do=sg['do'],
                             h=t(sg['do']) - t(sg['od']), rady=sg['rady'] / len(mem), zaznam=zid, dvojica=len(mem) > 1))
    for x in z.get('ine', []) or []:          # iné rezy: mimo normy, ale počítajú sa do dňa (prestávka)
        for m in z.get('strihaci', []):
            recs.append(dict(den=z['datum'], os=m, rid='', cast='iné', od=x['od'], do=x['do'],
                             h=t(x['do']) - t(x['od']), rady=0, zaznam=zid, dvojica=False, pozn=x.get('poznamka', '')))
byp = collections.defaultdict(list)
for r in recs:
    byp[(r['den'], r['os'])].append(r)
for (den, _), rr in byp.items():
    iv, m = sorted((max(t(r['od']), OKNO_OD), min(t(r['do']), OKNO_DO)) for r in rr), []
    for a, b in iv:
        if b <= a:
            continue
        if m and a <= m[-1][1] + 1e-9:
            m[-1][1] = max(m[-1][1], b)
        else:
            m.append([a, b])
    v_okne = sum(b - a for a, b in m)
    gross = sum(r['h'] for r in rr)
    lunch = min(OBED_H, v_okne) if gross >= MIN_H - 1e-9 else 0.0
    s_ov = sum(okno(t(r['od']), t(r['do'])) for r in rr)
    for r in rr:
        r['obed'] = lunch * okno(t(r['od']), t(r['do'])) / s_ov if (lunch and s_ov) else 0.0
recs.sort(key=lambda r: (r['den'], r['cast'], r['os'], r['od']))

# ---------------------------------------------------------------- štýly
F = 'Arial'
fn = Font(name=F, size=10)
fb = Font(name=F, size=10, bold=True)
fh = Font(name=F, size=10, bold=True, color='FFFFFF')
ftitle = Font(name=F, size=16, bold=True, color='2D6A3E')
fsub = Font(name=F, size=10, italic=True, color='5B6A60')
fin = Font(name=F, size=10, color='0000FF')
flink = Font(name=F, size=10, color='008000')
GREEN = PatternFill('solid', fgColor='2D6A3E')
SOFT = PatternFill('solid', fgColor='E3EFE5')
YEL = PatternFill('solid', fgColor='FFFF00')
thin = Side(style='thin', color='C8D2C6')
BOT = Border(bottom=thin)
TOPB = Border(top=Side(style='medium', color='2D6A3E'))
H2 = '0.00'
PCT = '0%;-0%;-'
EUR = '#,##0.00 "€"'
DATE = 'd.m.yyyy'

wb = Workbook()


def sheet(title, headers, widths, first=False):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    if headers:
        for c, (h, w) in enumerate(zip(headers, widths), 1):
            cell = ws.cell(row=1, column=c, value=h)
            cell.font, cell.fill = fh, GREEN
            cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
            ws.column_dimensions[get_column_letter(c)].width = w
        ws.row_dimensions[1].height = 30
        ws.freeze_panes = 'A2'
    return ws


def put(ws, r, c, v, font=fn, fmt=None, fill=None, border=None, align=None):
    cell = ws.cell(row=r, column=c, value=v)
    cell.font = font
    if fmt:
        cell.number_format = fmt
    if fill:
        cell.fill = fill
    if border:
        cell.border = border
    if align:
        cell.alignment = Alignment(horizontal=align)
    return cell


# ================================================================= Prehľad (vyplní sa na konci)
wsP = sheet('Prehľad', None, None, first=True)

# ================================================================= Riadky
hdr = ['Dátum', 'Strihač', 'Rez', 'Kód', 'Parcela', 'Odroda', 'ID odrody', 'Od', 'Do', 'Hodiny hrubé', 'Obed (h)',
       'Hodiny netto', 'Rady osoby', 'Norma na 1 rad (h)', 'Hodiny podľa normy', 'Plnenie', 'Dvojica', 'Záznam', 'Poznámka']
wid = [11, 26, 8, 6, 18, 24, 9, 7, 7, 9, 8, 9, 9, 10, 10, 9, 8, 13, 22]
wsR = sheet('Riadky', hdr, wid)
for i, r in enumerate(recs, 2):
    k, par, odr = rid_info.get(r['rid'], ('', '', ''))
    put(wsR, i, 1, dden(r['den']), fmt=DATE)
    put(wsR, i, 2, r['os'])
    put(wsR, i, 3, r['cast'])
    put(wsR, i, 4, k)
    put(wsR, i, 5, par)
    put(wsR, i, 6, odr)
    put(wsR, i, 7, r['rid'])
    put(wsR, i, 8, r['od'], align='center')
    put(wsR, i, 9, r['do'], align='center')
    put(wsR, i, 10, f'=(TIMEVALUE(I{i})-TIMEVALUE(H{i}))*24', fmt=H2)
    put(wsR, i, 11, round(r['obed'], 4), font=fin, fmt='0.000')
    put(wsR, i, 12, f'=J{i}-K{i}', fmt=H2)
    put(wsR, i, 13, round(r['rady'], 4), font=fin, fmt='0.00')
    if r['cast'] in ('vrchy', 'spody'):
        col = 'I' if r['cast'] == 'vrchy' else 'J'
        put(wsR, i, 14, f'=INDEX(Normy!${col}:${col},MATCH(G{i},Normy!$A:$A,0))', font=flink, fmt='0.000')
        put(wsR, i, 15, f'=M{i}*N{i}', fmt=H2)
        put(wsR, i, 16, f'=IFERROR(O{i}/L{i},"")', fmt=PCT)
    put(wsR, i, 17, 'áno' if r['dvojica'] else '')
    put(wsR, i, 18, r['zaznam'])
    put(wsR, i, 19, r.get('pozn', ''))
NR = len(recs) + 1
wsR.auto_filter.ref = f'A1:S{NR}'
wsR['K1'].comment = Comment('Obedná prestávka 0,5 h len pri aspoň 6 h práce za deň, v čase 11:30–12:00 '
                            '(len časť okna, v ktorej osoba pracovala); odpočíta sa z riadkov, ktoré okno pokrývajú. '
                            'Vypočítané skriptom pri exporte.', 'Claude')
wsR['M1'].comment = Comment('Pri dvojici sa rady riadku formulára delia rovným dielom.', 'Claude')

# ================================================================= Normy
hdr = ['ID odrody', 'Kód', 'Parcela', 'Odroda', 'ha', 'Radov/ha', 'Vrchy h/ha', 'Spody h/ha',
       'Norma vrchy na 1 rad (h)', 'Norma spody na 1 rad (h)', 'Sadzba €/h', 'Poznámka']
wsN = sheet('Normy', hdr, [9, 6, 26, 28, 7, 9, 9, 9, 11, 11, 9, 40])
for i, o in enumerate(odrody, 2):
    rid, k, par, odr, ha, rha, vr, sp, poz, sad = o
    put(wsN, i, 1, rid)
    put(wsN, i, 2, k)
    put(wsN, i, 3, par)
    put(wsN, i, 4, odr)
    put(wsN, i, 5, ha, font=fin, fmt='0.00')
    put(wsN, i, 6, rha, font=fin, fmt='0.00')
    put(wsN, i, 7, vr if isinstance(vr, (int, float)) else None, font=fin)
    put(wsN, i, 8, sp if isinstance(sp, (int, float)) else None, font=fin)
    put(wsN, i, 9, f'=IFERROR(G{i}/F{i},"")', fmt='0.000')
    put(wsN, i, 10, f'=IFERROR(H{i}/F{i},"")', fmt='0.000')
    put(wsN, i, 11, sad, font=fin, fmt=EUR)
    put(wsN, i, 12, poz)
wsN.auto_filter.ref = f'A1:L{len(odrody) + 1}'
wsN['G1'].comment = Comment('Normy sezóny 2025-2026 z webovej evidencie. '
                            'Zmena tu prepočíta plnenie v Exceli, ale nezmení evidenciu.', 'Claude')


# ================================================================= súhrny
def summary(title, keys, keycols, keyhdr, keywid, cast_list, sumif_cols, extra_odmena=False, note=None):
    """keys: list of tuples of key values; keycols: Riadky columns matched to each key part."""
    groups = []
    for cast in cast_list:
        groups += [(cast, 'Hodiny netto'), (cast, 'Rady'), (cast, 'Hodiny podľa normy'), (cast, 'Plnenie'), (cast, 'h/rad')]
        if extra_odmena:
            groups.append((cast, 'Odmena podľa modelu'))
    ws = wb.create_sheet(title)
    nk = len(keyhdr)
    for c, (h, w) in enumerate(zip(keyhdr, keywid), 1):
        ws.column_dimensions[get_column_letter(c)].width = w
        put(ws, 2, c, h, font=fh, fill=GREEN, align='center')
        put(ws, 1, c, None, fill=GREEN)
    per = len(groups) // len(cast_list)
    for gi, cast in enumerate(cast_list):
        c0 = nk + 1 + gi * per
        ws.merge_cells(start_row=1, start_column=c0, end_row=1, end_column=c0 + per - 1)
        put(ws, 1, c0, {'spody': 'SPODÁRI (rez spodkov)', 'vrchy': 'VRCHÁRI (rez vrchov)'}[cast], font=fh, fill=GREEN, align='center')
        for j in range(per):
            ws.column_dimensions[get_column_letter(c0 + j)].width = 12
            put(ws, 2, c0 + j, groups[gi * per + j][1], font=fh, fill=GREEN, align='center')
            ws.cell(row=2, column=c0 + j).alignment = Alignment(horizontal='center', wrap_text=True)
    ws.row_dimensions[2].height = 30
    ws.freeze_panes = ws.cell(row=3, column=nk + 1)
    r = 3
    for key in keys:
        for c, v in enumerate(key, 1):
            put(ws, r, c, v, fmt=DATE if isinstance(v, dt.date) else None, border=BOT)
        crit = ','.join(f'Riadky!${kc}:${kc},{get_column_letter(c)}{r}' for c, kc in enumerate(keycols, 1))
        for gi, cast in enumerate(cast_list):
            c0 = nk + 1 + gi * per
            L = [get_column_letter(c0 + j) for j in range(per)]
            cc = f'Riadky!$C:$C,"{cast}"'
            put(ws, r, c0, f'=SUMIFS(Riadky!$L:$L,{crit},{cc})', fmt=H2, border=BOT)
            put(ws, r, c0 + 1, f'=SUMIFS(Riadky!$M:$M,{crit},{cc})', fmt='0.00', border=BOT)
            put(ws, r, c0 + 2, f'=SUMIFS(Riadky!$O:$O,{crit},{cc})', fmt=H2, border=BOT)
            put(ws, r, c0 + 3, f'=IF({L[0]}{r}>0,{L[2]}{r}/{L[0]}{r},"")', fmt=PCT, border=BOT)
            put(ws, r, c0 + 4, f'=IF({L[1]}{r}>0,{L[0]}{r}/{L[1]}{r},"")', fmt=H2, border=BOT)
            if extra_odmena:
                put(ws, r, c0 + 5, f"={L[2]}{r}*'Prehľad'!$C$6", fmt=EUR, border=BOT)
        r += 1
    last = r - 1
    put(ws, r, 1, 'SPOLU', font=fb, border=TOPB)
    for c in range(2, nk + 1):
        put(ws, r, c, None, border=TOPB)
    for gi, cast in enumerate(cast_list):
        c0 = nk + 1 + gi * per
        L = [get_column_letter(c0 + j) for j in range(per)]
        put(ws, r, c0, f'=SUM({L[0]}3:{L[0]}{last})', font=fb, fmt=H2, border=TOPB)
        put(ws, r, c0 + 1, f'=SUM({L[1]}3:{L[1]}{last})', font=fb, fmt='0.00', border=TOPB)
        put(ws, r, c0 + 2, f'=SUM({L[2]}3:{L[2]}{last})', font=fb, fmt=H2, border=TOPB)
        put(ws, r, c0 + 3, f'=IF({L[0]}{r}>0,{L[2]}{r}/{L[0]}{r},"")', font=fb, fmt=PCT, border=TOPB)
        put(ws, r, c0 + 4, f'=IF({L[1]}{r}>0,{L[0]}{r}/{L[1]}{r},"")', font=fb, fmt=H2, border=TOPB)
        if extra_odmena:
            put(ws, r, c0 + 5, f'=SUM({L[5]}3:{L[5]}{last})', font=fb, fmt=EUR, border=TOPB)
    if note:
        put(ws, r + 2, 1, note, font=fsub)
    return ws, r


dni = sorted({r['den'] for r in recs})
summary('Po dňoch', [(dden(d),) for d in dni], ['A'], ['Dátum'], [12], ['spody', 'vrchy'], None,
        note='Plnenie = hodiny podľa normy ÷ hodiny netto (nad 100 % je rýchlejšie ako norma). Vrchári a spodári majú iné normy, preto sú osobitne.')
used = [o for o in odrody if any(r['rid'] == o[0] for r in recs)]
summary('Po odrodách', [(o[0], o[1], o[2], o[3]) for o in used], ['G'], ['ID odrody', 'Kód', 'Parcela', 'Odroda'],
        [9, 6, 18, 24], ['spody', 'vrchy'], None)
osoby = sorted({r['os'] for r in recs if r['cast'] in ('vrchy', 'spody')}, key=lambda s: s.lower())
summary('Po osobách', [(o,) for o in osoby], ['B'], ['Strihač'], [26], ['spody', 'vrchy'], None, extra_odmena=True,
        note='Odmena podľa modelu = sadzba × hodiny podľa normy (= hodiny × sadzba × plnenie), bez odvodov a dane. '
             'Je orientačná – záväzná odmena je v evidencii (list Schválené dni).')

# ================================================================= Záznamy (surové z evidencie)
hdr = ['Záznam', 'Dátum', 'Strihači v zázname', 'Úsek', 'Rez', 'Kód', 'Parcela', 'Odroda', 'Od', 'Do', 'Rady (spolu)',
       'Členovia úseku', 'Overené', 'Zdroj', 'Poznámka', 'Vytvorené']
wsZ = sheet('Záznamy', hdr, [14, 11, 34, 6, 8, 6, 18, 24, 7, 7, 9, 26, 8, 8, 30, 20])
r = 2
for zid, z in sorted(Z.items(), key=lambda x: (x[1].get('datum', ''), x[0])):
    if z.get('ukazka'):
        continue
    items = [('seg', s) for s in z.get('segmenty', [])] + [('ine', x) for x in (z.get('ine') or [])]
    for n, (kind, s) in enumerate(items, 1):
        k, par, odr = rid_info.get(s.get('rid', ''), ('', '', ''))
        vals = [zid, dden(z['datum']), ', '.join(z.get('strihaci', [])), n, s.get('cast', '') if kind == 'seg' else 'iné',
                k, par, odr, s.get('od'), s.get('do'), s.get('rady') if kind == 'seg' else None,
                ', '.join(s.get('clenovia') or []), 'áno' if z.get('overene') else 'nie', z.get('zdroj', ''),
                z.get('poznamka', '') or (s.get('poznamka', '') if kind == 'ine' else ''), z.get('vytvorene', '')]
        for c, v in enumerate(vals, 1):
            put(wsZ, r, c, v, fmt=DATE if c == 2 else ('0.00' if c == 11 else None))
        r += 1
wsZ.auto_filter.ref = f'A1:P{r - 1}'

# ================================================================= Schválené dni
hdr = ['Dátum', 'Stav', 'Schválené (UTC)', 'Strihač', 'Hodiny', 'Plnenie', 'Výkonnostná hodinovka €/h', 'Odmena €', 'Sadzba €/h za 100 %']
wsD = sheet('Schválené dni', hdr, [11, 11, 20, 26, 9, 9, 13, 11, 12])
r = 2
for d, x in sorted(DNI.items()):
    od = x.get('odmena') or {}
    rows = od.get('riadky') or [dict(meno=v['meno'], hodiny=v['hodiny'], plnenie=v.get('plnenie')) for v in x.get('vysledky', [])]
    for v in rows:
        vals = [dden(d), 'odmena vypočítaná' if od else 'schválený', x.get('schvalene', ''), v['meno'], v.get('hodiny'),
                v.get('plnenie'), v.get('hodinovka'), v.get('odmena'), od.get('sadzba_default')]
        for c, val in enumerate(vals, 1):
            put(wsD, r, c, val, fmt={1: DATE, 5: H2, 6: PCT, 7: EUR, 8: EUR, 9: EUR}.get(c))
        r += 1
if r == 2:
    put(wsD, 2, 1, 'Zatiaľ nie je schválený žiadny deň.', font=fsub)
else:
    put(wsD, r + 1, 1, 'Snímka zo schválenia v evidencii (stav v čase schválenia; dni schválené pred 18. 12. 2026 počítali obed po starom).', font=fsub)
wsD.auto_filter.ref = f'A1:I{max(r - 1, 2)}'

# ================================================================= Strihači
wsS = sheet('Strihači', ['ID', 'Meno', 'Aktívny', 'Pridaný', 'Kód v4'], [8, 30, 9, 22, 8])
for i, (sid, s) in enumerate(sorted(S.items()), 2):
    put(wsS, i, 1, sid)
    put(wsS, i, 2, s.get('meno'))
    put(wsS, i, 3, 'nie' if s.get('aktivny') is False else 'áno')
    put(wsS, i, 4, s.get('pridany', ''))
    put(wsS, i, 5, s.get('kod_v4', ''))

# ================================================================= Prehľad
ws = wsP
ws.column_dimensions['A'].width = 3
ws.column_dimensions['B'].width = 34
for c in 'CDEFG':
    ws.column_dimensions[c].width = 15
put(ws, 1, 2, 'Danubius Fruct s.r.o. · zimný rez jadrovín', font=ftitle)
put(ws, 2, 2, 'Master archív sezóny 2025-2026 – export z webovej evidencie, súhrny sa prepočítavajú vzorcami.', font=fsub)
now = dt.datetime.now(dt.timezone(dt.timedelta(hours=1))).strftime('%d.%m.%Y %H:%M')
info = [('Export urobený', now + ' (SEČ)'), ('Obdobie', f"{dden(dni[0]).strftime('%d.%m.%Y')} – {dden(dni[-1]).strftime('%d.%m.%Y')}" if dni else '–'),
        ('Sadzba €/h pri 100 % plnení', SADZBA), ('Záznamov v evidencii', sum(1 for z in Z.values() if not z.get('ukazka'))),
        ('Schválené dni', ', '.join(dden(d).strftime('%d.%m.') for d in sorted(DNI)) or 'žiadny')]
for i, (k, v) in enumerate(info, 4):
    put(ws, i, 2, k, font=fb)
    c = put(ws, i, 3, v, font=fin if i == 6 else fn, fmt=EUR if i == 6 else None, align='left')
    if i == 6:
        c.fill = YEL
        c.comment = Comment('Sadzba z evidencie (nastavenia). Zmena tu prepočíta odmenu podľa modelu v liste Po osobách.', 'Claude')

r0 = 11
for c, h in enumerate(['', 'Hodiny netto', 'Rady', 'Hodiny podľa normy', 'Plnenie', 'h/rad'], 2):
    put(ws, r0, c, h, font=fh, fill=GREEN, align='center')
for j, (lab, crit) in enumerate([('Spodári (rez spodkov)', '"spody"'), ('Vrchári (rez vrchov)', '"vrchy"'), ('Spolu (orientačne)', None)], 1):
    rr = r0 + j
    put(ws, rr, 2, lab, font=fb, border=BOT)
    if crit:
        put(ws, rr, 3, f'=SUMIFS(Riadky!$L:$L,Riadky!$C:$C,{crit})', fmt=H2, border=BOT)
        put(ws, rr, 4, f'=SUMIFS(Riadky!$M:$M,Riadky!$C:$C,{crit})', fmt='0.00', border=BOT)
        put(ws, rr, 5, f'=SUMIFS(Riadky!$O:$O,Riadky!$C:$C,{crit})', fmt=H2, border=BOT)
    else:
        put(ws, rr, 3, f'=C{r0 + 1}+C{r0 + 2}', font=fb, fmt=H2, border=TOPB)
        put(ws, rr, 4, f'=D{r0 + 1}+D{r0 + 2}', font=fb, fmt='0.00', border=TOPB)
        put(ws, rr, 5, f'=E{r0 + 1}+E{r0 + 2}', font=fb, fmt=H2, border=TOPB)
    put(ws, rr, 6, f'=IF(C{rr}>0,E{rr}/C{rr},"")', font=fb, fmt=PCT, border=BOT)
    put(ws, rr, 7, f'=IF(D{rr}>0,C{rr}/D{rr},"")', fmt=H2, border=BOT)

notes = [
    'Ako čítať',
    'Plnenie = hodiny podľa normy ÷ hodiny netto. Nad 100 % je rýchlejšie ako norma. h/rad = hodiny netto na 1 rad.',
    'Norma na 1 rad = norma (vrchy alebo spody, h/ha) ÷ radov na ha danej odrody (list Normy).',
    'Obedná prestávka 0,5 h len pri aspoň 6 h práce za deň, v čase 11:30–12:00 (kto v tom čase nepracoval, nemá ju).',
    'Pri dvojici sa rady delia rovným dielom, hodiny sa počítajú obom. Iné rezy sú mimo normy (rez „iné“ v liste Riadky).',
    'Zdroj pravdy je webová evidencia (dobryjezko.github.io/evidencia-jadroviny). Tento súbor sa pri každej aktualizácii prepíše –',
    'vlastné poznámky a úpravy si rob v kópii alebo v inom súbore, inak sa stratia. Modré čísla sú vstupy, čierne vzorce.',
    'Listy: Po dňoch · Po odrodách · Po osobách (s orientačnou odmenou) · Riadky (osoba × úsek) · Normy · Záznamy (surové) · Schválené dni · Strihači.',
]
for i, n in enumerate(notes):
    put(ws, r0 + 6 + i, 2, n, font=fb if i == 0 else fn)

for w in wb.worksheets:
    w.sheet_view.showGridLines = w.title not in ('Prehľad',)
    w.sheet_properties.tabColor = '2D6A3E' if w.title == 'Prehľad' else None
wb.save(OUT)
print('OK', OUT, 'riadkov', len(recs), 'odrôd', len(odrody), 'dní', len(dni))
