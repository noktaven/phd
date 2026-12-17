# Sınama dosyasının biçim ön denetimi (Kararlar.md 31; yonetici-istemleri.md, İstem 2, 3. adım).
# sina.py'nin girdi denetimlerini (sina.py 105-131: dondurulmuş ortak.py'nin oku_cu() ve oku_kosul() işlevleri, koşul listesi,
# eğitimle örtüşme, 36 hücre, kopya numaraları, SOC düzeyleri, ikiz eşlemesi, tasarımda boş değer) sınama dosyasında aynı
# biçimde çalıştırır. Hesap yapmaz, model ya da ölçüt çalıştırmaz; ekrana yalnız GEÇTİ ya da denetimin hata iletisi yazılır,
# ölçüm değeri yazılmaz. WLTC dosyası üretilmeden önce yazıldı ve sahte dosyalarla sınandı (cikti/on_deneme/bicim_*).
# Kör klasöre yazmaz: Python önbellek dosyası açmaz (sys.dont_write_bytecode).
# Kullanım (çalışma klasörü fark etmez):
#   uv run --no-project --python 3.12 --with pandas==2.2.3 --with numpy==2.1.3 --with scipy==1.14.1 python -E -P -X utf8 \
#     bicim_on_denetim.py <dondurma_klasoru> <veri_klasoru> <sinama_olcum.csv>
# Çıkış kodu: 0 geçti, 2 tutmadı.
import os
import sys

sys.dont_write_bytecode = True
BEKLENEN_SOC = {10, 30, 50, 70, 90}   # sina.py 16. satırla aynı


def tutmadi(mesaj):
    print("ON DENETIM TUTMADI: " + mesaj)
    sys.exit(2)


if len(sys.argv) != 4:
    tutmadi("kullanim: bicim_on_denetim.py <dondurma_klasoru> <veri_klasoru> <sinama_olcum.csv>")
DK, VK, SY = [os.path.abspath(p) for p in sys.argv[1:4]]
sys.path.insert(0, DK)
import pandas as pd  # noqa: E402
import ortak as O    # noqa: E402

try:
    ikiz = pd.read_csv(os.path.join(DK, "ikiz_esleme.csv"))
    d_e = O.oku_cu(os.path.join(VK, "kit_cu_R_egitim.csv"))
    kos_s = O.oku_kosul(os.path.join(VK, "sinama_tasarimi.csv"))
    d_s = O.oku_cu(SY)
    beklenen_pid = sorted(int(p) for p in kos_s.index)
    gelen_pid = sorted(int(p) for p in d_s.parameter_id.unique())
    if gelen_pid != beklenen_pid:
        tutmadi(f"sinama dosyasindaki kosul numaralari beklenenle ayni degil: gelen {gelen_pid}, beklenen {beklenen_pid}")
    if set(int(p) for p in d_e.parameter_id.unique()) & set(beklenen_pid):
        tutmadi("egitim dosyasinda sinama kosul numarasi var")
    hk = d_s[["hucre", "parameter_id", "parameter_nr"]].drop_duplicates()
    if len(hk) != 3 * len(beklenen_pid):
        tutmadi(f"hucre sayisi {len(hk)}; beklenen {3 * len(beklenen_pid)}")
    for p, g in hk.groupby("parameter_id"):
        if sorted(g.parameter_nr.tolist()) != [1, 2, 3]:
            tutmadi(f"kosul {p}: kopya numaralari {sorted(g.parameter_nr.tolist())}; beklenen [1, 2, 3]")
    if not set(d_s.soc.unique()) <= BEKLENEN_SOC:
        tutmadi(f"beklenmeyen SOC duzeyi: {sorted(set(d_s.soc.unique()) - BEKLENEN_SOC)}")
    if sorted(ikiz.sinama_pid.unique().tolist()) != beklenen_pid:
        tutmadi("ikiz_esleme.csv sinama kosullariyla uyusmuyor")
    for c in ["T", "soc_min", "soc_max", "chg", "dch"]:
        if kos_s[c].isna().any():
            tutmadi(f"sinama tasariminda bos deger: {c}")
except O.VeriHatasi as ex:
    tutmadi(str(ex))
print(f"GECTI: {d_s.hucre.nunique()} hucre, {len(beklenen_pid)} kosul, {len(d_s)} satir")
