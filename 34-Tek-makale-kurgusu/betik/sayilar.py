"""Adim 34: ikinci veri setinin (adim 32, sapma 1, ek kosullu) cikti dosyalarindan metinde kullanilan
turetilmis sayilar. Yeni cozumleme yapmaz: sonuc.json ve tablolardaki degerleri donusturur (exp, yuzde, sayim).
Kullanim: python sayilar.py <sonuc klasoru> > cikti/ikinci_veri_sayilar.txt"""
import csv
import json
import math
import os
import statistics
import sys

sys.stdout.reconfigure(encoding="utf-8")
kl = sys.argv[1]
d = json.load(open(os.path.join(kl, "sonuc.json"), encoding="utf-8"))
ana = d["olcu"]["ana"]
A, B, D = ana["A"], ana["B"], ana["D"]

print("# Kaynak:", kl.replace("\\", "/"), "(sonuc.json, nokta_tablosu.csv, test_tablosu.csv)")
print("# etiket:", d.get("etiket"))
for L in ("0.05", "0.10", "0.15", "0.20"):
    k = A["duzey"][L]["kosul"]
    en_k = min(k, key=lambda r: r["ort"])
    en_b = max(k, key=lambda r: r["ort"])
    print(f"A L={L}: kosul ortalamasi R/R0 en kucuk {math.exp(en_k['ort']):.3f} (deney {en_k['kos'][0]}, {en_k['kos'][1]} C)"
          f" en buyuk {math.exp(en_b['ort']):.3f} (deney {en_b['kos'][0]}, {en_b['kos'][1]} C); K={A['duzey'][L]['K']}")
for L in ("0.05", "0.10", "0.15", "0.20", "0.25", "0.30"):
    v = A["duzey"][L]
    print(f"A L={L}: sigma_b R yuzdesi {100 * (math.exp(v['sb']) - 1):.2f}; sigma_w R yuzdesi {100 * (math.exp(v['sw']) - 1):.2f};"
          f" nbar {v['nbar']:.3f}; 1/karekok(nbar) {1 / math.sqrt(v['nbar']):.3f}")
for L in ("0.10", "0.20"):
    s = A["duzey"][L]["sw_sicaklik"]
    print(f"A L={L}: sicakliga gore sigma_w: " + "; ".join(f"{t} C {s[t]:.4f}" for t in sorted(s, key=float)))
for th in D["esik"]:
    e = D["esik"][th]
    print(f"D esik {th}: anahtarlar {sorted(e.keys())}")

# hucre ve test sayimlari
with open(os.path.join(kl, "test_tablosu.csv"), encoding="utf-8") as f:
    T = list(csv.DictReader(f))
print(f"test tablosu: satir {len(T)}; gecerli {sum(1 for r in T if r['gecerli'] == '1')};"
      f" R50 (1 s) tanimli {sum(1 for r in T if r['R50_1s_ohm'] not in ('', 'nan'))}")
kos = {}
for r in T:
    kos.setdefault((r["deney"], r["sicaklik"]), {}).setdefault(r["hucre"], []).append(float(r["x"]))
print("kosul; hucre sayisi; hucre basina uzun test (en az-en cok); hucrelerin en buyuk kaybinin ortancasi (%)")
top = 0
for (dn, t) in sorted(kos, key=lambda a: (a[0], float(a[1]))):
    h = kos[(dn, t)]
    top += len(h)
    ns = [len(v) for v in h.values()]
    mx = statistics.median(max(v) for v in h.values())
    print(f"  deney {dn}, {t} C; {len(h)}; {min(ns)}-{max(ns)}; {100 * mx:.1f}")
print(f"kosul {len(kos)}; hucre {top}")
r0 = [float(r["R50_1s_ohm"]) for r in T if r["set"] == "0" and r["R50_1s_ohm"] not in ("", "nan")]
print(f"set 0'da R50 (1 s), mOhm: en kucuk {1000 * min(r0):.1f} ortanca {1000 * statistics.median(r0):.1f} en buyuk {1000 * max(r0):.1f}; n={len(r0)}")

# sekilde tek basina duran yuksek noktalar: ayni hucrenin bir sonraki uzun testinde z'si dusen noktalar
with open(os.path.join(kl, "nokta_tablosu.csv"), encoding="utf-8") as f:
    NK = [r for r in csv.DictReader(f) if r["olcu"] == "ana" and r["z"] not in ("", "nan")]
hc = {}
for r in NK:
    hc.setdefault((r["deney"], r["hucre"], r["sicaklik"]), []).append((int(r["set"]), float(r["x"]), float(r["z"])))
print("bir sonraki uzun testte z'si 0.05'ten cok dusen noktalar (deney, hucre, sicaklik; set; x; z; sonraki z):")
for k in sorted(hc):
    v = sorted(hc[k])
    for i in range(len(v) - 1):
        if v[i + 1][2] < v[i][2] - 0.05:
            print(f"  deney {k[0]}, hucre {k[1]}, {k[2]} C; set {v[i][0]}; x {v[i][1]:.3f}; z {v[i][2]:.3f}; sonraki z {v[i + 1][2]:.3f}")

# denetim bulgulari icin (adim 34, metin denetimi): es hucre tabani, D'ye giren hucre sayilari, tek noktanin esik etkisi
for k in B["dilim"]:
    v = B["dilim"][k]
    print(f"B {k}: RMSE {v['rmse']:.2f}; es hucre tabani {v['rmse_es_hucre']:.2f}; oran {v['rmse'] / v['rmse_es_hucre']:.2f};"
          f" Q' {v['Qd']:.4f} [{v['Qd_aralik'][0]:.4f}; {v['Qd_aralik'][1]:.4f}]")
for th in ("1.25", "1.5"):
    ks = D["esik"][th]["kosul"]
    print(f"D esik {th}: giren kosul {len(ks)}; giren hucre {sum(c['n'] for c in ks)} ("
          + ", ".join(f"deney {c['kos'][0]} {c['kos'][1]} C: {c['n']}" for c in ks) + f"); ulasan {D['esik'][th]['ulasan']}")
h4 = [h for h in D["esik"]["1.25"]["hucre"] if h["e"] == "4" and h["c"] in ("A", "B", "C")]
print("D esik 1.25, deney 4, 10 C hucreleri (x_esik): " + "; ".join(f"{h['c']} {h['x_esik'] if h['x_esik'] is None else round(h['x_esik'], 4)}" for h in h4))
for ad in ("S1", "S2", "S3"):
    v = d["olcu"][ad]["B"]["dilim"]["x>0.20"]
    print(f"{ad} x>0.20: Q' {v['Qd']:.4f} [{v['Qd_aralik'][0]:.4f}; {v['Qd_aralik'][1]:.4f}]")
