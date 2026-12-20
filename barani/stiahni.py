#!/usr/bin/env python3
"""Barani (allmeteo) – hodinový zber dát pre dashboard Slovberry palantír.

Verejné widget API api.allmeteo.com:
  /api/widget/<sn>                MeteoHelix – len aktuálna hodnota
  /api/widget-mg/<id>/<token>     skupina meraní (tenzometre) – posledných ~72 h
Skript pridá nové body do barani.json (história RETAIN_DAYS dní) a uloží ho.

Použitie: python barani/stiahni.py <priečinok so stavom barani.json>
"""
import json, math, os, sys, time
import requests

RETAIN_DAYS = 35
TOKEN = "afhiu32uIefa6r7SWaDF67"
API = "https://api.allmeteo.com/api"
UA = {"User-Agent": "Mozilla/5.0 (Slovberry palantir; barani)"}

HELIX = [  # MeteoHelix – čučoriedky
    {"id": "CHR", "nazov": "Hrádze A+B (CHR)", "sn": "2008SH035"},
    {"id": "CTN22", "nazov": "Tunel 2022 (CTN22)", "sn": "2103SH030"},
    {"id": "CTN25", "nazov": "Tunel 2025 (CTN25)", "sn": "2102SH045"},
]
TENZO = [  # tenzometre – ríbezle (sací tlak pôdy, kPa)
    {"id": "RIB16", "nazov": "Ríbezle staré (RIB16)", "mg": "2700"},
    {"id": "RIB20-JVT", "nazov": "Ríbezle mladé Jonkheer (RIB20)", "mg": "2701"},
    {"id": "RIB20-ROV", "nazov": "Ríbezle mladé Rovada (RIB20)", "mg": "2702"},
]
MERANIA = {2331: "t20", 2351: "t60"}


def vpd(t, rh):
    if t is None or rh is None:
        return None
    return round(0.6108 * math.exp(17.27 * t / (t + 237.3)) * (1 - rh / 100), 3)


def get(url):
    r = requests.get(url, headers=UA, timeout=40)
    r.raise_for_status()
    return r.json()


def r1(x, n=2):
    return None if x is None else round(float(x), n)


def main(dir_):
    path = os.path.join(dir_, "barani.json")
    stav = json.load(open(path, encoding="utf-8")) if os.path.exists(path) else {}
    rady = stav.get("rady", {})          # id -> {ts(str): {pole: hodnota}}
    stanice = {}
    chyby = []

    for s in HELIX:
        try:
            j = get(f"{API}/widget/{s['sn']}")
            ts = int(j["lastUpdate"])
            t, rh = r1(j.get("temperature")), r1(j.get("humidity"), 1)
            bod = {"t": t, "rh": rh, "rosa": r1(j.get("dewPoint")), "vpd": vpd(t, rh),
                   "slnko": r1(j.get("irradiation"), 0), "bat": r1(j.get("battery"))}
            rady.setdefault(s["id"], {})[str(ts - ts % 600)] = bod
            stanice[s["id"]] = {**s, "typ": "helix", "posledne": {"ts": ts, **bod}}
        except Exception as e:
            chyby.append(f"{s['id']}: {e}")

    for s in TENZO:
        try:
            j = get(f"{API}/widget-mg/{s['mg']}/{TOKEN}")
            hdr = j.get("header") or []
            for row in j.get("data") or []:
                ts = int(row[0])
                bod = {}
                for k, mid in enumerate(hdr):
                    pole = MERANIA.get(mid)
                    v = row[k + 1] if k + 1 < len(row) else None
                    if pole:
                        # API vracia sací tlak záporne; 0 = bez dát, ≥200 kPa = mimo rozsahu/porucha senzora
                        bod[pole] = None if v in (None, 0) or abs(v) >= 200 else r1(abs(v))
                rady.setdefault(s["id"], {})[str(ts)] = bod
            ser = rady.get(s["id"], {})
            pos = max(ser, key=int) if ser else None
            stanice[s["id"]] = {**s, "typ": "tenzo", "posledne": ({"ts": int(pos), **ser[pos]} if pos else None)}
        except Exception as e:
            chyby.append(f"{s['id']}: {e}")

    # orezať históriu
    hranica = time.time() - RETAIN_DAYS * 86400
    for k in list(rady):
        rady[k] = {ts: v for ts, v in sorted(rady[k].items(), key=lambda x: int(x[0])) if int(ts) >= hranica}
    for s in HELIX + TENZO:   # zachovať stanicu aj pri výpadku API
        if s["id"] not in stanice and s["id"] in (stav.get("stanice") or {}):
            stanice[s["id"]] = stav["stanice"][s["id"]]

    out = {"aktualizovane": int(time.time()), "chyby": chyby, "stanice": stanice, "rady": rady}
    json.dump(out, open(path, "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print("ok", {k: len(v) for k, v in rady.items()}, chyby)
    if len(chyby) == len(HELIX) + len(TENZO):
        sys.exit("Žiadne dáta z API.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
