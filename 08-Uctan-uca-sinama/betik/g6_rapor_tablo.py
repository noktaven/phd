# Uçtan uca sınama: rapor için koşul başına özet tablo (reol_kosul.csv'den; yeni hesap yok). Kullanım: python g6_rapor_tablo.py <reol_kosul.csv> <cikti>
import sys, os
import pandas as pd
try:
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
K = pd.read_csv(sys.argv[1])
K = K[(K.kume == "WLTC") & (K.olcum == "ham")]
rows = []
for (esik, pid), g in K.groupby(["esik", "parameter_id"]):
    r = g.iloc[0]
    row = dict(esik=esik, parameter_id=pid, T=r["T"], chg=r.chg, soc=r.soc, n_olc=int(r.n_olc_ulasti), olc_x=r.olc_x, olc_gun=r.olc_gun,
               olc_efc=r.olc_efc, sira_olc=r.sira_olc)
    for m in ("TEK_EGRI_fED", "ANA_B2", "IKIZ", "D2f_iki_yol"):
        s = g[g.model == m].iloc[0]
        row[f"{m}_x"] = s.kes_x_ters
        row[f"{m}_hata_efc"] = s.hata_efc
        row[f"{m}_hata_gun"] = s.hata_gun
        row[f"{m}_n_ikisi"] = int(s.n_ikisi)
        row[f"{m}_sira"] = s.sira_kes
    rows.append(row)
T = pd.DataFrame(rows)
T.to_csv(os.path.join(sys.argv[2], "reol_kosul_rapor.csv"), index=False)
for esik in (1.25, 1.5):
    t = T[T.esik == esik]
    print(f"\n== R/R0 = {esik} ==")
    print(t[["parameter_id", "T", "chg", "soc", "n_olc", "olc_x", "olc_efc", "sira_olc", "TEK_EGRI_fED_x", "ANA_B2_x", "IKIZ_x",
             "TEK_EGRI_fED_hata_efc", "ANA_B2_hata_efc", "IKIZ_hata_efc", "TEK_EGRI_fED_sira", "ANA_B2_sira", "IKIZ_sira"]].round(3).to_string(index=False))
