"""Cozumleme A'nin %20 duzeyindeki birincil sinamasinin gucu, yalniz sentetik veriyle (gercek veri okunmaz).

Kullanim: python -I -X utf8 guc_hesabi.py <cikti.txt>

Varsayimlar (plan 4.4; on denetimde %20'ye 7 kosulda 18 hucre ulasiyor, kosul basina dagilim varsayimdir):
  K = 7 kosul, hucre sayilari [3, 3, 3, 3, 2, 2, 2]; ayrica K = 6 icin [3, 3, 3, 3, 2, 2].
  Kosul ici standart sapma 1; kosul etkilerinin standart sapmasi tau (normal).
  Sinama: tek yonlu varyans cozumlemesinin F'si; esik F dagiliminin 0,95 dilimi (permutasyon sinamasina yaklasim).
Her tau icin 20 000 yineleme, tohum 1. Yazilanlar: guc ve gozlenen orani r = sigma_b / sigma_w'nin ortancasi.
"""
import sys

import numpy as np
from scipy import stats

TAU = [0.0, 0.5, 0.75, 1.0, 1.25, 1.5, 2.0, 3.0]
DUZENLER = {"K=7 (3,3,3,3,2,2,2)": [3, 3, 3, 3, 2, 2, 2], "K=6 (3,3,3,3,2,2)": [3, 3, 3, 3, 2, 2]}
YINELEME = 20000


def main():
    rng = np.random.default_rng(1)
    satir = ["Cozumleme A, %20 duzeyi, birincil sinamanin gucu (sentetik; alfa = 0,05)", ""]
    for ad, n in DUZENLER.items():
        n = np.array(n)
        K, N = len(n), int(n.sum())
        esik = stats.f.ppf(0.95, K - 1, N - K)
        grup = np.repeat(np.arange(K), n)
        satir.append(f"{ad}: N = {N}, F esigi = {esik:.3f}")
        satir.append("  tau/sigma_w | guc  | gozlenen r ortancasi")
        for tau in TAU:
            etki = rng.normal(0.0, tau, size=(YINELEME, K)) if tau > 0 else np.zeros((YINELEME, K))
            z = etki[:, grup] + rng.normal(0.0, 1.0, size=(YINELEME, N))
            ort = np.stack([z[:, grup == c].mean(axis=1) for c in range(K)], axis=1)
            ss_ic = sum(((z[:, grup == c] - ort[:, [c]]) ** 2).sum(axis=1) for c in range(K))
            genel = z.mean(axis=1, keepdims=True)
            ss_ara = (n[None, :] * (ort - genel) ** 2).sum(axis=1)
            F = (ss_ara / (K - 1)) / (ss_ic / (N - K))
            sw = np.sqrt(ss_ic / (N - K))
            sb = ort.std(axis=1, ddof=1)
            satir.append(f"  {tau:11.2f} | {np.mean(F > esik):.3f} | {np.median(sb / sw):.2f}")
        satir.append("")
    open(sys.argv[1], "w", encoding="utf-8", newline="\n").write("\n".join(satir))
    print("\n".join(satir))


if __name__ == "__main__":
    main()
