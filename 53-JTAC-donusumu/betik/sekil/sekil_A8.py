"""Fig. A.8: önceden belirlenmiş yeniden analizin üç karşılaştırması (K1, K2, K3).
Hesap yapmaz; tek WLTC sınamasının değişmemiş çıktısındaki sayıları çizer.
(a) Birincil çözümleme (kayıp <= %30): puan farkı A - B, %98,33 aralık, +-0,010 eşdeğerlik payı.
(b) 0,10 genişliğindeki kayıp aralıklarında aynı farklar (%95 aralık; ikincil, karar yok; bant yok, %30 sınırında kesikli çizgi). Koşul sayısı 6'dan az olan
    aralıklar dondurulmuş kurala göre "yetersiz"dir ve içi boş işaretle çizilir.
Girdi: 19-WLTCsiz-bagimsiz-deneme/cikti/sinama/s2_karsilastirma.csv ve s2_dilim_farklar.csv.
Kullanım: python sekil_A8.py <s2_karsilastirma.csv> <s2_dilim_farklar.csv> <09 betik klasörü> <çıktı klasörü>
Adım 53 (JTAC biçimi): 20-Kor-sinamanin-islenmesi/betik/sekil_A8.py kopyası; üçüncü argüman artık adım 53'ün
ortak_sekil.py klasörü. Yalnız biçim değişti (174 mm, yazı 8 pt, eksen adları Büyüklük/birim; "ln units" boyutsuz
olduğu için eksen adından çıktı, şekil başlığında var; panel başlıkları kaldırıldı, içerikleri şekil başlığında). Veri aynı.
"""
import csv
import sys

kars_yol, dilim_yol, betik09, cikti = sys.argv[1:5]
sys.path.insert(0, betik09)
import ortak_sekil as O  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

O.stil()
DELTA = 0.010
AD = {"K1": "K1: model − single curve", "K2": "K2: matched condition − single curve", "K3": "K3: model − matched condition"}
RENK = {"K1": O.MODEL_RENK["ANA_B2"], "K2": O.MODEL_RENK["IKIZ"], "K3": O.IKINCIL}
ISARET = {"K1": "s", "K2": "^", "K3": "D"}


def oku(yol):
    with open(yol, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


kars = [r for r in oku(kars_yol) if r["cozumleme"] == "birincil"]
dilim = [r for r in oku(dilim_yol) if r["cozumleme"] == "dilim 0.10" and r["karsilastirma"][:2] in AD]
assert len(kars) == 3 and len(dilim) == 15, (len(kars), len(dilim))
assert all(abs(float(r["guven_duzeyi"]) - 0.98333) < 1e-4 for r in kars)
assert all(abs(float(r["guven_duzeyi"]) - 0.95) < 1e-9 for r in dilim)

fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(O.W2, 88 * O.MM), gridspec_kw={"width_ratios": [1.25, 1.1], "wspace": 0.34})

# (a) birincil
ax1.axvspan(-DELTA, DELTA, color="#ecebe7", lw=0)
ax1.axvline(0, color=O.IKINCIL, lw=0.6)
for i, r in enumerate(kars):
    k = r["karsilastirma"][:2]
    f, a, u = float(r["fark"]), float(r["alt"]), float(r["ust"])
    y = 2 - i
    ax1.plot([a, u], [y, y], color=RENK[k], lw=1.4, solid_capstyle="butt")
    ax1.plot(f, y, marker=ISARET[k], color=RENK[k], mec="white", mew=0.5, ms=6, ls="")
    ax1.text(0.0128, y + 0.22, f"A lower in {r['A_iyi']} of {r['n_kosul']}", va="center", ha="right", fontsize=O.PT, color=O.IKINCIL)
ax1.set_yticks([2, 1, 0])
ax1.set_yticklabels(["K1", "K2", "K3"])
ax1.set_ylim(-0.6, 2.6)
ax1.set_xlim(-0.020, 0.013)
ax1.set_xticks([-0.020, -0.015, -0.010, -0.005, 0.0, 0.005, 0.010])  # eski şekildeki tikler
ax1.set_xlabel("Difference in score, A − B")
O.panel_etiket(ax1, "a", x=-0.14, y=1.0)

# (b) kayıp aralıkları
# (b)'de eşdeğerlik bandı çizilmez: pay yalnız birincil kararın aracıdır (cikti/son_tur_karar.md, Ö1).
ax2.axhline(0, color=O.IKINCIL, lw=0.6)
# birincil aralığın (kayıp <= %30) sınırı: sağdaki iki aralık birincil aralığın dışındadır
ax2.axvline(2.5, color=O.IKINCIL, lw=0.7, ls=(0, (4, 3)))
araliklar = sorted({(float(r["alt_q"]), float(r["ust_q"])) for r in dilim})
kayma = {"K1": -0.2, "K2": 0.0, "K3": 0.2}
for r in dilim:
    k = r["karsilastirma"][:2]
    x = araliklar.index((float(r["alt_q"]), float(r["ust_q"]))) + kayma[k]
    f, a, u = float(r["fark"]), float(r["alt"]), float(r["ust"])
    yeterli = int(r["n_kosul"]) >= 6
    ax2.plot([x, x], [a, u], color=RENK[k], lw=1.2, solid_capstyle="butt", alpha=1.0 if yeterli else 0.55)
    ax2.plot(x, f, marker=ISARET[k], color=RENK[k], mfc=RENK[k] if yeterli else "white", mec=RENK[k] if not yeterli else "white",
             mew=0.6, ms=5.5, ls="")
ax2.set_xticks(range(len(araliklar)))
etiket = []
for a_q, u_q in araliklar:
    n = {r["karsilastirma"][:2]: r["n_kosul"] for r in dilim if float(r["alt_q"]) == a_q}
    etiket.append(f"{int(round(a_q * 100))}–{int(round(u_q * 100))}\n{n['K1']}/{n['K2']}/{n['K3']}")  # 8 pt'de sığsın diye boşluksuz
ax2.set_xticklabels(etiket)
ax2.set_xlabel("Capacity fade range/%")
ax2.set_ylabel("Difference in score, A − B")
from matplotlib.lines import Line2D  # noqa: E402
ax2.legend(handles=[Line2D([], [], color=RENK[k], marker=ISARET[k], ls="-", lw=1.2, ms=5, mec="white", mew=0.5, label=AD[k]) for k in ("K1", "K2", "K3")],
           loc="lower center", bbox_to_anchor=(0.5, 0.0), bbox_transform=fig.transFigure, ncol=3, handlelength=1.5,
           columnspacing=1.5, borderaxespad=0.15)
O.panel_etiket(ax2, "b", x=-0.15, y=1.0)
fig.subplots_adjust(left=0.06, right=0.99, top=0.955, bottom=0.235)
O.kaydet(fig, cikti, "EkS8")
print("yazildi:", cikti, "EkS8.png / EkS8.pdf")
