#!/usr/bin/env python3
"""
journal_template_inspector.py - Inspektor Forensik Template .docx Jurnal vs. PDF Terbitan Aktual.

Menyelesaikan konflik umum antara pedoman web OJS, berkas template .docx lama, dan praktik
nyata redaksi pada edisi terbaru:
  1. inspect-docx : memeriksa ukuran kertas (cm), margin (cm), header/footer, gaya font & ukuran
                    pada paragraf/tabel template .docx.
  2. inspect-pdfs : memeriksa 1 atau beberapa PDF artikel terbitan terbaru jurnal target
                    (dimensi halaman cm, distribusi font Latin vs Arab via pymupdf, rasio sitasi
                    APA in-text vs indikasi footnote di kuartil bawah halaman, serta cuplikan header/afiliasi).

Penggunaan CLI:
  python journal_template_inspector.py inspect-docx "template.docx"
  python journal_template_inspector.py inspect-pdfs "folder_pdf_terbaru/"
"""

import argparse
from collections import Counter
import os
import re
import sys

from docx import Document
from docx.oxml.ns import qn

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
APA_INTEXT_RE = re.compile(r"\([A-Z][A-Za-z'\-]+(?:\s+(?:&|dan|and)\s+[A-Z][A-Za-z'\-]+|\s+(?:et al\.|dkk\.))?,\s*(?:1[5-9]|20)\d{2}[a-z]?\)")


def inspect_docx_template(docx_path):
    doc = Document(docx_path)
    print(f"=== INSPEKSI TEMPLATE DOCX: {docx_path} ===")
    for i, sec in enumerate(doc.sections, 1):
        print(
            f"  Section {i}: Paper={sec.page_width.cm:.2f} x {sec.page_height.cm:.2f} cm | "
            f"Margins(T/B/L/R)={sec.top_margin.cm:.2f}/{sec.bottom_margin.cm:.2f}/"
            f"{sec.left_margin.cm:.2f}/{sec.right_margin.cm:.2f} cm | "
            f"DiffFirst={sec.different_first_page_header_footer}"
        )
        hdr = " | ".join(p.text.strip() for p in sec.header.paragraphs if p.text.strip())
        ftr = " | ".join(p.text.strip() for p in sec.footer.paragraphs if p.text.strip())
        if hdr:
            print(f"    Header: {hdr[:140]}")
        if ftr:
            print(f"    Footer: {ftr[:140]}")

    font_counter = Counter()
    size_counter = Counter()
    for p in doc.paragraphs:
        for r in p._p.iter(qn("w:r")):
            txt = "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()
            if not txt:
                continue
            rpr = r.find(qn("w:rPr"))
            fname, sz = "(style-default)", "(style-default)"
            if rpr is not None:
                rf = rpr.find(qn("w:rFonts"))
                if rf is not None:
                    fname = rf.get(qn("w:ascii")) or rf.get(qn("w:cs")) or fname
                s_el = rpr.find(qn("w:sz"))
                if s_el is not None and s_el.get(qn("w:val")):
                    sz = f"{int(s_el.get(qn('w:val'))) / 2:g}pt"
            font_counter[fname] += 1
            size_counter[(fname, sz)] += 1

    print(f"  Paragraf={len(doc.paragraphs)} | Tabel={len(doc.tables)}")
    print(f"  Top Font Runs      : {font_counter.most_common(8)}")
    print(f"  Top (Font, Size)   : {size_counter.most_common(10)}")
    print("  Cuplikan 12 paragraf awal template:")
    shown = 0
    for idx, p in enumerate(doc.paragraphs):
        txt = "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()
        if txt:
            st = p.style.name if p.style else ""
            print(f"    P{idx:02d} [{st}]: {txt[:100]}")
            shown += 1
            if shown >= 12:
                break


def inspect_published_pdfs(target_path):
    try:
        import pymupdf
    except ImportError:
        print("ERROR: inspect-pdfs memerlukan pymupdf (pip install pymupdf).", file=sys.stderr)
        sys.exit(2)

    pdfs = []
    if os.path.isdir(target_path):
        for fn in sorted(os.listdir(target_path)):
            if fn.lower().endswith(".pdf"):
                pdfs.append(os.path.join(target_path, fn))
    elif os.path.isfile(target_path):
        pdfs.append(target_path)

    print(f"=== INSPEKSI FORENSIK PDF TERBITAN AKTUAL ({len(pdfs)} berkas) ===")
    for fp in pdfs:
        doc = pymupdf.open(fp)
        p0 = doc[0]
        w_cm = p0.rect.width * 2.54 / 72.0
        h_cm = p0.rect.height * 2.54 / 72.0
        latin_fonts = Counter()
        arabic_fonts = Counter()
        apa_hits = 0
        bottom_footnote_spans = 0

        for page in doc:
            full_t = page.get_text("text")
            apa_hits += len(APA_INTEXT_RE.findall(full_t))
            ph = page.rect.height
            d = page.get_text("dict")
            for blk in d.get("blocks", []):
                for ln in blk.get("lines", []):
                    for sp in ln.get("spans", []):
                        stxt = (sp.get("text") or "").strip()
                        if not stxt:
                            continue
                        fk = (sp.get("font", "?"), round(sp.get("size", 0), 1))
                        if ARABIC_RE.search(stxt):
                            arabic_fonts[fk] += len(stxt)
                        else:
                            latin_fonts[fk] += len(stxt)
                        # Indikasi catatan kaki di 18% bagian bawah halaman dengan ukuran kecil <= 9.5 pt
                        y0 = sp.get("bbox", [0, 0, 0, 0])[1]
                        if y0 > ph * 0.80 and sp.get("size", 12) <= 9.5 and re.match(r"^\d+\s+\S", stxt):
                            bottom_footnote_spans += 1

        p0_lines = [ln.strip() for ln in p0.get_text("text").splitlines() if ln.strip()][:10]
        cite_guess = "APA/Author-Date In-Text" if apa_hits >= max(3, bottom_footnote_spans) else (
            "Indikasi Footnote/Chicago" if bottom_footnote_spans > apa_hits else "Periksa Manual"
        )
        print(f"\n  [{os.path.basename(fp)}] Pages={len(doc)} | Paper={w_cm:.1f}x{h_cm:.1f} cm")
        print(f"    Sitasi Terdeteksi : {cite_guess} (APA_intext={apa_hits}, FootnoteBottomHints={bottom_footnote_spans})")
        print(f"    Top Font Latin    : {latin_fonts.most_common(5)}")
        print(f"    Top Font Arab     : {arabic_fonts.most_common(5)}")
        print(f"    Baris Awal Hal. 1 : {' | '.join(p0_lines[:6])[:180]}")
        doc.close()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Inspektor forensik template .docx vs PDF terbitan aktual jurnal")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pd = sub.add_parser("inspect-docx", help="Inspeksi dimensi, margin, header, dan font template .docx")
    pd.add_argument("docx_path")

    pp = sub.add_parser("inspect-pdfs", help="Inspeksi 1 atau folder PDF edisi terbaru jurnal target")
    pp.add_argument("target_path")

    args = ap.parse_args()
    if args.cmd == "inspect-docx":
        inspect_docx_template(args.docx_path)
    elif args.cmd == "inspect-pdfs":
        inspect_published_pdfs(args.target_path)
