# Direnç modeli çalışması: dondurulmuş JSON'ların SHA256'sı, dondurma zamanı ve sınıfı.
# Kullanım: python hash_listesi.py <cikti>
import os
import sys
import json
import glob
import hashlib
import pandas as pd

sys.stdout.reconfigure(encoding="utf-8")
out = sys.argv[1]
SIN = {"R_1s_soc50_ilk": "a ana (+ b önceden ikincil: B3_uc, D2f_iki_yol, B2_dch aynı dosyada)"}
rows = []
for fn in sorted(glob.glob(os.path.join(out, "dondurulmus_*.json")) + glob.glob(os.path.join(out, "ek_taban_*.json")) +
                 [os.path.join(out, "fischer_taban.json"), os.path.join(out, "secim_kurali.txt"), os.path.join(out, "wltc_sina_ILK_SINAMA_degismez.log")]):
    if not os.path.exists(fn):
        continue
    h = hashlib.sha256(open(fn, "rb").read()).hexdigest()
    zaman = ""; et = os.path.basename(fn)
    if fn.endswith(".json"):
        d = json.load(open(fn, encoding="utf-8")); zaman = d.get("zaman", ""); e = d.get("etiket", "")
    else:
        e = ""
    if et.startswith("dondurulmus_"):
        e = et[len("dondurulmus_"):-5]
        sinif = SIN.get(e, "d sonradan (veri duyarlılığı, G3)" if e.startswith("VERI_") else "c önceden belirlenmiş duyarlılık (ana sınamadan sonra donduruldu)")
    elif et.startswith("ek_taban_"):
        sinif = "taban (ana sınamadan sonra eklendi)"
    elif et == "fischer_taban.json":
        sinif = "taban (d sonradan)"
    elif et == "secim_kurali.txt":
        sinif = "seçim kuralı (CV'den önce, 23:15:55)"
    else:
        sinif = "ilk WLTC sınaması çıktısı (23:22:32)"
    rows.append(dict(dosya=et, zaman=zaman, sinif=sinif, sha256=h))
D = pd.DataFrame(rows)
D.to_csv(os.path.join(out, "dondurma_hash.csv"), index=False)
pd.set_option("display.width", 250); pd.set_option("display.max_colwidth", 80)
print(D.to_string(index=False))
