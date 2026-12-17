"""Bir notlar dosyasindaki birebir alintilari kaynak metin dosyalarinda arar.

Kullanim:
  python -I -X utf8 alinti_denetle.py <notlar.md> <kaynak_klasoru> <cikti.txt>

Notlardaki alinti satiri bicimi:
  > [<dosya.txt>, s. <n>] “<alinti>”

Kaynak metin "=== SAYFA n" satirlariyla sayfalara bolunmustur (pypdf ciktisi).
Karsilastirma: NFKC, NUL karakteri silinir, butun bosluklar silinir (pypdf
kelimeleri bitistirebiliyor). Dort turde aranir:
  ham            : yalniz bosluk silinmis metin
  heceli         : satir sonundaki '-' ile alt satir birlestirilmis
  satirno        : satir sonundaki 1-4 haneli sayi (ön baskilarin satir numarasi) silinmis
  satirno+heceli : ikisi birden
"ham" disindaki turlerde bulunan alintilar ayrica isaretlenir (elle bakilsin).
Cikti: her alinti icin dosya, yazilan sayfa, bulundugu sayfa(lar), tur, durum.
"""
import re
import sys
import unicodedata
from pathlib import Path

RE_ALINTI = re.compile(r"^>\s*\[(?P<dosya>[^,\]]+),\s*s\.\s*(?P<s>\d+)\]\s*“(?P<a>.+)”\s*$")
RE_SAYFA = re.compile(r"^=== SAYFA (\d+)\s*$")


def norm(s):
    s = unicodedata.normalize("NFKC", s.replace("\x00", ""))
    return re.sub(r"\s+", "", s)


def sayfalar(metin):
    """[(sayfa_no, [satirlar])]"""
    out, no, buf = [], 0, []
    for satir in metin.splitlines():
        m = RE_SAYFA.match(satir)
        if m:
            if buf or no:
                out.append((no, buf))
            no, buf = int(m.group(1)), []
        else:
            buf.append(satir)
    out.append((no, buf))
    return out


def turler(satirlar):
    satirno = [re.sub(r"\s*\d{1,4}\s*$", "", x) for x in satirlar]
    def heceli(ls):
        return re.sub(r"-\n", "", "\n".join(ls))
    return {
        "ham": norm("\n".join(satirlar)),
        "heceli": norm(heceli(satirlar)),
        "satirno": norm("\n".join(satirno)),
        "satirno+heceli": norm(heceli(satirno)),
    }


def main():
    notlar, kaynak, cikti = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
    onbellek = {}
    satirlar_out = []
    sayac = {"TAMAM": 0, "SAYFA FARKLI": 0, "BULUNAMADI": 0}
    for no, satir in enumerate(notlar.read_text(encoding="utf-8").splitlines(), 1):
        m = RE_ALINTI.match(satir.strip())
        if not m:
            continue
        dosya, s_yazilan, alinti = m.group("dosya").strip(), int(m.group("s")), m.group("a")
        if dosya not in onbellek:
            metin = (kaynak / dosya).read_text(encoding="utf-8", errors="replace")
            sp = sayfalar(metin)
            tum = [x for _, ls in sp for x in ls]
            onbellek[dosya] = ([(n, turler(ls)) for n, ls in sp], turler(tum))
        sayfa_turleri, tum_turler = onbellek[dosya]
        q = norm(alinti)
        bulunan_tur = next((t for t in ("ham", "heceli", "satirno", "satirno+heceli") if q in tum_turler[t]), None)
        if bulunan_tur is None:
            durum, yerler = "BULUNAMADI", "-"
        else:
            yer = [n for n, tt in sayfa_turleri if q in tt[bulunan_tur]]
            yerler = ",".join(str(n) for n in yer) if yer else "sayfa gecisli"
            durum = "TAMAM" if s_yazilan in yer else "SAYFA FARKLI"
        sayac[durum] += 1
        kisa = alinti if len(alinti) <= 90 else alinti[:87] + "..."
        satirlar_out.append(
            f"[{durum}] notlar satir {no} | {dosya} | yazilan s. {s_yazilan} | bulunan s. {yerler} | tur {bulunan_tur or '-'}\n    {kisa}")
    ozet = f"Alinti: {sum(sayac.values())}; TAMAM {sayac['TAMAM']}, SAYFA FARKLI {sayac['SAYFA FARKLI']}, BULUNAMADI {sayac['BULUNAMADI']}"
    cikti.write_text(f"Kaynak: {notlar.name}\n{ozet}\n\n" + "\n".join(satirlar_out) + "\n", encoding="utf-8")
    print(ozet)


if __name__ == "__main__":
    main()
