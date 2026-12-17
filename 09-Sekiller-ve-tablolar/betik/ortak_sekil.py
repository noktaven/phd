"""Şekil çalışması ortak çizim ayarları: boyut, yazı, renk, işaret, kaydetme, manifest.

Renkler dataviz becerisinin doğrulayıcısından geçti (scripts/validate_palette.js,
--pairs all, açık zemin): sıcaklık dörtlüsü #184f95, #5598e7, #eb6834, #a8201a;
en kötü CVD ΔE 19,3, normal görüş ΔE 19,8. 10 °C mavisi 3:1 altında (2,91), bu yüzden
her şekilde açıklama kutusu ve işaret kenarı var.
"""
import csv
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402

MM = 1 / 25.4
W1, W15, W2 = 90 * MM, 140 * MM, 190 * MM  # tek, bir buçuk, çift sütun (inç)

T_RENK = {0.0: "#184f95", 10.0: "#5598e7", 25.0: "#eb6834", 40.0: "#a8201a"}
T_SIRA = [0.0, 10.0, 25.0, 40.0]
# şarj akımı → işaret; takvim (şarj yok) → elmas
CHG_ISARET = {0.0: "D", 0.33: "o", 1.0: "s", 1.67: "^"}
CHG_AD = {0.0: "calendar (no charge)", 0.33: "0.33C charge", 1.0: "1C charge", 1.67: "1.67C charge"}

# model / taban kimlik renkleri (dataviz kategorik sırası; sıcaklık renklerinden ayrı anlam)
MODEL_RENK = {
    "ANA_B2": "#2a78d6", "TEK_EGRI_fED": "#eb6834", "US_YASASI": "#1baf7a",
    "LUH_FORMUL": "#6250d6", "D2f_iki_yol": "#e87ba4", "KOPYA": "#52514e",
    "B3_uc": "#008300", "B1_T": "#eda100", "IKIZ": "#008300", "SIGMA_W": "#8a8985", "SIFIR": "#e87ba4",
}
MODEL_AD = {
    "ANA_B2": "Frozen model", "TEK_EGRI_fED": "Single curve", "US_YASASI": "Power law",
    "LUH_FORMUL": "Proportional rule (Luh)", "D2f_iki_yol": "Two-pathway form",
    "KOPYA": "Replicate floor", "B3_uc": "Frozen model + T×charge", "B1_T": "Temperature-only model",
    "IKIZ": "Twin condition", "SIGMA_W": "σw floor", "SIFIR": "No-change predictor",
}
MUREKKEP = "#1f1f1e"
IKINCIL = "#52514e"
IZGARA = "#e4e3df"


def stil():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial", "DejaVu Sans"],
        "font.size": 8, "axes.labelsize": 8, "axes.titlesize": 8,
        "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "lines.linewidth": 1.0, "lines.markersize": 3.5,
        "axes.edgecolor": IKINCIL, "axes.labelcolor": MUREKKEP, "text.color": MUREKKEP,
        "xtick.color": IKINCIL, "ytick.color": IKINCIL,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": False, "grid.color": IZGARA, "grid.linewidth": 0.5,
        "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "pdf.fonttype": 42, "ps.fonttype": 42,
        "svg.fonttype": "none",
    })


def panel_etiket(ax, harf, x=-0.14, y=1.04):
    ax.text(x, y, f"({harf})", transform=ax.transAxes, fontsize=9, fontweight="bold",
            va="bottom", ha="left")


def T_aciklama(ax, **kw):
    h = [Line2D([], [], color=T_RENK[t], marker="o", ls="", mec="white", mew=0.4, ms=5,
                label=f"{int(t)} °C") for t in T_SIRA]
    return ax.legend(handles=h, title="Aging temperature", **kw)


def chg_aciklama(ax, anahtarlar=(0.33, 1.0, 1.67), **kw):
    h = [Line2D([], [], color=IKINCIL, marker=CHG_ISARET[c], ls="", mfc="white", ms=4.5,
                label=CHG_AD[c]) for c in anahtarlar]
    return ax.legend(handles=h, **kw)


def kaydet(fig, cikti, ad, dpi=600):
    os.makedirs(cikti, exist_ok=True)
    fig.savefig(os.path.join(cikti, f"{ad}.png"), dpi=dpi)
    fig.savefig(os.path.join(cikti, f"{ad}.pdf"))
    plt.close(fig)


class Manifest:
    """Her şekil/tablo kendi parça manifestini yazar: cikti/manifest_parca/<oge>.csv.
    hepsi.py parçaları cikti/manifest.csv'de birleştirir."""
    ALANLAR = ["oge", "betik", "girdiler", "sayi", "deger", "kaynak_dosya", "kaynak_satir"]

    def __init__(self, oge, betik, girdiler):
        self.oge, self.betik = oge, os.path.basename(betik)
        self.girdiler = ";".join(os.path.basename(g) for g in girdiler)
        self.satirlar = []

    def ekle(self, sayi, deger, kaynak_dosya, kaynak_satir):
        if isinstance(deger, float):
            deger = f"{deger:.6g}"
        self.satirlar.append(dict(oge=self.oge, betik=self.betik, girdiler=self.girdiler, sayi=sayi,
                                  deger=deger, kaynak_dosya=os.path.basename(kaynak_dosya),
                                  kaynak_satir=kaynak_satir))

    def yaz(self, cikti):
        d = os.path.join(cikti, "manifest_parca")
        os.makedirs(d, exist_ok=True)
        if not self.satirlar:
            self.ekle("(sayı yok)", "", "", "")
        with open(os.path.join(d, f"{self.oge}.csv"), "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=self.ALANLAR)
            w.writeheader()
            w.writerows(self.satirlar)


def md_tablo(df, yol, notlar=None, ondalik=None):
    """pandoc boru tablosu."""
    ondalik = ondalik or {}
    bas = "| " + " | ".join(str(c) for c in df.columns) + " |"
    ayr = "|" + "|".join("---" for _ in df.columns) + "|"
    sat = []
    for _, r in df.iterrows():
        h = []
        for c in df.columns:
            v = r[c]
            if isinstance(v, float):
                h.append("" if v != v else f"{v:.{ondalik.get(c, 3)}f}")
            else:
                h.append(str(v))
        sat.append("| " + " | ".join(h) + " |")
    metin = "\n".join([bas, ayr] + sat) + "\n"
    if notlar:
        metin += "\n" + "\n".join(notlar) + "\n"
    with open(yol, "w", encoding="utf-8") as f:
        f.write(metin)
