"""Nötr başlangıçlı koşular arasından YALNIZ eğitim hatasına göre en iyisini seçip dondurur.
Kullanım: python dondur.py <uydurma_klasoru> <egitim_etiketi: 64|76> <cikti.json>
'tez' (sızıntılı) başlangıç seçime girmez; ayrıca raporlanır.
"""
import glob
import json
import os
import sys
import time

d, tag, out = sys.argv[1], sys.argv[2], sys.argv[3]
runs = []
for f in sorted(glob.glob(os.path.join(d, f"{tag}_r*.json")) + glob.glob(os.path.join(d, f"{tag}_a2_r*.json"))):
    j = json.load(open(f, encoding="utf8"))
    runs.append((j["rmse_egitim_tum"], os.path.basename(f), j))
runs.sort(key=lambda x: x[0])
best = runs[0][2]
best["secim"] = {"olcut": "egitim RMSE%tot (bütün CU)", "aday_sayisi": len(runs),
                 "siralama": [(n, round(100 * e, 4)) for e, n, _ in runs],
                 "yazilma_zamani": time.strftime("%Y-%m-%d %H:%M:%S")}
if os.path.exists(out):
    raise SystemExit("dosya zaten var; donmuş parametre değiştirilmez: " + out)
json.dump(best, open(out, "w", encoding="utf8"), indent=1, ensure_ascii=False)
print("seçilen", runs[0][1], round(100 * runs[0][0], 4), "->", out, best["secim"]["yazilma_zamani"])
for e, n, j in runs:
    print(n, round(100 * e, 4), round(100 * j["rmse_egitim_70"], 4), j["nfev"])
