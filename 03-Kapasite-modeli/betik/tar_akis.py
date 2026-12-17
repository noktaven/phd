"""RADAR4KIT düz tar arşivini az istekle dolaşır: tek akışla okur; büyük ve gereksiz üyelerin üstünden
yeni bir Range isteğiyle atlar; adı desene uyan üyeleri diske yazar.
Kullanım: python tar_akis.py <url> <hedef_klasor> <desen> [atlama_esigi_MB]
Liste: <hedef_klasor>/uyeler.json (her üye: ad, boyut, ofset). 429'da artan bekleme.
"""
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request

URL, OUT, PAT = sys.argv[1], sys.argv[2], re.compile(sys.argv[3])
SKIP = int(sys.argv[4]) * 2**20 if len(sys.argv) > 4 else 64 * 2**20
UA = {"User-Agent": "generic-client"}
os.makedirs(OUT, exist_ok=True)
LOG = open(os.path.join(OUT, "akis.log"), "a", encoding="utf8")


def log(*a):
    s = time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a)
    print(s, flush=True)
    LOG.write(s + "\n")
    LOG.flush()


def ac(off):
    bekle = 90
    for k in range(30):
        req = urllib.request.Request(URL, headers={**UA, "Range": f"bytes={off}-"})
        try:
            r = urllib.request.urlopen(req, timeout=120)
            log("istek", off, r.status)
            return r
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            log("429; bekleniyor", bekle)
            time.sleep(bekle)
            bekle = min(bekle * 2, 900)
    raise RuntimeError("429 sürüyor")


def oku(r, n):
    buf = bytearray()
    while len(buf) < n:
        b = r.read(min(n - len(buf), 1 << 22))
        if not b:
            raise EOFError
        buf += b
    return bytes(buf)


def o2i(b):
    if b[0] & 0x80:  # GNU base-256 (8 GB üstü)
        return int.from_bytes(bytes([b[0] & 0x7F]) + b[1:], "big")
    b = b.split(b"\0", 1)[0].strip()
    return int(b, 8) if b else 0


UJ = os.path.join(OUT, "uyeler.json")
uyeler = json.load(open(UJ, encoding="utf8")) if os.environ.get("BASLA") and os.path.exists(UJ) else []
off = int(os.environ.get("BASLA", "0"))
r = ac(off)
longname = None
t_start = time.time()
nbytes = 0
while True:
    h = oku(r, 512)
    if h == b"\0" * 512:
        break
    name = h[0:100].split(b"\0", 1)[0].decode("utf8", "replace")
    prefix = h[345:500].split(b"\0", 1)[0].decode("utf8", "replace")
    if prefix:
        name = prefix + "/" + name
    size = o2i(h[124:136])
    typ = chr(h[156]) if h[156] else "0"
    doff = off + 512
    padded = ((size + 511) // 512) * 512
    if typ == "L":
        longname = oku(r, padded)[:size].split(b"\0", 1)[0].decode("utf8", "replace")
        off = doff + padded
        continue
    if longname:
        name, longname = longname, None
    uyeler.append({"name": name, "type": typ, "size": size, "offset": doff})
    json.dump(uyeler, open(os.path.join(OUT, "uyeler.json"), "w", encoding="utf8"), indent=1, ensure_ascii=False)
    log("üye", typ, size, name)
    if typ == "0" and PAT.search(name):
        fn = os.path.join(OUT, os.path.basename(name))
        log("yaziliyor", fn)
        with open(fn, "wb") as f:
            kalan = size
            t0 = time.time()
            while kalan > 0:
                b = r.read(min(kalan, 1 << 22))
                if not b:
                    raise EOFError
                f.write(b)
                kalan -= len(b)
                if (size - kalan) % (256 * 2**20) < len(b):
                    el = time.time() - t0
                    log(f"  {(size - kalan) / 2**20:.0f} MB, {(size - kalan) / 2**20 / max(el, 1e-3):.1f} MB/s")
        oku(r, padded - size)
        off = doff + padded
    elif padded > SKIP:
        r.close()
        off = doff + padded
        time.sleep(5)
        r = ac(off)
    else:
        oku(r, padded)
        off = doff + padded
log("bitti", len(uyeler), "üye")
