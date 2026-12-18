# Úprava výpočtu obednej prestávky (Jozef 18. 12. 2026):
# prestávka sa odpočíta len ak strihač v daný deň odpracoval aspoň 6 h (súčet od–do),
# a to v okne 11:30–12:00 – len tú časť okna, v ktorej pracoval; odpočíta sa z úsekov, ktoré okno pokrývajú.
R = []
R.append(("""        var o = { z: z, s: s, i: i, members: members, dur: dur, warn: [] };""",
"""        var o = { z: z, s: s, i: i, members: members, dur: dur, a: a, b: b, warn: [] };"""))
R.append(("""    var br = isNum(S.nast.prestavka_h) ? S.nast.prestavka_h : 0, factor = new Map();
    gross.forEach(function(g, k){ factor.set(k, g > 0 ? Math.max(0, g - br) / g : 0); });""",
"""    /* obedná prestávka: okno 11:30–12:00, len pri aspoň 6 h práce za deň */
    var br = isNum(S.nast.prestavka_h) ? S.nast.prestavka_h : 0, factor = new Map(), W0 = 11.5, W1 = 12, MINH = 6;
    function ovW(a, b){ return (a === null || b === null || !(b > a)) ? 0 : Math.max(0, Math.min(b, W1) - Math.max(a, W0)); }
    var ivs = new Map();
    function addIv(k, a, b){ if (a === null || b === null || !(b > a)) return; var l = ivs.get(k) || []; l.push([a, b]); ivs.set(k, l); }
    segs.forEach(function(o){ o.members.forEach(function(m){ addIv(nameKey(m), o.a, o.b); }); });
    zs.forEach(function(z){ (z.ine || []).forEach(function(x){ (z.strihaci || []).forEach(function(m){ addIv(nameKey(m), th(x.od), th(x.do)); }); }); });
    var brk = new Map(), ovSum = new Map();
    gross.forEach(function(g, k){
      var l = (ivs.get(k) || []).map(function(v){ return [Math.max(v[0], W0), Math.min(v[1], W1)]; }).filter(function(v){ return v[1] > v[0]; }).sort(function(p, q){ return p[0] - q[0]; });
      var u = 0, cs = null, ce = null; l.forEach(function(v){ if (cs === null || v[0] > ce){ if (cs !== null) u += ce - cs; cs = v[0]; ce = v[1]; } else ce = Math.max(ce, v[1]); }); if (cs !== null) u += ce - cs;
      var s = 0; (ivs.get(k) || []).forEach(function(v){ s += ovW(v[0], v[1]); });
      brk.set(k, g >= MINH - 1e-9 ? Math.min(br, u) : 0); ovSum.set(k, s);
    });
    segs.forEach(function(o){
      o.netH = {};
      o.members.forEach(function(m){ var k = nameKey(m), b0 = brk.get(k) || 0, s = ovSum.get(k) || 0; o.netH[k] = Math.max(0, o.dur - (b0 > 0 && s > 0 ? b0 * ovW(o.a, o.b) / s : 0)); });
    });
    gross.forEach(function(g, k){ factor.set(k, g > 0 ? Math.max(0, g - (brk.get(k) || 0)) / g : 0); });"""))
R.append(("""      var ph = 0; o.members.forEach(function(m){ ph += o.dur * factor.get(nameKey(m)); });""",
"""      var ph = 0; o.members.forEach(function(m){ ph += segH(o, nameKey(m)); });"""))
R.append(("""        var k = nameKey(m), h = o.dur * factor.get(k);""",
"""        var k = nameKey(m), h = segH(o, k);"""))
R.append(("""          var hm = o.dur * (fct.get(nameKey(m)) || 0); h += hm;""",
"""          var hm = segH(o, nameKey(m)); h += hm;"""))
R.append(("""        var hm = o.dur * (fct.get(k) || 0), ph = o.personH || 0;""",
"""        var hm = segH(o, k), ph = o.personH || 0;"""))
R.append(("""          var h = o.dur * (fct.get(k) || 0), n = o.members.length, rd = isNum(o.s.rady) ? o.s.rady / n : null;""",
"""          var h = segH(o, k), n = o.members.length, rd = isNum(o.s.rady) ? o.s.rady / n : null;"""))
R.append(("""  function calcDay(d, onlyPid, onlyRid){""",
"""  /* hodiny netto osoby k na úseku (po prestávke) */
  function segH(o, k){ return o && o.netH && isNum(o.netH[k]) ? o.netH[k] : 0; }
  function calcDay(d, onlyPid, onlyRid){"""))
R.append(("""Hodiny sú po odpočítaní obednej prestávky (' + fmtN(isNum(S.nast.prestavka_h) ? S.nast.prestavka_h : 0, 1) + ' h na osobu a deň)""",
"""Hodiny sú po odpočítaní obednej prestávky (' + fmtN(isNum(S.nast.prestavka_h) ? S.nast.prestavka_h : 0, 1) + ' h v čase 11:30–12:00, len pri aspoň 6 h práce za deň)"""))
R.append(("""Obedná prestávka (h na osobu a deň)<input""", """Obedná prestávka (h, 11:30–12:00, od 6 h práce)<input"""))
# Premenovanie stĺpca (Jozef 18. 12. 2026)
R.append(("""'Norma teraz h/ha', 'Norma podľa skutočnosti h/ha']""", """'Norma teraz h/ha', 'Skutočne odpracované h/ha']"""))
R.append(("""Stĺpec „Norma podľa skutočnosti“ je""", """Stĺpec „Skutočne odpracované h/ha“ je"""))
R.append(("""Percento pri norme podľa skutočnosti ukazuje""", """Percento pri skutočne odpracovaných h/ha ukazuje"""))
# Čistá mzda/h vrátane 1 € príplatku (Jozef 18. 12. 2026) – vyplaty/cm {mapa: {kľúč mena: €/h}}
R.append(("""  function vyMap(){ var d = S.vyplaty.get('mena'); return d && d.mapa ? d.mapa : {}; }""",
"""  function vyMap(){ var d = S.vyplaty.get('mena'); return d && d.mapa ? d.mapa : {}; }
  function cmMap(){ var d = S.vyplaty.get('cm'); return d && d.mapa ? d.mapa : {}; }
  function cmOf(meno){ var v = cmMap()[nameKey(meno)]; return isNum(v) ? v : null; }"""))
R.append((""".prow{display:grid;grid-template-columns:minmax(78px,140px) minmax(28px,1fr) 46px 40px 48px 70px 62px;""",
""".prow{display:grid;grid-template-columns:minmax(78px,140px) minmax(28px,1fr) 46px 40px 48px 70px 62px 52px;"""))
R.append(("""@media (max-width:520px){.prow{grid-template-columns:minmax(0,1fr) 36px 30px 34px 60px 46px;gap:4px;font-size:12px}""",
"""@media (max-width:520px){.prow{grid-template-columns:minmax(0,1fr) 36px 28px 30px 54px 44px 32px;gap:3px;font-size:11.5px}"""))
R.append(("""sc.style.gridTemplateColumns = 'minmax(78px,140px) minmax(28px,1fr) 46px 40px 48px 70px 62px';""",
"""sc.style.gridTemplateColumns = 'minmax(78px,140px) minmax(28px,1fr) 46px 40px 48px 70px 62px 52px';"""))
R.append(("""['Strihač', '', 'Plnenie', 'Rady', 'Hod.', odLab, '€/h'].forEach(function(t){ hd.appendChild(el('span', null, t)); }); col.appendChild(hd);""",
"""['Strihač', '', 'Plnenie', 'Rady', 'Hod.', odLab, '€/h', 'ČM/h'].forEach(function(t){ var sp = el('span', null, t); if (t === 'ČM/h') sp.title = 'Čistá mzda/h vrátane 1 € príplatku'; hd.appendChild(sp); }); col.appendChild(hd);"""))
R.append(("""            row.appendChild(inp);
          }
          col.appendChild(row);""",
"""            row.appendChild(inp);
          }
          (function(){
            var cmv = null, eff = o.e !== null && p.hodiny > 0 ? o.e / p.hodiny : null;
            if (cls){ var sh = 0, sw = 0; gl.forEach(function(q){ var v = cmOf(q.meno); if (v !== null && q.hodiny > 0){ sh += q.hodiny; sw += v * q.hodiny; } }); cmv = sh > 0 ? sw / sh : null; }
            else cmv = cmOf(p.meno);
            var cs = el('span', 'cmh', cmv === null ? '–' : fmtN(cmv, 2));
            if (cmv !== null && eff !== null){ var df = eff - cmv; cs.style.color = df >= -0.005 ? 'var(--good)' : 'var(--low)'; cs.style.fontWeight = '600';
              cs.title = 'Čistá mzda/h vrátane 1 € príplatku: ' + fmtN(cmv, 2) + ' €/h' + (cls ? ' (priemer podľa hodín)' : '') + '. Výkon: ' + fmtN(eff, 2) + ' €/h (' + (df >= 0 ? '+' : '') + fmtN(df, 2) + ' €/h).'; }
            else cs.title = cmv === null ? 'Čistá mzda/h vrátane 1 € príplatku nie je zadaná (záložka Výplaty).' : 'Čistá mzda/h vrátane 1 € príplatku: ' + fmtN(cmv, 2) + ' €/h';
            row.appendChild(cs);
          })();
          col.appendChild(row);"""))
R.append(("""        + ' „!“ = časť hodín bez normy, za ňu odmena nie je.""",
"""        + ' ČM/h = čistá mzda/h vrátane 1 € príplatku (bežná hodinová mzda; zadáva sa v záložke Výplaty) – zelená, ak výkon €/h je aspoň taký, červená, ak je nižší.'
        + ' „!“ = časť hodín bez normy, za ňu odmena nie je."""))
# Výplaty: stĺpec so zadávaním
R.append(("""    var ae = document.activeElement; if (ae && ae.classList && ae.classList.contains('vyn') && body.contains(ae)) return;""",
"""    var ae = document.activeElement; if (ae && ae.classList && (ae.classList.contains('vyn') || ae.classList.contains('vycm')) && body.contains(ae)) return;"""))
R.append(("""    ['#', 'Meno na listine', 'Dni', 'Rady', 'Hod. netto', 'Plnenie', '€/h priemer', 'Výplata netto', 'Stav', ''].forEach(function(x){ hr.appendChild(el('th', null, x)); });""",
"""    ['#', 'Meno na listine', 'Dni', 'Rady', 'Hod. netto', 'Plnenie', '€/h priemer', 'Čistá mzda/h vč. 1 € príplatku', 'Výplata netto', 'Stav', ''].forEach(function(x){ hr.appendChild(el('th', null, x)); });"""))
R.append(("""      tr.appendChild(el('td', null, P.h > 0 ? fmtN(P.e / P.h, 2) : '–'));
      tr.appendChild(el('td', 'eur', fmtN(P.e, 2) + ' €'));""",
"""      tr.appendChild(el('td', null, P.h > 0 ? fmtN(P.e / P.h, 2) : '–'));
      (function(){
        var cv = null; P.origList.forEach(function(o){ var v = cmOf(o); if (v !== null && cv === null) cv = v; });
        var cc = el('td'), ci = el('input', 'vycm'); ci.type = 'text'; ci.setAttribute('inputmode', 'decimal'); ci.value = cv === null ? '' : dispNum(cv); ci.placeholder = '–';
        ci.dataset.orig = JSON.stringify(P.origList); ci.setAttribute('aria-label', 'Čistá mzda/h vrátane 1 € príplatku – ' + P.meno);
        ci.title = 'Čistá mzda/h vrátane 1 € príplatku (€/h). Zobrazuje sa v prehľade dňa vedľa výkonu. Prázdne = nezadané.';
        ci.style.cssText = 'width:64px;text-align:right;font:inherit;padding:2px 6px;border:1px solid var(--line);border-radius:6px;background:var(--bg);color:var(--fg)';
        if (cv !== null && P.h > 0){ var df = P.e / P.h - cv; ci.style.borderColor = df >= -0.005 ? 'var(--good)' : 'var(--low)'; }
        cc.appendChild(ci); tr.appendChild(cc);
      })();
      tr.appendChild(el('td', 'eur', fmtN(P.e, 2) + ' €'));"""))
R.append(("""        s2.appendChild(el('td', null, x.h > 0 ? fmtN(x.e / x.h, 2) + (x.ov !== null ? ' ✎' : '') : '–')); s2.appendChild(el('td', null, fmtN(x.e, 2) + ' €'));""",
"""        s2.appendChild(el('td', null, x.h > 0 ? fmtN(x.e / x.h, 2) + (x.ov !== null ? ' ✎' : '') : '–')); s2.appendChild(el('td')); s2.appendChild(el('td', null, fmtN(x.e, 2) + ' €'));"""))
R.append(("""    tt.appendChild(el('td', null, T.h > 0 ? fmtN(T.e / T.h, 2) : '–')); tt.appendChild(el('td', null, fmtN(T.e, 2) + ' €'));""",
"""    tt.appendChild(el('td', null, T.h > 0 ? fmtN(T.e / T.h, 2) : '–')); tt.appendChild(el('td')); tt.appendChild(el('td', null, fmtN(T.e, 2) + ' €'));"""))
R.append(("""      S.vyplaty.set('mena', doc); queue('vmena', function(){ return db.doc('vyplaty/mena').set(doc); }); renderVyp(); }
  });
  $('#viewVyp').addEventListener('keydown', function(e){ if (e.key === 'Enter' && e.target.classList.contains('vyn')) e.target.blur(); });""",
"""      S.vyplaty.set('mena', doc); queue('vmena', function(){ return db.doc('vyplaty/mena').set(doc); }); renderVyp(); }
    if (t.classList.contains('vycm')){ if (!db) return; var orig2 = JSON.parse(t.dataset.orig || '[]'), pn = parseNum(t.value); t.blur();
      if (!pn.ok || (pn.v !== null && (pn.v < 0 || pn.v > 100))){ renderVyp(); return; }
      var doc2 = { mapa: Object.assign({}, cmMap()) };
      orig2.forEach(function(o){ if (pn.v === null) delete doc2.mapa[nameKey(o)]; else doc2.mapa[nameKey(o)] = Math.round(pn.v * 100) / 100; });
      S.vyplaty.set('cm', doc2); queue('vcm', function(){ return db.doc('vyplaty/cm').set(doc2); }); renderVyp(); }
  });
  $('#viewVyp').addEventListener('keydown', function(e){ if (e.key === 'Enter' && (e.target.classList.contains('vyn') || e.target.classList.contains('vycm'))) e.target.blur(); });"""))
R.append((""".prow input.eurh{font-size:12px;padding:2px 4px;height:28px}""", """.prow input.eurh{font-size:11.5px;padding:1px 3px;height:28px}"""))
# Bilancia: ľudia pri parcelách a osobné bilancie (Jozef 18. 12. 2026)
R.append(("""  var BL = { od: '', do: '', schv: false, init: false, closed: new Set() };""",
"""  var BL = { od: '', do: '', schv: false, init: false, closed: new Set(), ppl: new Set() };"""))
R.append(("""        if (!A){ A = { vrchy: blank(), spody: blank() }; agg.set(o.s.rid, A); }""",
"""        if (!A){ A = { vrchy: blank(), spody: blank(), os: new Map() }; agg.set(o.s.rid, A); }"""))
R.append(("""          var hm = segH(o, nameKey(m)); h += hm;
          var ov = eurhOf(d, m);
          if (ov !== null) e += hm * ov;
          else if (o.normH !== null && ph > 0 && o.info.rate !== null) e += o.info.rate * o.normH * hm / ph;
        });""",
"""          var hm = segH(o, nameKey(m)); h += hm;
          var ov = eurhOf(d, m), em = 0;
          if (ov !== null) em = hm * ov;
          else if (o.normH !== null && ph > 0 && o.info.rate !== null) em = o.info.rate * o.normH * hm / ph;
          e += em;
          var P = A.os.get(m); if (!P){ P = { vrchy: blank(), spody: blank(), dni: new Set() }; A.os.set(m, P); }
          var PX = P[c], nm = o.members.length || 1; PX.h += hm; PX.rady += rady / nm; PX.e += em; P.dni.add(d);
          if (o.normH !== null){ PX.normH += o.normH / nm; PX.hn += hm; }
        });"""))
R.append(("""      cells(el('tr'), nb, ha, x.celk, x.v, 'pp');
      if (!open) return;
      p.riadky.forEach(function(rw, i){
        var A = B.agg.get(rw.id); if (!A) return;
        var rh = rhOf(p, rw), celk = isNum(rw.ha) && rh > 0 ? rw.ha * rh : 0;
        cells(el('tr'), '   ' + String.fromCharCode(65 + i) + ' ' + (rw.odroda || ''), rw.ha, celk, A);
      });
    });
    cells(el('tr'), 'Spolu všetky parcely', gha, gcel, gtot, 'tot');
    t.appendChild(tb); wrap.appendChild(t);
    var pn = el('div', 'panel'); pn.appendChild(wrap); body.appendChild(pn);""",
"""      cells(el('tr'), nb, ha, x.celk, x.v, 'pp');
      if (!open) return;
      var pp = new Map();
      p.riadky.forEach(function(rw, i){
        var A = B.agg.get(rw.id); if (!A) return;
        var rh = rhOf(p, rw), celk = isNum(rw.ha) && rh > 0 ? rw.ha * rh : 0;
        cells(el('tr'), '   ' + String.fromCharCode(65 + i) + ' ' + (rw.odroda || ''), rw.ha, celk, A);
        A.os.forEach(function(P, m){ var Q = pp.get(m); if (!Q){ Q = { vrchy: { h: 0, rady: 0, normH: 0, hn: 0, e: 0 }, spody: { h: 0, rady: 0, normH: 0, hn: 0, e: 0 }, dni: new Set() }; pp.set(m, Q); }
          ['vrchy', 'spody'].forEach(function(c){ ['h', 'rady', 'normH', 'hn', 'e'].forEach(function(f){ Q[c][f] += P[c][f]; }); }); P.dni.forEach(function(d){ Q.dni.add(d); }); });
      });
      var po = BL.ppl.has(p.id), pb = el('button', 'ex', (po ? '▾ ' : '▸ ') + 'Ľudia na parcele (' + pp.size + ')'); pb.type = 'button'; pb.dataset.blppl = p.id;
      var tr0 = el('tr', 'plh'), c0 = el('td'); c0.colSpan = 13; c0.appendChild(pb); tr0.appendChild(c0); tb.appendChild(tr0);
      if (po) Array.from(pp.entries()).sort(function(a, b){ return (b[1].vrchy.h + b[1].spody.h) - (a[1].vrchy.h + a[1].spody.h); }).forEach(function(x){
        var nm = el('span', 'pnm'); nm.appendChild(document.createTextNode(x[0])); nm.appendChild(el('small', null, ' · ' + x[1].dni.size + ' d.'));
        cells(el('tr'), nm, null, 0, x[1], 'prs');
      });
    });
    cells(el('tr'), 'Spolu všetky parcely', gha, gcel, gtot, 'tot');
    t.appendChild(tb); wrap.appendChild(t);
    var pn = el('div', 'panel'); pn.appendChild(wrap); body.appendChild(pn);
    /* osobné bilancie za obdobie (všetky parcely) */
    var osAll = new Map();
    B.agg.forEach(function(A, rid){ A.os.forEach(function(P, m){ var Q = osAll.get(m); if (!Q){ Q = { vrchy: { h: 0, rady: 0, normH: 0, hn: 0, e: 0 }, spody: { h: 0, rady: 0, normH: 0, hn: 0, e: 0 }, dni: new Set(), par: new Set() }; osAll.set(m, Q); }
      ['vrchy', 'spody'].forEach(function(c){ ['h', 'rady', 'normH', 'hn', 'e'].forEach(function(f){ Q[c][f] += P[c][f]; }); }); P.dni.forEach(function(d){ Q.dni.add(d); }); var pa = S.parcely.get(rid.split('-')[0]); Q.par.add(pa ? pa.nazov : rid.split('-')[0]); }); });
    if (osAll.size){
      body.appendChild(el('h3', 'blh', 'Osobné bilancie za obdobie'));
      var w2 = el('div', 'vkwrap'), t2 = el('table', 'vkt blt blo'), th2 = el('thead'), g1 = el('tr'), g2 = el('tr');
      hc(g1, '', null, 3); hc(g1, 'Vrchy', 'grp sep', 4); hc(g1, 'Spody', 'grp sep', 4); hc(g1, 'Spolu', 'grp sep', 2);
      ['Strihač', 'Dni', 'Parcely'].forEach(function(x){ hc(g2, x); });
      ['Rady', 'Hotovo', 'Hod.', 'Plnenie'].forEach(function(x, i){ hc(g2, x, i === 0 ? 'sep' : null); });
      ['Rady', 'Hotovo', 'Hod.', 'Plnenie'].forEach(function(x, i){ hc(g2, x, i === 0 ? 'sep' : null); });
      hc(g2, 'Hod.', 'sep'); hc(g2, 'Odmena*');
      th2.appendChild(g1); th2.appendChild(g2); t2.appendChild(th2);
      var tbSave = tb; tb = el('tbody');
      Array.from(osAll.entries()).sort(function(a, b){ var pa = a[1], pb2 = b[1], la = (pa.vrchy.hn + pa.spody.hn) > 0 ? (pa.vrchy.normH + pa.spody.normH) / (pa.vrchy.hn + pa.spody.hn) : -1, lb = (pb2.vrchy.hn + pb2.spody.hn) > 0 ? (pb2.vrchy.normH + pb2.spody.normH) / (pb2.vrchy.hn + pb2.spody.hn) : -1; return lb - la; }).forEach(function(x){
        var tr = el('tr'); cells(tr, x[0], null, 0, x[1]);
        tr.cells[1].textContent = String(x[1].dni.size); tr.cells[2].textContent = Array.from(x[1].par).join(', '); tr.cells[2].className = 'pars';
      });
      t2.appendChild(tb); tb = tbSave; w2.appendChild(t2);
      var pn2 = el('div', 'panel'); pn2.appendChild(w2); body.appendChild(pn2);
    }"""))
R.append((""".blt tr.tot td{font-weight:800;border-top:2px solid var(--fg);background:transparent}""",
""".blt tr.tot td{font-weight:800;border-top:2px solid var(--fg);background:transparent}
.blt tr.plh td{padding:4px 8px 4px 22px;font-size:13px;color:var(--accent)}
.blt tr.prs td{font-size:13px;color:var(--muted)}
.blt tr.prs td:first-child{padding-left:30px;color:var(--fg)}
.blt .pnm small{color:var(--muted)}
.blt td.pars{font-size:12px;color:var(--muted);max-width:200px;white-space:normal}
.blh{margin:18px 0 8px;font-size:16px}"""))
R.append(("""    else if (b.dataset.blp){ if (BL.closed.has(b.dataset.blp)) BL.closed.delete(b.dataset.blp); else BL.closed.add(b.dataset.blp); }""",
"""    else if (b.dataset.blp){ if (BL.closed.has(b.dataset.blp)) BL.closed.delete(b.dataset.blp); else BL.closed.add(b.dataset.blp); }
    else if (b.dataset.blppl){ if (BL.ppl.has(b.dataset.blppl)) BL.ppl.delete(b.dataset.blppl); else BL.ppl.add(b.dataset.blppl); }"""))
