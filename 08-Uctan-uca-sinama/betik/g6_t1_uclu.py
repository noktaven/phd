# Uçtan uca sınama T1 eki: tek eğri, ANA_B2 ve İKİZ'in AYNI hücrelerde eşli karşılaştırması (Şekil 8 için). Yalnız reol_hucre.csv okunur.
# Zaman: ölçülen ve üç kestiricinin de test içinde (İKİZ için kapsam içinde) kesiştiği hücreler.
# x: ölçülen kesişmesi olan ve üç kestiricinin de x̂*'ı tanımlı olduğu hücreler. Koşul bootstrap'ı (WLTC koşulları), B = 10000.
# Kullanım: python g6_t1_uclu.py <reol_hucre.csv> <cikti>
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import g6_yardimci as Y

UC = ["TEK_EGRI_fED", "ANA_B2", "IKIZ", "KOPYA"]
B = 10000
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def main():
    hf, out = sys.argv[1:3]
    H = pd.read_csv(hf)
    H = H[(H.kume == "WLTC") & H.model.isin(UC)]
    rows = []
    for (olcum, esik), g in H.groupby(["olcum", "esik"]):
        for alan, col, kosul in (("efc", "hata_efc", "durum"), ("gun", "hata_gun", "durum"), ("pct", "hata_pct_efc", "durum"), ("x", "hata_x", "x")):
            P = g.pivot_table(index=["hucre", "parameter_id"], columns="model", values=col, aggfunc="first")
            P = P.dropna(subset=[m for m in UC if m in P.columns and m != "KOPYA"])
            if not len(P):
                continue
            P = P.reset_index()
            pids = np.array(sorted(P.parameter_id.unique()))
            idx = Y.boot_idx(len(pids), B, 23)
            st = {}
            for m in UC:
                if m not in P.columns:
                    continue
                e = P[["parameter_id", m]].dropna()
                gr = e.groupby("parameter_id")[m]
                n = gr.size().reindex(pids).fillna(0).values
                sa = gr.apply(lambda v: np.abs(v).sum()).reindex(pids).fillna(0).values
                s1 = gr.sum().reindex(pids).fillna(0).values
                with np.errstate(invalid="ignore", divide="ignore"):
                    st[m] = sa[idx].sum(1) / n[idx].sum(1)
                rows.append(dict(olcum=olcum, esik=esik, alan=alan, model=m, n_hucre=int(n.sum()), n_kosul=int((n > 0).sum()),
                                 kosullar=";".join(str(int(p)) for p, v in zip(pids, n) if v > 0),
                                 yan=float(s1.sum() / n.sum()), mae=float(sa.sum() / n.sum()), mae_GA="%.3g–%.3g" % Y.ga(st[m])))
            for a, b in (("TEK_EGRI_fED", "ANA_B2"), ("TEK_EGRI_fED", "IKIZ"), ("ANA_B2", "IKIZ")):
                d = st[a] - st[b]
                rows.append(dict(olcum=olcum, esik=esik, alan=alan, model=f"{a}-{b}", n_hucre=len(P), fark_GA="%.3g–%.3g" % Y.ga(d),
                                 P_ikinci_iyi=float(np.nanmean(d > 0)),
                                 mae=float(P[a].abs().mean() - P[b].abs().mean())))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out, "reol_uclu.csv"), index=False)
    for (olcum, esik), s in S.groupby(["olcum", "esik"]):
        print(f"\n== {olcum}, R/R0 = {esik}: aynı hücrelerde tek eğri / ANA_B2 / İKİZ (KOPYA bilgi için) ==")
        print(s[["alan", "model", "n_hucre", "n_kosul", "yan", "mae", "mae_GA", "fark_GA", "P_ikinci_iyi", "kosullar"]].round(4).to_string(index=False))


if __name__ == "__main__":
    main()
