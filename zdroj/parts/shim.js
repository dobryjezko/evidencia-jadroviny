/* Externá verzia: prihlásenie a databáza cez Firebase.
   Stránka evidencie volá window.claude.use('db' | 'downloads'); tu sa tieto volania napájajú na Firebase. */
(function(){
  'use strict';
  var CFG = window.FIREBASE_CONFIG;
  var ROLES = { admin: 'správca', zapisovatel: 'zapisovateľ', citatel: 'čitateľ', citatel_mzdy: 'čitateľ (aj mzdy)', zablokovany: 'zablokovaný' };
  var MONEY_ROLES = { admin: 1, zapisovatel: 1, citatel_mzdy: 1 };
  var MONEY_COLS = { mzdy: 1, vyplaty: 1, odmeny: 1 };
  window.EV_ROLES = ROLES;

  var app = firebase.initializeApp(CFG);
  var auth = firebase.auth(); auth.languageCode = 'sk';
  var fs = firebase.firestore();
  window.EV = { app: app, auth: auth, fs: fs, ctx: null };

  var readyResolve, READY = new Promise(function(r){ readyResolve = r; });
  function $(s){ return document.querySelector(s); }
  function show(id){ ['gWait', 'gLogin', 'gInit', 'gNoAccess'].forEach(function(x){ $('#' + x).hidden = x !== id; }); }
  function msg(id, t){ var m = $('#' + id); m.textContent = t || ''; m.hidden = !t; }
  function errText(e){
    var c = e && e.code ? String(e.code).replace('auth/', '') : '';
    var map = {
      'invalid-credential': 'Nesprávny e-mail alebo heslo.', 'wrong-password': 'Nesprávny e-mail alebo heslo.', 'user-not-found': 'Nesprávny e-mail alebo heslo.',
      'invalid-email': 'E-mail nie je platný.', 'too-many-requests': 'Príliš veľa pokusov. Skúste to o chvíľu.', 'weak-password': 'Heslo je príliš slabé (aspoň 8 znakov).',
      'email-already-in-use': 'Tento e-mail už má účet.', 'network-request-failed': 'Chyba siete. Skontrolujte pripojenie.', 'permission-denied': 'Na túto akciu nemáte oprávnenie.'
    };
    return map[c] || ('Chyba: ' + (c || (e && e.message) || e));
  }

  /* ---------- prihlásenie ---------- */
  $('#gForm').addEventListener('submit', function(ev){
    ev.preventDefault(); msg('gMsg', 'Prihlasujem…');
    auth.signInWithEmailAndPassword($('#gEmail').value.trim(), $('#gPw').value).then(function(){ msg('gMsg', ''); }, function(e){ msg('gMsg', errText(e)); });
  });
  $('#gForgot').addEventListener('click', function(){
    var em = $('#gEmail').value.trim(); if (!em){ msg('gMsg', 'Najprv vyplňte e-mail.'); return; }
    auth.sendPasswordResetEmail(em).then(function(){ msg('gMsg', 'Ak účet existuje, na ' + em + ' prišiel odkaz na nastavenie hesla.'); }, function(e){ msg('gMsg', errText(e)); });
  });
  $('#gSetupForm').addEventListener('submit', function(ev){
    ev.preventDefault(); msg('gMsg', 'Vytváram účet…');
    auth.createUserWithEmailAndPassword($('#gsEmail').value.trim(), $('#gsPw').value).then(function(){ msg('gMsg', ''); }, function(e){ msg('gMsg', errText(e)); });
  });
  document.addEventListener('click', function(e){ if (e.target.closest('[data-logout]')) auth.signOut().then(function(){ location.reload(); }); });
  $('#gInitBtn').addEventListener('click', function(){
    var u = auth.currentUser; if (!u) return;
    var b = fs.batch();
    b.set(fs.doc('users/' + u.uid), { email: u.email, meno: $('#gInitName').value.trim() || u.email, rola: 'admin', vytvorene: new Date().toISOString() });
    b.set(fs.doc('system/init'), { admin: u.uid, vytvorene: new Date().toISOString() });
    msg('gInitMsg', 'Nastavujem…');
    b.commit().then(function(){ location.reload(); }, function(e){ msg('gInitMsg', errText(e)); });
  });

  var started = false;
  auth.onAuthStateChanged(function(u){
    if (!u){ if (started){ location.reload(); return; } show('gLogin'); return; }
    if (started) return;
    show('gWait');
    fs.doc('users/' + u.uid).get().then(function(snap){
      var p = snap.exists ? snap.data() : null;
      if (p && ROLES[p.rola] && p.rola !== 'zablokovany'){ started = true; enter(u, p); return; }
      if (p){ $('#gNoEmail').textContent = u.email; show('gNoAccess'); return; }
      return fs.doc('system/init').get().then(function(i){
        if (i.exists){ $('#gNoEmail').textContent = u.email; show('gNoAccess'); }
        else { $('#gInitEmail').textContent = u.email; show('gInit'); }
      });
    }).catch(function(e){ $('#gNoEmail').textContent = u.email + ' (' + errText(e) + ')'; show('gNoAccess'); });
  });

  function enter(u, p){
    var ctx = { uid: u.uid, email: u.email, meno: p.meno || u.email, rola: p.rola, money: !!MONEY_ROLES[p.rola] };
    window.EV.ctx = ctx;
    document.body.dataset.rola = ctx.rola;
    document.body.classList.add('authed');
    var a = $('#acct');
    if (a){
      a.textContent = '';
      var s = document.createElement('span'); s.appendChild(document.createTextNode('Prihlásený: ')); var b = document.createElement('b'); b.textContent = ctx.meno; s.appendChild(b); a.appendChild(s);
      var r = document.createElement('span'); r.className = 'rola'; r.textContent = ROLES[ctx.rola]; a.appendChild(r);
      if (ctx.rola === 'admin'){ var ad = document.createElement('button'); ad.type = 'button'; ad.className = 'lnk'; ad.id = 'admOpen'; ad.textContent = 'Používatelia a dáta'; a.appendChild(ad); }
      var pw = document.createElement('button'); pw.type = 'button'; pw.className = 'lnk'; pw.textContent = 'Zmeniť heslo';
      pw.addEventListener('click', function(){ auth.sendPasswordResetEmail(u.email).then(function(){ alertMsg('Na ' + u.email + ' prišiel odkaz na zmenu hesla.'); }, function(e){ alertMsg(errText(e)); }); });
      a.appendChild(pw);
      var lo = document.createElement('button'); lo.type = 'button'; lo.className = 'lnk'; lo.dataset.logout = '1'; lo.textContent = 'Odhlásiť'; a.appendChild(lo);
      var m = document.createElement('span'); m.id = 'acctMsg'; a.appendChild(m);
    }
    lockInputs(ctx.rola);
    if (/^citatel/.test(ctx.rola)){ var t = $('#tabDen'); if (t) setTimeout(function(){ t.click(); }, 0); }
    readyResolve(ctx);
    document.dispatchEvent(new CustomEvent('ev-ready', { detail: ctx }));
  }
  function alertMsg(t){ var m = $('#acctMsg'); if (m){ m.textContent = t; setTimeout(function(){ if (m.textContent === t) m.textContent = ''; }, 8000); } }

  /* polia, ktoré daná rola nesmie meniť (pravidlá databázy zápis aj tak odmietnu) */
  function lockInputs(rola){
    if (rola === 'admin') return;
    /* zapisovateľ smie meniť záznamy, normy a sadzby parciel, mená na listine a ručné hodinovky; nie nastavenia a výpočet odmeny */
    var sel = ['.settings input', '#ratebox input'];
    if (rola !== 'zapisovatel') sel.push('#ratebox button');
    if (/^citatel/.test(rola)) sel = sel.concat(['#plist input', '#plist select', '#plist button', 'input.vknorm', 'input.vyn', 'input.eurh', '#rec input', '#rec select', '#rec button', '#rec textarea']);
    var q = sel.join(','), nomoney = rola === 'citatel';
    function run(){
      document.querySelectorAll(q).forEach(function(x){ if (!x.disabled){ x.disabled = true; x.title = 'Iba správca'; } });
      /* zapisovateľ: hodinovku nemení v dni, kde správca už vypočítal odmenu (tá je uzamknutá v schválení) */
      if (rola === 'zapisovatel'){
        var paid = /odmena vypočítaná/.test((document.querySelector('#dayline') || {}).textContent || '');
        document.querySelectorAll('input.eurh').forEach(function(x){ if (x.disabled !== paid){ x.disabled = paid; x.title = paid ? 'Odmena dňa je už vypočítaná – mení ju správca' : ''; } });
        document.querySelectorAll('#dayline [data-act="unlock"]').forEach(function(x){ x.hidden = paid; });
      }
      if (!nomoney) return;
      /* čitateľ bez miezd: skryť dlaždice a stĺpce s peniazmi */
      document.querySelectorAll('.stat,.bltile').forEach(function(t){ if (/odmen|€/i.test(t.textContent) && !t.classList.contains('nomoney')) t.classList.add('nomoney'); });
      document.querySelectorAll('#blBody table').forEach(function(tb){
        var rows = tb.rows; if (!rows.length) return;
        var last = rows[rows.length - 1], hr = null;
        for (var i = 0; i < rows.length; i++){ var tx = Array.from(rows[i].cells).map(function(c){ return c.textContent; }); if (tx.some(function(t){ return /^Odmena/.test(t.trim()); })){ hr = rows[i]; break; } }
        if (!hr) return;
        var idx = Array.from(hr.cells).findIndex(function(c){ return /^Odmena/.test(c.textContent.trim()); });
        var width = 0; Array.from(hr.cells).forEach(function(c){ width += c.colSpan; });
        for (var r = 0; r < rows.length; r++){
          var cells = rows[r].cells, pos = 0;
          for (var c = 0; c < cells.length; c++){
            var a = pos, b2 = pos + cells[c].colSpan - 1; pos = b2 + 1;
            if (a <= idx && idx <= b2){ if (a === b2) cells[c].classList.add('nomoney'); else if (!cells[c].dataset.nm){ cells[c].dataset.nm = '1'; cells[c].colSpan -= 1; } }
          }
        }
      });
    }
    new MutationObserver(run).observe(document.body, { childList: true, subtree: true });
    run();
  }

  /* ---------- databáza: rovnaké rozhranie ako evidencia očakáva ---------- */
  function clean(o){ return JSON.parse(JSON.stringify(o)); }
  function fakeDoc(id, data){ return { id: id, data: function(){ return data; } }; }
  function emptySnap(){ return { docs: [], metadata: { fromCache: false } }; }

  function makeDb(ctx){
    function stripMoney(name, data){
      if (ctx.money) return data;
      data = clean(data);
      if (name === 'parcely'){ delete data.sadzba; }
      if (name === 'nastavenia'){ data.sadzba_default = null; }
      return data;
    }
    function listenPlain(name, cb, err){
      return fs.collection(name).onSnapshot(function(snap){
        var docs = snap.docs.map(function(d){ return fakeDoc(d.id, stripMoney(name, d.data())); });
        cb({ docs: docs, metadata: { fromCache: snap.metadata.fromCache } });
      }, err);
    }
    function listenDni(cb, err){
      var dni = null, odm = ctx.money ? null : new Map(), fromCache = false;
      function emit(){
        if (!dni || !odm) return;
        var docs = [];
        dni.forEach(function(data, id){ var o = clean(data); var x = odm.get(id); if (x && x.odmena) o.odmena = x.odmena; docs.push(fakeDoc(id, o)); });
        cb({ docs: docs, metadata: { fromCache: fromCache } });
      }
      var u1 = fs.collection('dni').onSnapshot(function(s){ dni = new Map(); s.docs.forEach(function(d){ dni.set(d.id, d.data()); }); fromCache = s.metadata.fromCache; emit(); }, err);
      var u2 = ctx.money ? fs.collection('odmeny').onSnapshot(function(s){ odm = new Map(); s.docs.forEach(function(d){ odm.set(d.id, d.data()); }); emit(); }, err) : null;
      return function(){ u1(); if (u2) u2(); };
    }
    return {
      collection: function(name){
        return {
          onSnapshot: function(cb, err){
            if (MONEY_COLS[name] && !ctx.money){ setTimeout(function(){ cb(emptySnap()); }, 0); return function(){}; }
            if (name === 'dni') return listenDni(cb, err);
            return listenPlain(name, cb, err);
          }
        };
      },
      doc: function(path){
        var parts = path.split('/'), col = parts[0], id = parts[1];
        return {
          set: function(obj){
            obj = clean(obj);
            if (col === 'dni'){
              var b = fs.batch(), od = obj.odmena; delete obj.odmena;
              b.set(fs.doc('dni/' + id), obj);
              if (od) b.set(fs.doc('odmeny/' + id), { odmena: od }); else if (ctx.rola === 'admin') b.delete(fs.doc('odmeny/' + id));
              return b.commit();
            }
            return fs.doc(path).set(obj);
          },
          delete: function(){
            if (col === 'dni'){ var b = fs.batch(); b.delete(fs.doc('dni/' + id)); if (ctx.rola === 'admin') b.delete(fs.doc('odmeny/' + id)); return b.commit(); }
            return fs.doc(path).delete();
          }
        };
      }
    };
  }

  function saveFile(filename, blob){
    var url = URL.createObjectURL(blob), a = document.createElement('a');
    a.href = url; a.download = filename; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function(){ URL.revokeObjectURL(url); }, 4000);
    return Promise.resolve();
  }
  window.EV.saveFile = saveFile;
  window.EV.makeDb = makeDb;

  window.claude = {
    use: function(name){
      if (name === 'db') return READY.then(function(ctx){ return makeDb(ctx); });
      if (name === 'downloads') return Promise.resolve({ save: function(o){ return saveFile(o.filename, o.data instanceof Blob ? o.data : new Blob([o.data])); } });
      return Promise.resolve(null);
    }
  };
})();
