"""Şekil çalışması ortak çizim ayarları: boyut, yazı, renk, işaret, kaydetme, manifest.

Adım 53 (JTAC biçimi): 09-Sekiller-ve-tablolar/betik/ortak_sekil.py'nin kopyası; değişenler:
  - genişlikler JTAC'ın son boyutu: tam sayfa 174 mm, tek sütun 84 mm (şekiller bu boyutta çizilir, ölçeklenmez)
  - bütün yazılar Arial, son boyutta 8 pt (panel harfi 10 pt kalın); matematik yazısı da Arial (mathtext custom)
  - panel harfi parantezsiz küçük harf (a, b, c)
  - kaydet(): PDF (yazı gömülü, Type 42), PNG 600 dpi RGB (alfa kanalı yok), saydam öğe yoksa EPS (Type 42 gömülü);
    saydam öğe varsa EPS yazılmaz ve nedeni eps_durumu.csv'ye yazılır
  - boş (NaN) ısı haritası hücreleri saydam yerine beyaz (bkz. bos_beyaz); zemin zaten beyaz, görünüm aynı
Renkler, işaretler ve adlar değişmedi.

Renkler dataviz becerisinin doğrulayıcısından geçti (scripts/validate_palette.js,
--pairs all, açık zemin): sıcaklık dörtlüsü #184f95, #5598e7, #eb6834, #a8201a;
en kötü CVD ΔE 19,3, normal görüş ΔE 19,8. 10 °C mavisi 3:1 altında (2,91), bu yüzden
her şekilde açıklama kutusu ve işaret kenarı var.
"""
import csv
import io
import os

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.collections import Collection  # noqa: E402
from matplotlib.colors import to_rgba_array  # noqa: E402
from matplotlib.image import AxesImage  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch  # noqa: E402

MM = 1 / 25.4
W_TAM, W_SUTUN = 174 * MM, 84 * MM  # JTAC: tek sütunlu metin alanı 174 mm, çift sütunlu 84 mm (inç)
W1, W15, W2 = W_SUTUN, W_TAM, W_TAM  # eski adlar korunur; bir buçuk sütun JTAC'ta yok, tam genişliğe çıktı
PT = 8  # son boyutta yazı (pt)
PT_PANEL = 10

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

# eksen adlarında sık geçenler (JTAC: Büyüklük/birim; tek harfli değişken eğik)
X_KAYIP = "Capacity fade $x$/%"
RR0 = "$R/R_0$"


def stil():
    plt.rcParams.update({
        "font.family": "sans-serif",
        "font.sans-serif": ["Arial"],
        "mathtext.fontset": "custom", "mathtext.rm": "Arial", "mathtext.it": "Arial:italic",
        "mathtext.bf": "Arial:bold", "mathtext.sf": "Arial", "mathtext.fallback": None,
        "font.size": PT, "axes.labelsize": PT, "axes.titlesize": PT,
        "xtick.labelsize": PT, "ytick.labelsize": PT, "legend.fontsize": PT, "legend.title_fontsize": PT,
        "axes.linewidth": 0.6, "xtick.major.width": 0.6, "ytick.major.width": 0.6,
        "xtick.minor.width": 0.4, "ytick.minor.width": 0.4,
        "xtick.major.size": 2.5, "ytick.major.size": 2.5,
        "lines.linewidth": 1.0, "lines.markersize": 3.5,
        "axes.edgecolor": IKINCIL, "axes.labelcolor": MUREKKEP, "text.color": MUREKKEP,
        "xtick.color": IKINCIL, "ytick.color": IKINCIL,
        "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": False, "grid.color": IZGARA, "grid.linewidth": 0.5,
        "legend.frameon": False, "figure.facecolor": "white", "axes.facecolor": "white",
        "savefig.facecolor": "white", "pdf.fonttype": 42, "ps.fonttype": 42,
        "ps.papersize": "figure", "svg.fonttype": "none",
    })


def panel_etiket(ax, harf, x=-0.14, y=1.04):
    ax.text(x, y, harf, transform=ax.transAxes, fontsize=PT_PANEL, fontweight="bold", va="bottom", ha="left")


def T_aciklama(ax, **kw):
    h = [Line2D([], [], color=T_RENK[t], marker="o", ls="", mec="white", mew=0.4, ms=5,
                label=f"{int(t)} °C") for t in T_SIRA]
    return ax.legend(handles=h, title="Aging temperature", **kw)


def chg_aciklama(ax, anahtarlar=(0.33, 1.0, 1.67), **kw):
    h = [Line2D([], [], color=IKINCIL, marker=CHG_ISARET[c], ls="", mfc="white", ms=4.5,
                label=CHG_AD[c]) for c in anahtarlar]
    return ax.legend(handles=h, **kw)


def bos_beyaz(cmap):
    """Isı haritasında boş (NaN) hücre: saydam yerine beyaz (EPS saydamlığı taşımaz; zemin beyaz, görünüm aynı)."""
    cmap = cmap.copy()
    cmap.set_bad("white")
    return cmap


def saydamlar(fig):
    """0 < alfa < 1 olan görünür öğeler ve saydam pikselli görüntüler (EPS bunları taşıyamaz)."""
    out = set()
    for a in fig.findobj(lambda o: isinstance(o, (Line2D, Patch, Collection, AxesImage))):
        if not a.get_visible() or (getattr(a, "axes", None) is not None and not a.axes.get_visible()):
            continue
        al = a.get_alpha()
        if al is not None and 0 < al < 1:
            out.add(f"{type(a).__name__} alfa={al:g}")
        renkler = []
        if isinstance(a, Line2D):
            renkler = [a.get_color(), a.get_markerfacecolor(), a.get_markeredgecolor()]
        elif isinstance(a, Patch):
            renkler = [a.get_facecolor(), a.get_edgecolor()]
        elif isinstance(a, Collection):
            renkler = [c for c in (a.get_facecolors(), a.get_edgecolors()) if len(c)]
        elif isinstance(a, AxesImage):
            if (np.asarray(a.to_rgba(a.get_array()))[..., 3] < 1).any():
                out.add("AxesImage saydam piksel")
        for c in renkler:
            try:
                aa = to_rgba_array(c)[:, 3]
            except (ValueError, TypeError):
                continue
            if ((aa > 0) & (aa < 1)).any():
                out.add(f"{type(a).__name__} renginde alfa")
    return sorted(out)


def kaydet(fig, cikti, ad, dpi=600):
    os.makedirs(cikti, exist_ok=True)
    fig.savefig(os.path.join(cikti, f"{ad}.pdf"))
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=dpi)
    buf.seek(0)
    from PIL import Image
    im = Image.open(buf)
    rgba = np.asarray(im)
    assert rgba[..., 3].min() == 255, f"{ad}: PNG'de saydam piksel var"
    im.convert("RGB").save(os.path.join(cikti, f"{ad}.png"), dpi=(dpi, dpi))
    s = saydamlar(fig)
    if s:
        durum = "yazilmadi: saydam oge (" + "; ".join(s) + ")"
        if os.path.exists(os.path.join(cikti, f"{ad}.eps")):
            os.remove(os.path.join(cikti, f"{ad}.eps"))
    else:
        fig.savefig(os.path.join(cikti, f"{ad}.eps"))
        durum = "yazildi"
    yol = os.path.join(cikti, "eps_durumu.csv")
    satirlar = {}
    if os.path.exists(yol):
        with open(yol, newline="", encoding="utf-8") as f:
            satirlar = {r["sekil"]: r["eps"] for r in csv.DictReader(f)}
    satirlar[ad] = durum
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sekil", "eps"])
        w.writerows(sorted(satirlar.items()))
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
