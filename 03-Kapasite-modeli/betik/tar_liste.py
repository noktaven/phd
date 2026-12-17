"""RADAR4KIT arşivinin (düz tar) üyelerini HTTP Range ile listeler; yalnız 512 baytlık başlıkları okur.
Kullanım: python tar_liste.py <url> <cikti.json>
"""
import json
import sys
import urllib.request

URL, OUT = sys.argv[1], sys.argv[2]
UA = {"User-Agent": "generic-client"}


def rng(a, b):
    import time
    import urllib.error
    for k in range(20):
        time.sleep(1.5)
        req = urllib.request.Request(URL, headers={**UA, "Range": f"bytes={a}-{b}"})
        try:
            with urllib.request.urlopen(req, timeout=60) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            print("429, bekleniyor", flush=True)
            time.sleep(60)
    raise RuntimeError("429 sürüyor")


def oct2int(b):
    b = b.split(b"\0", 1)[0].strip()
    return int(b, 8) if b else 0


off = 0
members = []
longname = None
while True:
    h = rng(off, off + 511)
    if len(h) < 512 or h == b"\0" * 512:
        break
    name = h[0:100].split(b"\0", 1)[0].decode("utf8", "replace")
    prefix = h[345:500].split(b"\0", 1)[0].decode("utf8", "replace")
    if prefix:
        name = prefix + "/" + name
    size = oct2int(h[124:136])
    typ = chr(h[156]) if h[156] else "0"
    data_off = off + 512
    if typ == "L":  # GNU long name
        longname = rng(data_off, data_off + size - 1).split(b"\0", 1)[0].decode("utf8", "replace")
    else:
        if longname:
            name, longname = longname, None
        members.append({"name": name, "type": typ, "size": size, "offset": data_off})
        print(typ, size, name, flush=True)
        json.dump(members, open(OUT, "w", encoding="utf8"), indent=1, ensure_ascii=False)
    off = data_off + ((size + 511) // 512) * 512

json.dump(members, open(OUT, "w", encoding="utf8"), indent=1, ensure_ascii=False)
print("toplam", len(members), "üye")
