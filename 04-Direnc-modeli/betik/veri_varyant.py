# Direnç modeli çalışması veri duyarlılıkları (veri kalitesi denetiminden; SINIF d = sonradan). ANA_B2 YAPISI değişmez, seçim yeniden yapılmaz:
# her varyantta dondur.py'nin model listesi YALNIZ eğitim hücrelerine yeniden uydurulur, yeni adla dondurulur, WLTC'de bir kez sınanır.
#  tduz : ln R25 = ln R_ölçülen + 0,0196·(T_ölçülen - 25)  (veri kalitesi denetimi katsayısı, WLTC dışından), her ölçüm kendi darbe sıcaklığıyla
#  r0ort2: R0 = ilk iki CU'nun ortalaması
#  cift : CU 0'daki çift darbede veri kalitesi denetiminin seçtiği son darbe (%50 SOC'de 9 hücre)
#  hepsi: üçü birlikte
# ortak.py DEĞİŞTİRİLMEZ; yükleyici bu süreçte sarılır (monkeypatch), dondur.py / ek_taban.py / wltc_sina.py olduğu gibi çalıştırılır.
# Kullanım: python veri_varyant.py <direnç modeli çalışması klasörü> <varyant>
import os
import sys
import runpy

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import pandas as pd
import ortak as O

G = sys.argv[1]; V = sys.argv[2]
KAT = 0.0196
veri = os.path.join(G, "veri")
cu0 = os.path.join(veri, "kit_cu_R.csv"); ks = os.path.join(veri, "kit_kosul.csv")


def csv_yap(tduz, cift):
    M = pd.read_csv(cu0)
    if cift:
        g = pd.read_csv(os.path.join(veri, "g3_direnc_tablosu.csv"))
        s = g[(g.cu == 0) & (g.soc_nom == 50) & (g.is_rt == 1)].set_index("hucre")
        i = (M.cu == 0) & (M.soc == 50)
        for k in M[i].index:
            hc = M.at[k, "hucre"]
            if hc in s.index and abs(s.at[hc, "R_1s"] / M.at[k, "R_1s"] - 1) > 1e-6:
                M.at[k, "R_1s"] = s.at[hc, "R_1s"]; M.at[k, "t_pls"] = s.at[hc, "t_avg"]
    if tduz:
        ok = M.t_pls.notna()
        M.loc[ok, "R_1s"] = M.loc[ok, "R_1s"] * np.exp(KAT * (M.loc[ok, "t_pls"] - 25.0))
    fn = os.path.join(veri, f"kit_cu_R_{'tduz' if tduz else ''}{'cift' if cift else ''}.csv")
    M.to_csv(fn, index=False)
    return fn


_orj = O.yukle


def yukle_var(cu_csv, kosul_csv, rd="R_1s", soc=50, egitim=True, r0="ilk"):
    if r0 != "ort2":
        return _orj(cu_csv, kosul_csv, rd=rd, soc=soc, egitim=egitim, r0=r0)
    m = _orj(cu_csv, kosul_csv, rd=rd, soc=soc, egitim=egitim, r0="ilk")
    z2 = m.groupby("hucre").z.transform(lambda s: s.iloc[1] if len(s) > 1 else 0.0)
    duz = np.log((1 + np.exp(z2)) / 2)          # R0_yeni / R_ilk
    m["z"] = m.z - duz
    m["R0"] = m.R0 * np.exp(duz)
    return m


O.yukle = yukle_var

tduz = V in ("tduz", "hepsi"); cift = V in ("cift", "hepsi"); r0 = "ort2" if V in ("r0ort2", "hepsi") else "ilk"
fn = csv_yap(tduz, cift) if (tduz or cift) else cu0
et = f"VERI_{V}"
out = os.path.join(G, "cikti")
print("varyant", V, "| veri", fn, "| r0", r0, flush=True)
sys.argv = ["dondur.py", fn, ks, out, "R_1s", "50", r0, "0", et]
runpy.run_path(os.path.join(HERE, "dondur.py"), run_name="__main__")
sys.argv = ["ek_taban.py", fn, ks, out, "R_1s", "50", r0, et]
runpy.run_path(os.path.join(HERE, "ek_taban.py"), run_name="__main__")
sys.argv = ["wltc_sina.py", fn, ks, out, os.path.join(out, f"dondurulmus_{et}.json"), os.path.join(out, f"ek_taban_{et}.json")]
runpy.run_path(os.path.join(HERE, "wltc_sina.py"), run_name="__main__")
