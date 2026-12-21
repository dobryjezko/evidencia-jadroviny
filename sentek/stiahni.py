#!/usr/bin/env python3
"""Sentek (IrriMAX Live API v1.9) – hodinový zber dát pre dashboard Slovberry palantír.

Príkazy API: getloggers (zoznam sond, XML), getgraphvalues (hodnoty z grafu, CSV),
getlast (posledná hodnota, full, refill, stress, jednotka, čas).
Kľúč sa číta z premennej SENTEK_API_KEY (GitHub secret), nikdy sa nevypisuje ani neukladá.

POZOR: repozitár aj jeho logy sú verejné. Preto:
  - bez SENTEK_ULOZIT=ano skript len overí spojenie a formát, sentek.json nevytvorí
    a do logu nevypíše názvy sond, namerané hodnoty ani polohu,
  - do sentek.json sa ukladajú len názvy sond a hodnoty, nie poloha ani ostatné atribúty.

Použitie: python sentek/stiahni.py <priečinok so stavom sentek.json>
"""
import csv, io, json, os, sys, time
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo
import requests

API = os.environ.get("SENTEK_API_URL", "https://www.irrimaxlive.com/api/")
KEY = os.environ.get("SENTEK_API_KEY", "").strip()
ULOZIT = os.environ.get("SENTEK_ULOZIT", "").strip().lower() == "ano"
RETAIN_DAYS = 35
PANE = "0"            # panel grafu (0 = spodný); upresní sa podľa overenia
FORMATY = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y/%m/%d %H:%M:%S",
           "%Y/%m/%d %H:%M", "%Y-%m-%dT%H:%M:%S", "%Y%m%d%H%M%S")


class ApiChyba(Exception):
    """Chyba bez URL adresy – tá obsahuje API kľúč."""


def api(cmd, **par):
    try:
        r = requests.get(API, params={"cmd": cmd, "key": KEY, **par}, timeout=90)
    except requests.RequestException as e:
        raise ApiChyba(f"{cmd}: {type(e).__name__}") from None
    if r.status_code != 200:
        raise ApiChyba(f"{cmd}: HTTP {r.status_code}")
    return r.content.decode("utf-8-sig", "replace")


def cas(s):
    s = s.strip()
    for f in FORMATY:
        try:
            return datetime.strptime(s, f)
        except ValueError:
            pass
    raise ApiChyba("neznámy formát času")


def cislo(s):
    try:
        return round(float(s), 3)
    except ValueError:
        return None


def sondy():
    try:
        koren = ET.fromstring(api("getloggers").encode("utf-8"))
    except ET.ParseError:
        raise ApiChyba("getloggers: odpoveď nie je platné XML") from None
    return koren, [e.get("name") for e in koren.iter("Logger") if e.get("name")]


def graf(nazov, od, pane=PANE):
    """Vráti (stĺpce, {čas: [hodnoty]}). Časy sú miestne, tak ako ich dáva IrriMAX."""
    txt = api("getgraphvalues", name=nazov, pane=pane, **{"from": od.strftime("%Y%m%d%H%M%S")})
    r = [x for x in csv.reader(io.StringIO(txt)) if x]
    if not r:
        return [], {}
    body = {cas(x[0]).strftime("%Y-%m-%d %H:%M"): [cislo(v) for v in x[1:]] for x in r[1:]}
    return [h.strip() for h in r[0][1:]], body


def posledne(nazov):
    x = [v.strip() for v in next(csv.reader(io.StringIO(api("getlast", name=nazov))))]
    if len(x) < 6:
        raise ApiChyba(f"getlast: čakal som 6 polí, prišlo {len(x)}")
    return {"hodnota": cislo(x[0]), "full": cislo(x[1]), "refill": cislo(x[2]),
            "stress": cislo(x[3]), "jednotka": x[4], "cas": x[5]}


def over(teraz):
    """Len štruktúra odpovedí: počty, názvy XML značiek a atribútov, tvar času."""
    koren, mena = sondy()
    print("Spojenie funguje, počet sond:", len(mena))
    znacky = {}
    for e in koren.iter():
        znacky.setdefault(e.tag, set()).update(e.attrib)
    for t, a in znacky.items():
        print(f"  <{t}> atribúty: {sorted(a)}")
    for i, m in enumerate(mena, 1):
        for p in range(6):
            try:
                st, body = graf(m, teraz - timedelta(days=2), str(p))
                print(f"  sonda {i} panel {p}: {len(st)} stĺpcov, {len(body)} riadkov")
            except ApiChyba as e:
                print(f"  sonda {i} panel {p}: {e}")
        try:
            x = posledne(m)
            print(f"  sonda {i} getlast v poriadku; vyplnené:", [k for k, v in x.items() if v not in (None, "")])
        except (ApiChyba, StopIteration) as e:
            print(f"  sonda {i} getlast: {e or 'prázdna odpoveď'}")
    if not mena:
        sys.exit("API nevrátilo žiadnu sondu.")


def zber(dir_, teraz):
    path = os.path.join(dir_, "sentek.json")
    try:
        stav = json.load(open(path, encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        stav = {}
    hranica = teraz - timedelta(days=RETAIN_DAYS)
    out, chyby, ok = dict(stav.get("sondy") or {}), [], 0
    _, mena = sondy()
    for m in mena:
        s = dict(out.get(m) or {})
        rady = dict(s.get("rady") or {})
        try:
            # prekryv 1 deň: sondy môžu údaje odoslať oneskorene
            od = max(hranica, cas(max(rady)) - timedelta(days=1)) if rady else hranica
            st, body = graf(m, od)
            if st and s.get("stlpce") and st != s["stlpce"]:
                st, body = graf(m, hranica)     # zmenil sa graf: stará história by nesedela
                rady = {}
            if st:
                s["stlpce"] = st
            rady.update(body)
            s["posledne"] = posledne(m)
            ok += 1
        except (ApiChyba, StopIteration) as e:
            chyby.append(f"{m}: {e or 'getlast: prázdna odpoveď'}")
        h = hranica.strftime("%Y-%m-%d %H:%M")
        s["rady"] = {k: v for k, v in sorted(rady.items()) if k >= h}
        out[m] = s
    if not ok:
        sys.exit("Žiadne dáta z API: " + "; ".join(chyby))
    json.dump({"aktualizovane": int(time.time()), "casove_pasmo": "miestny čas IrriMAX",
               "chyby": chyby, "sondy": out},
              open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("ok", {k: len(v["rady"]) for k, v in out.items()}, chyby)


def main(dir_):
    if not KEY:
        print("::notice::SENTEK_API_KEY zatiaľ nie je uložený v GitHub Secrets, nič sa nesťahuje.")
        return
    teraz = datetime.now(ZoneInfo("Europe/Bratislava")).replace(tzinfo=None)
    try:
        zber(dir_, teraz) if ULOZIT else over(teraz)
    except ApiChyba as e:
        sys.exit(f"Chyba IrriMAX API: {e}")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
