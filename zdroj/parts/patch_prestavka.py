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
