#!/usr/bin/env python3
"""Stiahne najnovší meteogram ALADIN (SHMÚ) pre Dunajskú Lužnú (nwp_mesto=31954).

Výstup do priečinka zadaného argumentom (predvolene ./out):
  meteogram.png          celý meteogram
  meteogram_teplota.png  vyrezaný pás s teplotou
  meteo.json             {beh, beh_utc, zdroj, stiahnute}
Používa Slovberry palantír – dashboard, sekcia Predpoveď počasia.
"""
import io, json, os, re, sys, datetime as dt
import requests
from PIL import Image

PAGE = "https://www.shmu.sk/sk/?page=1&id=meteo_num_mgram&nwp_mesto=31954"
ROOT = "https://www.shmu.sk"
UA = {"User-Agent": "Mozilla/5.0 (Slovberry palantir; meteogram)"}
# pás teploty ako podiel výšky obrázka (overené na meteograme 600×923)
TEPLOTA = (0.055, 0.245)

out = sys.argv[1] if len(sys.argv) > 1 else "out"
os.makedirs(out, exist_ok=True)

html = requests.get(PAGE, headers=UA, timeout=60).text
m = re.findall(r'/data/datanwp/v2/meteogram/al-meteogram_31954-(\d{8})-(\d{4})-nwp-\.png', html)
if not m:
    sys.exit("Na stránke SHMÚ som nenašiel meteogram.")
d, t = max(m)
path = f"/data/datanwp/v2/meteogram/al-meteogram_31954-{d}-{t}-nwp-.png"
png = requests.get(ROOT + path, headers=UA, timeout=60)
png.raise_for_status()
im = Image.open(io.BytesIO(png.content)).convert("RGB")
im.save(os.path.join(out, "meteogram.png"), optimize=True)
w, h = im.size
im.crop((0, round(TEPLOTA[0] * h), w, round(TEPLOTA[1] * h))).save(os.path.join(out, "meteogram_teplota.png"), optimize=True)
info = {
    "beh": f"{int(d[6:8])}. {int(d[4:6])}. {d[:4]} {t[:2]} UTC",
    "beh_utc": f"{d[:4]}-{d[4:6]}-{d[6:8]}T{t[:2]}:{t[2:]}:00Z",
    "zdroj": ROOT + path,
    "velkost": [w, h],
    "stiahnute": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
}
json.dump(info, open(os.path.join(out, "meteo.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
print(info)
