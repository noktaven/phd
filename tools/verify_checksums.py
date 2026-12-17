"""Verify the checksum lists recorded during the study against the files in this archive.

Usage (from the archive root):
    uv run --no-project --python 3.12 python -I -X utf8 tools/verify_checksums.py . [--details]

Every list below was written by the analysis scripts at the time of freezing or of a run (see README.md,
"Frozen files and checksums"). The lists themselves are part of the archive and are not modified. Paths inside the
lists are relative to the folder named in REGISTRY; old folder names used in a few lists (for example
"G2-direnc-model" for 04-Direnc-modeli, or absolute paths of the original machine) are mapped to their archive
location by MAP_PREFIXES. Entries that point to files deliberately not distributed (Python caches) are reported as
EXCLUDED, not as failures. The same holds for the authors' internal working notes (INTERNAL_NOTES).

Exit code 0 if no entry is MISMATCH or MISSING, 1 otherwise.
"""
import csv
import hashlib
import os
import re
import sys

ROOT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else ".")
DETAILS = "--details" in sys.argv
BLIND = "WLTCsiz-bagimsiz-deneme"          # the reanalysis folder (C:\WLTCsiz-bagimsiz-deneme on the original machine)
S19 = "19-WLTCsiz-bagimsiz-deneme"

# Internal working notes of the authors named in some lists; not distributed (see README.md)
INTERNAL_NOTES = {"Kararlar.md", "12-kararlar.md", "04-kararlar.md", "yonetici-istemleri.md"}

# Old names and absolute prefixes found in some lists -> archive-relative prefixes
MAP_PREFIXES = [
    (re.compile(r"^.*?/makale-va2/is/"), ""),
    (re.compile(r"^.*?/2-LLM-calisma-alani/"), ""),
    (re.compile(r"^(\.\./)?G2-direnc-model/"), "04-Direnc-modeli/"),
    (re.compile(r"^(\.\./)?G6-uctan-uca/"), "08-Uctan-uca-sinama/"),
    (re.compile(r"^[A-Za-z]:/WLTCsiz-bagimsiz-deneme/"), BLIND + "/"),
]

# (list file, candidate base folders for the paths in it, format)
REGISTRY = [
    (f"{BLIND}/dondurma/LISTE.sha256", [BLIND], "sha256sum"),
    (f"{S19}/cikti/sinama_oncesi_kayit/LISTE.sha256", [BLIND], "sha256sum"),
    (f"{S19}/cikti/sinama_oncesi_kayit/SINAMA_ONCESI_KAYIT.sha256", [f"{S19}/cikti/sinama_oncesi_kayit"], "sha256sum"),
    (f"{S19}/cikti/sinama_oncesi_kayit/SINAMA_ONCESI_KAYIT_EK.sha256", [f"{S19}/cikti/sinama_oncesi_kayit"], "sha256sum"),
    (f"{S19}/cikti/sinama_hash.txt", [S19], "sha256sum"),
    ("04-Direnc-modeli/cikti/dondurma_hash.csv", ["04-Direnc-modeli/cikti"], "csv:dosya:sha256"),
    ("04-Direnc-modeli/cikti/olcut_hakem_esdegerlik.sha256", [""], "sha256sum"),
    ("10-Makale-metni/cikti/dondurma_sha256.log", [""], "sha256sum"),
    ("08-Uctan-uca-sinama/cikti/t5_kural_sha256.txt", ["08-Uctan-uca-sinama"], "sha256sum"),
    ("36-Sicaklik-ici-oran/cikti/kural_sha256.txt", ["36-Sicaklik-ici-oran"], "named"),
    ("37-Gecmis-degiskenli-taban/cikti/kural_sha256.txt", ["37-Gecmis-degiskenli-taban"], "named"),
    ("38-Ikinci-veri-seti-saglamlik/cikti/kural_sha256.txt", ["38-Ikinci-veri-seti-saglamlik"], "named"),
    ("28-Kirkaldy-cozumleme-plani/cikti/dondurma/LISTE.sha256", ["28-Kirkaldy-cozumleme-plani/cikti/dondurma"], "sha256sum"),
    ("31-Kirkaldy-ek-plan/cikti/dondurma/LISTE.sha256", ["31-Kirkaldy-ek-plan/cikti/dondurma"], "sha256sum"),
    ("32-Kirkaldy-cozumleme/cikti/dondurma/LISTE.sha256", ["32-Kirkaldy-cozumleme/cikti/dondurma"], "sha256sum"),
    ("32-Kirkaldy-cozumleme/cikti/sapma1/dondurma/LISTE.sha256", ["32-Kirkaldy-cozumleme/cikti/sapma1/dondurma"], "sha256sum"),
    # frozen copies of earlier lists, checked against the folders they describe
    ("31-Kirkaldy-ek-plan/cikti/dondurma/05-ana-plan-listesi.sha256", ["28-Kirkaldy-cozumleme-plani/cikti/dondurma"], "sha256sum"),
    ("32-Kirkaldy-cozumleme/cikti/dondurma/18-ek-plan-listesi.sha256", ["31-Kirkaldy-ek-plan/cikti/dondurma"], "sha256sum"),
    ("32-Kirkaldy-cozumleme/cikti/dondurma/19-ana-plan-listesi.sha256", ["28-Kirkaldy-cozumleme-plani/cikti/dondurma"], "sha256sum"),
    ("32-Kirkaldy-cozumleme/cikti/sapma1/dondurma/30-ilk-kod-listesi.sha256", ["32-Kirkaldy-cozumleme/cikti/dondurma"], "sha256sum"),
]

# SHA-256 of the lists themselves, as stated in the article (Online Resource 1, Sections S7 and S8) and in the
# records of the public deposits (19-.../cikti/dis_kayit.txt, 28/31/32 .../cikti/dis_kayit.txt)
PUBLISHED = [
    (f"{BLIND}/dondurma/LISTE.sha256", "f45ef88571318e7d56eb2178f77cbd000b9bf15eb58ab4194b543b06b7c06e17",
     "reanalysis: frozen files (Table S13)"),
    (f"{S19}/cikti/sinama_oncesi_kayit/SINAMA_ONCESI_KAYIT.sha256",
     "4ef3b8fbb6b8c0b659b9f6883df6078e5234f591a8bb51c9c99d84ab7a089d13", "reanalysis: second deposited list"),
    (f"{S19}/cikti/sinama_oncesi_kayit/SINAMA_ONCESI_KAYIT_EK.sha256",
     "54c65bbc671e86a1604167e08f193ef01ecf2265472d28a56d401130fe534aa1", "reanalysis: supplement to second list"),
    ("28-Kirkaldy-cozumleme-plani/cikti/dondurma/LISTE.sha256",
     "21ae94adeda6edbe230a1c2182c6b76b5e49a52d856f88e6da1f452c06b52811", "second dataset: plan for A and B"),
    ("31-Kirkaldy-ek-plan/cikti/dondurma/LISTE.sha256",
     "0dd60a06221766bc36cf1ee6cb76bf887c223888fac332be29a7b7620c5e7b07", "second dataset: supplementary plan"),
    ("32-Kirkaldy-cozumleme/cikti/dondurma/LISTE.sha256",
     "a26c666706b9b59b58a598d8ca0f1f3cee47872e2dfb5391fcc8d1c425970ec7", "second dataset: analysis code (first run)"),
    ("32-Kirkaldy-cozumleme/cikti/sapma1/dondurma/LISTE.sha256",
     "bf07c8be6cc067fef9a5287e889ba72aaf641069f0145fc6e0aef31511c62865",
     "second dataset: deviation, corrected code, first output"),
]

HEX = re.compile(r"\b([0-9a-fA-F]{64})\b")


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def map_path(p):
    p = p.strip().replace("\\", "/")
    if p.startswith("./"):
        p = p[2:]
    mapped = False
    for rx, new in MAP_PREFIXES:
        p2 = rx.sub(new, p)
        if p2 != p:
            p, mapped = p2, True
    return p, mapped


def candidates(p, list_dir, bases):
    """Possible archive paths for a list entry, most specific first."""
    q, mapped = map_path(p)
    cands = []
    if mapped:
        cands.append(q)
    if q.startswith("../"):
        cands.append(os.path.normpath(os.path.join(list_dir, q)).replace("\\", "/"))
    for b in bases:
        cands.append(f"{b}/{q}" if b else q)
    return cands


def check(p, h, list_dir, bases):
    """(status, archive path). A list whose sections use different base folders is resolved by trying each base;
    the entry is OK if one existing candidate has the recorded hash."""
    norm = p.replace("\\", "/")
    if "__pycache__" in norm.split("/"):
        return "EXCLUDED", "(Python cache, not distributed)"
    if norm.split("/")[-1] in INTERNAL_NOTES:
        return "EXCLUDED", "(internal working note, not distributed)"
    existing = [c for c in candidates(p, list_dir, bases) if os.path.isfile(os.path.join(ROOT, c))]
    if not existing:
        return "MISSING", candidates(p, list_dir, bases)[0]
    for c in existing:
        if sha256(os.path.join(ROOT, c)) == h:
            return "OK", c
    return "MISMATCH", existing[0]


def entries(list_rel, fmt):
    path = os.path.join(ROOT, list_rel)
    text = open(path, encoding="utf-8", errors="replace").read()
    out = []
    if fmt == "sha256sum":
        for line in text.splitlines():
            m = re.match(r"^([0-9a-fA-F]{64})\s+\*?(.+?)\s*$", line)
            if m:
                out.append((m.group(2), m.group(1).lower()))
    elif fmt == "listing":
        for line in text.splitlines():
            m = re.match(r"^\S+ \S+\s+\d+\s+([0-9a-f]{64})\s+(\S.*)$", line)
            if m:
                out.append((m.group(2), m.group(1)))
    elif fmt.startswith("csv:"):
        _, name_col, hash_col = fmt.split(":")
        rows = list(csv.reader(open(path, encoding="utf-8", newline="")))
        head = [h.strip().lower() for h in rows[0]]
        ni = head.index(name_col) if name_col in head else 0
        hi = head.index(hash_col) if hash_col in head else len(head) - 1
        for r in rows[1:]:
            if len(r) > max(ni, hi) and HEX.fullmatch(r[hi].strip()):
                out.append((r[ni], r[hi].strip().lower()))
    elif fmt == "onkayit":
        for line in text.splitlines():
            m = re.search(r"SHA256\s+([0-9A-Fa-f]{64})\s+(\S+)", line)
            if m:
                out.append((m.group(2), m.group(1).lower()))
    elif fmt == "named":
        # "kural.md SHA-256: <hex>" | "betik: <path>" followed by "SHA-256: <hex>" | "plan: plan.md, SHA-256 <hex>"
        pending = None
        for line in text.splitlines():
            m = re.match(r"^(\S+\.\w+)\s+SHA-256:\s*([0-9a-f]{64})", line)
            if m:
                out.append((m.group(1), m.group(2)))
                continue
            m = re.match(r"^\w+:\s*(\S+?),\s*SHA-256\s+([0-9a-f]{64})", line)
            if m:
                out.append((m.group(1), m.group(2)))
                continue
            m = re.match(r"^betik:\s*(\S+)\s*$", line)
            if m:
                pending = m.group(1)
                continue
            m = re.match(r"^SHA-256:\s*([0-9a-f]{64})", line)
            if m and pending:
                out.append((pending, m.group(1)))
                pending = None
    return out


def main():
    total = {"OK": 0, "MISMATCH": 0, "MISSING": 0, "EXCLUDED": 0}
    print(f"Archive root: {ROOT}\n")
    print("== Recorded checksum lists")
    for list_rel, bases, fmt in REGISTRY:
        if not os.path.isfile(os.path.join(ROOT, list_rel)):
            print(f"[list missing] {list_rel}")
            total["MISSING"] += 1
            continue
        counts = {"OK": 0, "MISMATCH": 0, "MISSING": 0, "EXCLUDED": 0}
        problems = []
        list_dir = os.path.dirname(list_rel)
        for p, h in entries(list_rel, fmt):
            status, target = check(p, h, list_dir, bases)
            counts[status] += 1
            if status != "OK" or DETAILS:
                problems.append(f"    {status:9s} {p}  ->  {target}")
        for k in counts:
            total[k] += counts[k]
        summary = ", ".join(f"{k} {v}" for k, v in counts.items() if v)
        print(f"{list_rel}: {summary or 'no entries'}")
        for line in problems:
            print(line)
    print("\n== SHA-256 of the lists as published (article / public deposits)")
    for rel, expected, what in PUBLISHED:
        full = os.path.join(ROOT, rel)
        status = "MISSING" if not os.path.isfile(full) else ("OK" if sha256(full) == expected else "MISMATCH")
        total[status] += 1
        print(f"{status:9s} {rel}  ({what})")
    for rel, lst in [("32-Kirkaldy-cozumleme/cikti/dis_kayit_sha.txt", "32-Kirkaldy-cozumleme/cikti/dondurma/LISTE.sha256"),
                     ("32-Kirkaldy-cozumleme/cikti/sapma1/dis_kayit_sha.txt",
                      "32-Kirkaldy-cozumleme/cikti/sapma1/dondurma/LISTE.sha256")]:
        a, b = os.path.join(ROOT, rel), os.path.join(ROOT, lst)
        if os.path.isfile(a) and os.path.isfile(b):
            status = "OK" if open(a).read().strip() == sha256(b) else "MISMATCH"
        else:
            status = "MISSING"
        total[status] += 1
        print(f"{status:9s} {rel} records the SHA-256 of {lst}")
    print("\n== Total: " + ", ".join(f"{k} {v}" for k, v in total.items()))
    sys.exit(0 if total["MISMATCH"] == 0 and total["MISSING"] == 0 else 1)


main()
