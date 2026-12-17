"""uret_parametreler.py: dondurulan butun sayilari (sicaklik katsayilari, N2 sabitleri, Q_EGITIM_MAX, model katsayilari, S3 esikleri)
yalniz egitim verisinden uretir ve parametreler.json dosyasina yazar. Yapilar (hangi taban, hangi ozellik kumesi, lambda, veri)
CV secim dosyasindan alinir (dondurma/secim_kurali.md uygulanarak bulundu). sina.py ayni hesabi yineleyip dosyayla karsilastirir.

Cagri: uret_parametreler.py <dondurma_klasoru> <veri_klasoru> <cv_secim.json> <s1_s3_esikler.json> <cikti.json>
  <s1_s3_esikler.json>: S1 hesabinin (betik/e01_s1.py) yazdigi esikler; yalniz capraz denetim icin (ayni sayilar cikmali)."""
import sys, os, json
sys.dont_write_bytecode = True
dk, vk, secim_yol, esik_yol, cikti = sys.argv[1:6]
if os.path.exists(cikti):
    sys.exit(f"var: {cikti}")
sys.path.insert(0, os.path.abspath(dk))
import numpy as np, pandas as pd, scipy
import ortak as O

d = O.oku_cu(os.path.join(vk, "kit_cu_R_egitim.csv"))
kos = O.oku_kosul(os.path.join(vk, "kit_kosul_egitim.csv"))
sec = json.load(open(secim_yol, encoding="utf-8"))
yapilar = {k: {a: sec[k][a] for a in ["kume", "taban", "sabit", "lam", "veri"]} for k in O.MODEL_KODLARI}
tanimlar = O.egitim_parametreleri(d, kos, yapilar)
tab, gun = O.tanim_hazirla(d, "ana", tanimlar["ana"])
esikler = O.s3_esikleri(tab)
onceki = json.load(open(esik_yol, encoding="utf-8"))
fark = O.sozluk_farki({k: {"ln": v["ln"]} for k, v in esikler.items()}, {k: {"ln": v["ln"]} for k, v in onceki.items()})
if fark:
    sys.exit("S3 esikleri S1 ciktisiyla uyusmuyor: " + "; ".join(fark))
if abs(tanimlar["ana"]["Q_EGITIM_MAX"] - sec["Q_EGITIM_MAX"]) > 1e-12 or abs(tanimlar["ana"]["b"] - sec["b_sicaklik"]) > 1e-12:
    sys.exit("Q_EGITIM_MAX ya da sicaklik katsayisi CV ciktisiyla uyusmuyor")
par = {"surum": 1,
       "aciklama": "Dondurulmus parametreler; yalniz egitim verisinden. Uretim: uret_parametreler.py. sina.py yeniden hesaplayip karsilastirir.",
       "tohum": O.TOHUM, "delta": O.DELTA,
       "paketler": {"python": "%d.%d" % sys.version_info[:2], "pandas": pd.__version__, "numpy": np.__version__, "scipy": scipy.__version__},
       "yapilar": yapilar, "esikler": esikler, "tanimlar": tanimlar}
with open(cikti, "w", encoding="utf-8", newline="\n") as f:
    json.dump(par, f, indent=1, ensure_ascii=False)
    f.write("\n")
print("yazildi:", cikti)
for ad, tp in tanimlar.items():
    print(ad, tp["kol"], tp["soc"], tp["norm"], "b=%.6f" % tp["b"], "Qmax=%.4f" % tp["Q_EGITIM_MAX"], "n_nokta=%d" % tp["n_nokta"],
          {k: m["n_param"] for k, m in tp["modeller"].items()})
print("esikler:", {k: round(v["oran"], 4) for k, v in esikler.items()})
