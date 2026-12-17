# Uçtan uca sınama T2 (kısa): güç ve ısı. WLTC hücreleri, eşit kayıp x = 0,20 / 0,25 / 0,30 (iki CU arasında doğrusal ara değer).
#   göreli ohmik ısı hatası      = R̂/R − 1   (R_1s, ana dondurulmuş JSON)
#   göreli 10 s güç kabiliyeti hatası ≈ R/R̂ − 1 (R_10s dondurulmuş çeşidi; 23:25'te donduruldu = sonradan duyarlılık sınıfı)
# E3: ölçülen R 25 °C'ye çekilerek tekrar (ln R25 = ln R + 0,0196·(T − 25); katsayı R_1s'den, R_10s'e de uygulandı).
# Mutlak örnek: WLTP güç profilinden türetilen akım (cikti\wltc_akim_profili.csv) ile ısı gücü ve 10 s güç.
# Kullanım: python g6_t2_guc_isi.py <kit_cu_R.csv> <kit_kosul.csv> <json_R_1s> <json_R_10s> <wltc_akim_profili.csv> <cikti>
import os
import sys
import json
import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import pandas as pd
import ortak as O
import g6_yardimci as Y

QS = (0.20, 0.25, 0.30)
B = 5000
pd.set_option("display.width", 250)
pd.set_option("display.max_columns", 40)


def seviye(m):
    out = []
    for hc, d in m.groupby("hucre"):
        xs = np.maximum.accumulate(d.x.values)
        r = d.iloc[0]
        for q in QS:
            if not (xs >= q).any():
                continue
            j = int(np.argmax(xs >= q))
            if j == 0 or xs[j] <= xs[j - 1]:
                continue
            w = (q - xs[j - 1]) / (xs[j] - xs[j - 1])
            row = {c: r[c] for c in ("parameter_id", "T", "soc_min", "soc_max", "chg", "u", "cal", "chg_", "dch_", "h100", "d0", "R0", "C0")}
            row.update(hucre=hc, q=q, x=q)
            for c in ("z", "z_T"):
                v = d[c].values
                row[c] = v[j - 1] + w * (v[j] - v[j - 1])
            out.append(row)
    return pd.DataFrame(out)


def main():
    cu, ks, j1, j10, ak, out = sys.argv[1:7]
    print("G6 T2 başlangıç:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    rows, hrows = [], []
    for olcu, js, isaret in (("isi_R1s", j1, +1), ("guc_R10s", j10, -1)):
        D = json.load(open(js, encoding="utf-8"))
        print(f"{olcu}: JSON {os.path.basename(js)} SHA256 {Y.sha(js)} dondurma {D['zaman']} rd={D['rd']}")
        m = O.yukle(cu, ks, rd=D["rd"], soc=D["soc"], egitim=False, r0=D["r0"])
        assert m.parameter_id.min() >= 65
        m = Y.sicaklik_duz(m, rd=D["rd"])
        L = seviye(m)
        for ad in Y.MODELLER:
            zh = Y.tahmin_z(ad, D, L)
            for olcum, zc in (("ham", "z"), ("T25", "z_T")):
                e = np.exp(isaret * (zh - L[zc].values)) - 1          # ısı: R̂/R − 1 ; güç: R/R̂ − 1
                H = L[["hucre", "parameter_id", "T", "chg", "soc_min", "soc_max", "q"]].copy()
                H["olcu"], H["olcum"], H["model"], H["hata"] = olcu, olcum, ad, e * 100
                hrows.append(H)
    H = pd.concat(hrows, ignore_index=True)
    H.to_csv(os.path.join(out, "guc_isi_hucre.csv"), index=False)
    for (olcu, olcum, q, model), g in H.groupby(["olcu", "olcum", "q", "model"]):
        kg = g.groupby("parameter_id").hata
        km = kg.mean()
        en = g.loc[g.hata.abs().idxmax()]
        pids = np.array(sorted(km.index))
        s2 = kg.apply(lambda v: (v ** 2).sum()).reindex(pids).values
        nn = kg.size().reindex(pids).values
        idx = Y.boot_idx(len(pids), B, 5)
        rb = np.sqrt(s2[idx].sum(1) / nn[idx].sum(1))
        rows.append(dict(olcu=olcu, olcum=olcum, q=q, model=model, parameter_id="hepsi", n_hucre=len(g), n_kosul=len(km),
                         ort=g.hata.mean(), rmse=float(np.sqrt((g.hata ** 2).mean())), rmse_GA="%.2f–%.2f" % Y.ga(rb),
                         en_kotu_kosul_ort=float(km.loc[km.abs().idxmax()]), en_kotu_kosul=int(km.abs().idxmax()),
                         en_kotu_hucre=float(en.hata), en_kotu_hucre_ad=en.hucre))
        for pid, gg in g.groupby("parameter_id"):
            rows.append(dict(olcu=olcu, olcum=olcum, q=q, model=model, parameter_id=int(pid), n_hucre=len(gg), ort=gg.hata.mean(),
                             rmse=float(np.sqrt((gg.hata ** 2).mean())), en_kotu_hucre=float(gg.hata.loc[gg.hata.abs().idxmax()])))
    S = pd.DataFrame(rows)
    S.to_csv(os.path.join(out, "guc_isi.csv"), index=False)
    print("\n== özet (WLTC; % ; ısı = R̂/R − 1, güç = R/R̂ − 1) ==")
    s = S[S.parameter_id == "hepsi"]
    for olcu in ("isi_R1s", "guc_R10s"):
        print(f"\n-- {olcu} --")
        print(s[(s.olcu == olcu)].pivot_table(index=["olcum", "model"], columns="q", values=["rmse", "en_kotu_kosul_ort"], aggfunc="first").round(2).to_string())
        print(s[(s.olcu == olcu) & (s.olcum == "ham")][["q", "model", "n_hucre", "n_kosul", "ort", "rmse", "rmse_GA", "en_kotu_kosul", "en_kotu_kosul_ort", "en_kotu_hucre_ad", "en_kotu_hucre"]].round(2).to_string(index=False))
    print("\n== koşul başına (ham; ANA_B2 ve TEK_EGRI_fED; x = 0,30; ortalama hata %) ==")
    k = S[(S.parameter_id != "hepsi") & (S.olcum == "ham") & (S.q == 0.30) & S.model.isin(["ANA_B2", "TEK_EGRI_fED"])]
    print(k.pivot_table(index="parameter_id", columns=["olcu", "model"], values="ort").round(2).to_string())
    # mutlak örnek
    A = pd.read_csv(ak)
    a = A[(A.profil == "tam_WLTC_1800s") & (A.senaryo == "SOC50_3.736V")].iloc[0]
    ax = A[(A.profil == "extra_high") & (A.senaryo == "SOC50_3.736V")].iloc[0]
    m1 = O.yukle(cu, ks, rd="R_1s", soc=50, egitim=False)
    m10 = O.yukle(cu, ks, rd="R_10s", soc=50, egitim=False)
    R0_1 = float(m1.groupby("hucre").R0.first().median()) / 1000
    R0_10 = float(m10.groupby("hucre").R0.first().median()) / 1000
    print(f"\n== mutlak örnek (hücre başına; %50 SOC, OCV 3,736 V; WLTP güç profilinden I_rms tam {a.rms_A:.3f} A, extra high {ax.rms_A:.3f} A; "
          f"BOL R_1s {R0_1 * 1000:.2f} mΩ, R_10s {R0_10 * 1000:.2f} mΩ) ==")
    ex = []
    for q in QS:
        for model in ("ANA_B2", "TEK_EGRI_fED"):
            gi = H[(H.olcu == "isi_R1s") & (H.olcum == "ham") & (H.q == q) & (H.model == model)]
            gp = H[(H.olcu == "guc_R10s") & (H.olcum == "ham") & (H.q == q) & (H.model == model)]
            lv1 = O.seviyeler(m1)
            rr = float(np.exp(lv1[lv1.q == q].z).median())
            Q = a.rms_A ** 2 * R0_1 * rr * 1000            # mW, ölçülen R ile ısı gücü (ortanca hücre)
            Qx = ax.rms_A ** 2 * R0_1 * rr * 1000
            lv10 = O.seviyeler(m10)
            rr10 = float(np.exp(lv10[lv10.q == q].z).median())
            Pk = 2.5 * (3.736 - 2.5) / (R0_10 * rr10)       # W, 10 s güç (V_min = 2,5 V) ölçülen R_10s ile
            e_i = np.sqrt((gi.hata ** 2).mean()) / 100
            e_p = np.sqrt((gp.hata ** 2).mean()) / 100
            ex.append(dict(q=q, model=model, RR0_1s_ortanca=rr, isi_mW_tam=Q, isi_hata_mW_tam_RMSE=Q * e_i, isi_mW_extra_high=Qx,
                           isi_hata_mW_extra_high_RMSE=Qx * e_i, RR0_10s_ortanca=rr10, guc10s_W=Pk, guc_hata_W_RMSE=Pk * e_p,
                           paket_isi_hata_W_tam=Q * e_i * 5760 / 1000))
    E = pd.DataFrame(ex)
    E.to_csv(os.path.join(out, "guc_isi_mutlak_ornek.csv"), index=False)
    print(E.round(3).to_string(index=False))
    print("Not: paket = 96s60p = 5760 hücre (Sci Data Tablo 3). 10 s güç = V_min·(OCV − V_min)/R_10s, V_min = 2,5 V; basit doğrusal devre varsayımı.")
    print("\nbitiş:", datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))


if __name__ == "__main__":
    main()
