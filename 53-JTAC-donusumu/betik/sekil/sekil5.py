"""Şekil 5: model. (a) dondurulmuş çarpan exp(β·s) koşul başına; (b) eğitim LOCO, (c) LOTO hatası – kayıp.
Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/sekil5.py kopyası; yalnız biçim değişti (174 mm, yazı 8 pt,
eksen adları Büyüklük/birim, panel başlıkları kaldırıldı, panel harfi a b c; 8 pt açıklama kutuları sığsın diye
yerleşim iki satır: üstte (a), altta (b) (c); açıklama kutuları sağ sütunda). Veri ve hesap aynı.

Kullanım: sekil5.py <dondurulmus_R_1s_soc50_ilk.json> <boot_parametre_ANA_B2.csv> <kit_kosul.csv>
                   <model_karsilastirma_R_1s_soc50.csv> <plan denetimi egitim_loco_dilim.csv> <ana_carpanlar.csv> <cikti>
(a) Uydurma yok: direnç modeli çalışmasının dondurulmuş katsayıları ve direnç modeli çalışmasının 500 önyükleme satırı yalnız değerlendirilir
    (çarpan = exp(β_u·u + β_I·I_ch + β_V·h100 + β_D·d0)); %95 aralık = önyükleme yüzdelikleri.
    Değişkenler direnç modeli çalışması ortak.py kovaryat() tanımıyla. Yalnız eğitim koşulları (1–64). Denetim: ana_carpanlar.csv.
(b), (c) direnç modeli çalışması model_karsilastirma: LOCO_cev_q* ve LOTO_cev_q* (çevrim hücreleri, eşit kayıp düzeyi).
    Kopya tabanı: plan denetimi egitim_loco_dilim.csv kopya_tabani (aynı 48 çevrim koşulu; plan denetimi hesabı).
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

import ortak_sekil as O  # noqa: E402

json_yol, boot_yol, kosul_yol, kars_yol, d1_yol, carpan_yol, cikti = sys.argv[1:8]
O.stil()
J = json.load(open(json_yol, encoding="utf-8"))["modeller"]["ANA_B2"]
th = J["yorum"]
boot = pd.read_csv(boot_yol)
kos = pd.read_csv(kosul_yol)
kos = kos[kos.parameter_id <= 64].copy()
TREF = 298.15
kos["u"] = 1000.0 * (1.0 / TREF - 1.0 / (kos["T"] + 273.15))
kos["chg_"] = np.where(kos.tur == "takvim", 0.0, kos.chg)
kos["h100"] = (kos.soc_max >= 99.9).astype(float)
kos["d0"] = ((kos.tur != "takvim") & (kos.soc_min <= 0.1)).astype(float)


def carpan(b, u, c, h, d):
    return np.exp(b["beta_u"] * u + b["beta_chg_"] * c + b["beta_h100"] * h + b["beta_d0"] * d)


# denetim: 0 °C ve 40 °C çarpanı (25 °C'ye karşı) ana_carpanlar.csv ile
ac = pd.read_csv(carpan_yol)
for T, satir in [(0.0, 0), (40.0, 1)]:
    u = 1000.0 * (1.0 / TREF - 1.0 / (T + 273.15))
    v = float(np.exp(th["beta_u"] * u))
    assert abs(v - ac.carpan.iloc[satir]) < 1e-6, (T, v, ac.carpan.iloc[satir])

kom = kos.groupby(["T", "chg_", "h100"]).agg(u=("u", "first"), n_kosul=("parameter_id", "size")).reset_index()
satir = []
for _, r in kom.iterrows():
    nokta = carpan(th, r.u, r.chg_, r.h100, 0.0)
    bb = carpan(boot, r.u, r.chg_, r.h100, 0.0)
    satir.append(dict(T=r["T"], chg_=r.chg_, h100=r.h100, n_kosul=r.n_kosul, carpan=nokta,
                      ga_alt=np.percentile(bb, 2.5), ga_ust=np.percentile(bb, 97.5)))
C = pd.DataFrame(satir)
C.to_csv(os.path.join(cikti, "Sekil5a_veri.csv"), index=False)

kars = pd.read_csv(kars_yol)
d1 = pd.read_csv(d1_yol)
qs = [5, 10, 15, 20, 25, 30]
adaylar = [("A_fP", "US_YASASI", "Single curve, power law (2)"),
           ("A_fED", "TEK_EGRI_fED", "Single curve, base curve f(x) (3)"),
           ("B1_T", "B1_T", "Temperature-only model (4)"),
           ("B2_lin", "ANA_B2", "Selected frozen model (7)"),
           ("B3_lin+uc", "B3_uc", "Frozen model + T × charge (8)"),
           ("D2f_pay+h", "D2f_iki_yol", "Two-pathway form (7)")]
ISARET = {"A_fP": "v", "A_fED": "o", "B1_T": "D", "B2_lin": "s", "B3_lin+uc": "^", "D2f_pay+h": "P"}

fig = plt.figure(figsize=(O.W2, 128 * O.MM))
gs = fig.add_gridspec(2, 3, width_ratios=[1, 1, 0.95], wspace=0.12, hspace=0.38, left=0.075, right=0.995,
                      bottom=0.085, top=0.965)
a = fig.add_subplot(gs[0, 0:2])
b = fig.add_subplot(gs[1, 0])
c = fig.add_subplot(gs[1, 1], sharey=b)

# (a)
grup = [(0.0, 0.0), (0.0, 1.0), (0.33, 0.0), (0.33, 1.0), (1.0, 0.0), (1.0, 1.0), (1.67, 0.0), (1.67, 1.0)]
for i, T in enumerate(O.T_SIRA):
    for j, (cg, h) in enumerate(grup):
        s = C[(C["T"] == T) & np.isclose(C.chg_, cg) & (C.h100 == h)]
        if s.empty:
            continue
        r = s.iloc[0]
        xx = i + (j - 3.5) * 0.1
        renk = O.T_RENK[T]
        a.plot([xx, xx], [r.ga_alt, r.ga_ust], color=renk, lw=0.8, zorder=2)
        a.plot(xx, r.carpan, marker=O.CHG_ISARET[cg], ms=4, color=renk, mec=renk, mew=0.8,
               mfc=renk if h == 1 else "white", ls="", zorder=3)
a.axhline(1, color=O.IZGARA, lw=0.8, zorder=1)
a.set_xticks(range(4))
a.set_xticklabels([f"{int(t)}" for t in O.T_SIRA])
a.set_xlim(-0.55, 3.55)
a.set_ylabel("Stress multiplier")
a.set_xlabel("Aging temperature/°C")
h = [Line2D([], [], color=O.IKINCIL, marker=O.CHG_ISARET[k], ls="", mfc="white", ms=4, label=l)
     for k, l in [(0.0, "calendar"), (0.33, "0.33C"), (1.0, "1C"), (1.67, "1.67C")]]
h += [Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mfc=O.IKINCIL, label="SOCmax 100%"),
      Line2D([], [], color=O.IKINCIL, marker="o", ls="", ms=4, mfc="white", label="SOCmax < 100%")]
a.legend(handles=h, loc="center left", bbox_to_anchor=(1.03, 0.5), handletextpad=0.3, labelspacing=0.35)
a.set_ylim(0.45, 1.75)
O.panel_etiket(a, "a", x=-0.085, y=1.0)

# (b), (c)
for ax, on, ad, harf in [(b, "LOCO", "Leave-one-condition-out", "b"), (c, "LOTO", "Leave-one-temperature-out", "c")]:
    for model, renk_k, etiket in adaylar:
        r = kars[kars.model == model].iloc[0]
        y = [r[f"{on}_cev_q{q}"] for q in qs]
        lw = 1.6 if model == "B2_lin" else 0.9
        ax.plot(qs, y, color=O.MODEL_RENK[renk_k], marker=ISARET[model], ms=3.5, lw=lw, mec="white",
                mew=0.4, label=etiket, zorder=4 if model == "B2_lin" else 3)
    ax.plot(100 * d1.q, d1.kopya_tabani, color=O.MODEL_RENK["KOPYA"], ls=(0, (3, 1.5)), lw=0.9,
            label="Replicate floor", zorder=2)
    ax.set_xlabel(O.X_KAYIP)
    ax.set_xticks(qs)
    O.panel_etiket(ax, harf, x=-0.2 if harf == "b" else -0.08, y=1.0)
b.set_ylabel("Error/% of $R$")
b.set_ylim(0, 10.5)
plt.setp(c.get_yticklabels(), visible=False)
hb, lb = b.get_legend_handles_labels()
c.legend(hb, lb, loc="center left", bbox_to_anchor=(1.04, 0.5), handlelength=1.8, labelspacing=0.35,
         title="number of parameters\nin parentheses", alignment="left")
O.kaydet(fig, cikti, "Sekil5")

m = O.Manifest("Sekil5", __file__, [json_yol, boot_yol, kosul_yol, kars_yol, d1_yol, carpan_yol])
v = os.path.join(cikti, "Sekil5a_veri.csv")
m.ekle("çarpan en az", float(C.carpan.min()), v, "carpan min")
m.ekle("çarpan en çok", float(C.carpan.max()), v, "carpan max")
for k in ["beta_u", "beta_chg_", "beta_h100", "beta_d0"]:
    m.ekle(f"ANA_B2 {k}", float(th[k]), json_yol, f"modeller.ANA_B2.yorum.{k}")
for model, _, _ in adaylar:
    r = kars[kars.model == model]
    for q in [25, 30]:
        for on in ["LOCO", "LOTO"]:
            m.ekle(f"{model} {on} x={q}%", float(r[f"{on}_cev_q{q}"].iloc[0]), kars_yol,
                   f"model={model}, {on}_cev_q{q}")
for q in [0.25, 0.3]:
    m.ekle(f"kopya tabanı x={q}", float(d1[abs(d1.q - q) < 1e-9].kopya_tabani.iloc[0]), d1_yol, f"q={q}, kopya_tabani")
m.yaz(cikti)
