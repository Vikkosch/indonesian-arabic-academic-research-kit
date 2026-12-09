#!/usr/bin/env python3
"""
arabic_corpus_scanner.py - Utilitas Pemindaian Korpus Arab (Bebas Bug Koma Arab U+060C),
Normalisasi Proklitik, Uji Rima (Rawi), Peta Kolokasi, & Pencarian Kamus PDF
(Normal + Reversed Arabic OCR + Arabic Presentation Forms + Ekspor PNG).

Penggunaan CLI:
  python arabic_corpus_scanner.py freq "korpus.txt" --targets "الماء,الوطني,المغرب"
  python arabic_corpus_scanner.py root "korpus.txt" --pattern "حرف"
  python arabic_corpus_scanner.py rawi "puisi.txt"
  python arabic_corpus_scanner.py colloc "korpus.txt" --terms "صوغ,بصيرة,سيف,خالد"
  python arabic_corpus_scanner.py lexicon "kamus.pdf" --query "المبرد" --export-png "scratch/png"
"""

import argparse
import os
import re
import sys
import unicodedata
from collections import Counter

# Rentang huruf Arab MURNI (tidak menelan tanda baca Arab seperti koma ، U+060C, ؛ U+061B, ؟ U+061F!)
ARABIC_HARAKAT_RE = re.compile(r"[\u0610-\u061A\u064B-\u065F\u0670\u06D6-\u06ED\u0640]")
ARABIC_PURE_WORD_RE = re.compile(r"[\u0621-\u064A]+")
PROCLITICS = ("و", "ف", "ب", "ل", "ك")


def normalize_arabic(text, unify_alef=True):
    """Membuang harakat/tatwil & menormalkan variasi Presentation Forms lewat NFKC."""
    s = unicodedata.normalize("NFKC", text or "")
    s = ARABIC_HARAKAT_RE.sub("", s)
    if unify_alef:
        s = re.sub(r"[أإآٱ]", "ا", s)
        s = s.replace("ى", "ي")
    return s


def tokenize_arabic(text):
    """Menghasilkan daftar token huruf Arab murni (100% bebas bug koma Arab U+060C)."""
    cleaned = ARABIC_HARAKAT_RE.sub("", unicodedata.normalize("NFKC", text or ""))
    return ARABIC_PURE_WORD_RE.findall(cleaned)


def strip_single_proclitic(token):
    """
    Menghasilkan kandidat bentuk dasar dengan menanggalkan 1 proklitik tunggal
    (وـ/فـ/بـ/لـ/كـ), termasuk pemulihan alif pada للـ -> الـ.
    """
    t = normalize_arabic(token)
    cands = {t}
    if len(t) >= 4 and t.startswith("لل"):
        cands.add("ال" + t[2:])
    for p in PROCLITICS:
        if len(t) >= 4 and t.startswith(p):
            rest = t[1:]
            cands.add(rest)
            if len(rest) >= 4 and rest.startswith("لل"):
                cands.add("ال" + rest[2:])
    return cands


def read_units(path):
    """Membaca unit teks (baris non-kosong dari .txt/.md atau paragraf dari .docx)."""
    if path.lower().endswith(".docx"):
        from docx import Document
        from docx.oxml.ns import qn

        doc = Document(path)
        units = []
        for p in doc.paragraphs:
            txt = "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()
            if txt:
                units.append(txt)
        return units
    with open(path, encoding="utf-8", errors="replace") as fh:
        return [ln.strip() for ln in fh if ln.strip()]


def cmd_freq(path, targets_csv):
    units = read_units(path)
    all_tokens = [tok for u in units for tok in tokenize_arabic(u)]
    print(f"=== FREKUENSI KORPUS ARAB (Bebas Bug U+060C): {path} ===")
    print(f"  Total unit={len(units)} | Total token huruf Arab murni={len(all_tokens)}")
    if not targets_csv:
        top = Counter(normalize_arabic(t) for t in all_tokens).most_common(25)
        print("  Top 25 token ternormalisasi:")
        for w, c in top:
            print(f"    {w:<20} : {c}")
        return
    targets = [t.strip() for t in targets_csv.split(",") if t.strip()]
    print(f"  {'Target':<20}{'Bebas':>8}{'Dengan Proklitik':>18}{'Total':>8}")
    print("  " + "-" * 54)
    for raw_t in targets:
        nt = normalize_arabic(raw_t)
        exact = 0
        procl = 0
        for tok in all_tokens:
            nk = normalize_arabic(tok)
            if nk == nt:
                exact += 1
            elif nt in strip_single_proclitic(tok):
                procl += 1
        print(f"  {raw_t:<20}{exact:>8}{procl:>18}{exact + procl:>8}")


def cmd_root(path, pattern):
    units = read_units(path)
    np = normalize_arabic(pattern)
    rx = re.compile(re.escape(np))
    print(f"=== PENCARIAN AKAR/POLA TANPA HARAKAT ({pattern!r}): {path} ===")
    hits = 0
    for idx, u in enumerate(units, 1):
        matched_toks = [t for t in tokenize_arabic(u) if rx.search(normalize_arabic(t))]
        if matched_toks:
            hits += 1
            print(f"  [Unit {idx:03d}] tokens={matched_toks} | {u[:120]}")
    print(f"  Total unit cocok: {hits}")


def cmd_rawi(path):
    units = read_units(path)
    print(f"=== AUDIT HURUF AKHIR / RAWI SYAIR: {path} ===")
    endings = Counter()
    per_line = []
    for idx, u in enumerate(units, 1):
        toks = tokenize_arabic(u)
        if not toks:
            continue
        last_tok = normalize_arabic(toks[-1], unify_alef=False)
        ch = last_tok[-1]
        endings[ch] += 1
        per_line.append((idx, ch, toks[-1]))
    dominant = endings.most_common(1)[0][0] if endings else ""
    print(f"  Total baris Arab={len(per_line)} | Distribusi huruf akhir={dict(endings)}")
    exceptions = [(idx, ch, tok) for idx, ch, tok in per_line if ch != dominant]
    print(f"  Huruf dominan={dominant!r} | Pengecualian non-dominan={len(exceptions)}")
    for idx, ch, tok in exceptions[:20]:
        print(f"    - Baris {idx}: akhir={ch!r} pada kata '{tok}'")


def cmd_colloc(path, terms_csv):
    units = read_units(path)
    terms = [t.strip() for t in terms_csv.split(",") if t.strip()]
    print(f"=== PETA KOLOKASI LINTAS UNIT: {path} ===")
    for term in terms:
        nt = normalize_arabic(term)
        unit_ids = [idx for idx, u in enumerate(units, 1) if nt in normalize_arabic(u)]
        print(f"  {term:<18}: {len(unit_ids):>3} unit -> {unit_ids[:25]}")


def cmd_lexicon(pdf_path, query, export_png=None, limit=8):
    try:
        import pymupdf
    except ImportError:
        print("ERROR: Subperintah lexicon memerlukan pymupdf (pip install pymupdf).", file=sys.stderr)
        sys.exit(2)

    q_norm = normalize_arabic(query)
    q_rev = q_norm[::-1]
    doc = pymupdf.open(pdf_path)
    print(f"=== PENCARIAN KAMUS PDF (Normal + Reversed OCR + NFKC): {pdf_path} ===")
    print(f"  Query={query!r} | Normal={q_norm!r} | Reversed={q_rev!r} | Total halaman={len(doc)}")
    hits = []
    for i in range(len(doc)):
        txt = normalize_arabic(doc[i].get_text("text"))
        mode = None
        if q_norm in txt:
            mode = "normal"
        elif q_rev in txt:
            mode = "reversed-ocr"
        if mode:
            hits.append((i + 1, mode))
            if len(hits) >= limit:
                break
    print(f"  Halaman cocok (maks {limit}): {hits}")
    if export_png and hits:
        os.makedirs(export_png, exist_ok=True)
        for pno, mode in hits:
            out_img = os.path.join(export_png, f"lex_p{pno}_{mode}.png")
            doc[pno - 1].get_pixmap(dpi=150).save(out_img)
            print(f"    -> PNG visual disimpan: {out_img}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pemindai Korpus & Kamus Arab (bebas bug koma Arab U+060C)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pf = sub.add_parser("freq", help="Hitung frekuensi token bebas vs berproklitik (و/ف/ب/ل/ك, للـ)")
    pf.add_argument("path")
    pf.add_argument("--targets", default="", help="Daftar target dipisah koma (opsional; kosong = top 25)")

    pr = sub.add_parser("root", help="Cari kemunculan pola/akar kata tanpa harakat")
    pr.add_argument("path")
    pr.add_argument("--pattern", required=True)

    pw = sub.add_parser("rawi", help="Audit konsistensi huruf akhir (rawi) pada korpus syair")
    pw.add_argument("path")

    pc = sub.add_parser("colloc", help="Petakan sebaran istilah kolokasi lintas bait/paragraf")
    pc.add_argument("path")
    pc.add_argument("--terms", required=True, help="Daftar istilah dipisah koma")

    pl = sub.add_parser("lexicon", help="Cari entri pada PDF kamus (normal + reversed OCR + ekspor PNG)")
    pl.add_argument("pdf_path")
    pl.add_argument("--query", required=True)
    pl.add_argument("--export-png", default=None, help="Folder penyimpanan PNG halaman hasil untuk cek visual")
    pl.add_argument("--limit", type=int, default=8)

    args = ap.parse_args()
    if args.cmd == "freq":
        cmd_freq(args.path, args.targets)
    elif args.cmd == "root":
        cmd_root(args.path, args.pattern)
    elif args.cmd == "rawi":
        cmd_rawi(args.path)
    elif args.cmd == "colloc":
        cmd_colloc(args.path, args.terms)
    elif args.cmd == "lexicon":
        cmd_lexicon(args.pdf_path, args.query, export_png=args.export_png, limit=args.limit)
