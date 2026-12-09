#!/usr/bin/env python3
"""
pdf_visual_layout_gate.py - Gerbang Audit Visual & Tata Letak Semua Halaman PDF Pasca-Ekspor Word.

Memindai seluruh halaman PDF (bukan hanya halaman 1) menggunakan PyMuPDF untuk menangkap
cacat visual/cetak nyata yang tidak terlihat dari teks mentah saja:
  1. Halaman kosong penuh (blank page akibat section/page break ganda).
  2. Halaman widow (halaman isi dengan hanya 1-4 baris teks sebelum bab baru).
  3. Footer/header terpotong (clipped overflow: kotak teks melewati tepi halaman,
     teks berakhir menggantung seperti 'E-' / 'P-', atau tinggi kotak glif terpotong).
  4. Heading atau label kutipan yatim (orphan heading/label Bait/Data di dasar halaman).
  5. Aksara Arab rusak di PDF: huruf terpisah-pisah (disconnected glyphs) atau
     bounding box Arab bertabrakan (overlap) dengan teks Latin pada baris sama.
  6. Inkonsistensi ISSN / tahun lintas halaman (Halaman 1 vs running header/footer)
     serta placeholder nomor halaman statis 'x'.

Dependensi:
  pip install pymupdf

Penggunaan CLI:
  python pdf_visual_layout_gate.py "naskah.pdf"
  python pdf_visual_layout_gate.py "naskah.pdf" --json
  python pdf_visual_layout_gate.py "naskah.pdf" --export-issue-pngs "tmp_issues/"

Exit Code:
  0 = PASS (0 galat blocking visual/layout)
  1 = FAIL (>= 1 galat blocking ditemukan)
  2 = Dependensi pymupdf belum terpasang atau berkas tidak ditemukan
"""

import argparse
import json
import os
import re
import sys

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
ARABIC_LETTER_CLS = r"[\u0621-\u064A\uFB50-\uFDFF\uFE70-\uFEFF]"
DISCONNECTED_ARABIC_RE = re.compile(rf"(?:{ARABIC_LETTER_CLS}\s+){{3,}}{ARABIC_LETTER_CLS}")
LATIN_LETTER_RE = re.compile(r"[A-Za-z]{2,}")
ISSN_RE = re.compile(r"\b(\d{4}-\d{3}[\dXx])\b")
YEAR_RE = re.compile(r"\b(20\d{2})\b")
CLIPPED_TAIL_RE = re.compile(r"(?:\bE-|\bP-|\bISSN:\s*|\bVol\.\s*)$")
ORPHAN_LABEL_RE = re.compile(
    r"^(?:BAB\s+[IVX\d]+|[A-Z]\.\s+\S+|Hasil\s+dan\s+Pembahasan|Pendahuluan|Metode\s+Penelitian|"
    r"Kesimpulan|Daftar\s+Pustaka|Bait\s+\d+|Data\s+\d+|Tabel\s+\d+|Bagan\s+\d+)",
    re.I,
)


def _rect_overlap(a, b):
    """Mengembalikan (overlap_x, overlap_y) antara dua bbox [x0, y0, x1, y1]."""
    ox = max(0.0, min(a[2], b[2]) - max(a[0], b[0]))
    oy = max(0.0, min(a[3], b[3]) - max(a[1], b[1]))
    return ox, oy


def audit_pdf_layout(pdf_path, export_png_dir=None):
    try:
        import pymupdf
    except ImportError:
        print("ERROR: pdf_visual_layout_gate.py memerlukan pymupdf (pip install pymupdf).", file=sys.stderr)
        return None, 2

    if not os.path.isfile(pdf_path):
        print(f"ERROR: berkas PDF tidak ditemukan: {pdf_path}", file=sys.stderr)
        return None, 2

    doc = pymupdf.open(pdf_path)
    total_pages = len(doc)

    report = {
        "pdf": pdf_path,
        "pages": total_pages,
        "blank_pages": [],
        "widow_pages": [],
        "clipped_overflow": [],
        "orphan_headings": [],
        "arabic_render_issues": [],
        "cross_page_issns": [],
        "cross_page_years": {"page1": [], "running_headers_footers": []},
        "static_x_page_numbers": 0,
        "warnings": [],
        "blocking_errors": [],
        "exported_pngs": [],
    }

    p1_issns = set()
    all_issns = set()
    p1_years = set()
    hf_years = set()
    static_x_pages = 0
    issue_pages = set()

    for idx in range(total_pages):
        pno = idx + 1
        page = doc[idx]
        pw, ph = page.rect.width, page.rect.height
        raw_text = page.get_text("text").strip()
        images = page.get_images()
        drawings = page.get_drawings()

        # 1. Halaman kosong penuh
        if not raw_text and len(images) == 0 and len(drawings) < 3:
            report["blank_pages"].append(pno)
            report["blocking_errors"].append(f"Hal. {pno}: halaman kosong penuh (cek section/page break ganda).")
            issue_pages.add(pno)
            continue

        d = page.get_text("dict")
        body_lines = []
        hf_lines = []

        for blk in d.get("blocks", []):
            if blk.get("type", 0) != 0:
                continue
            for ln in blk.get("lines", []):
                spans = [sp for sp in ln.get("spans", []) if (sp.get("text") or "").strip()]
                if not spans:
                    continue
                ltxt = "".join(sp.get("text") or "" for sp in spans).strip()
                if not ltxt:
                    continue
                bbox = ln.get("bbox", [0, 0, 0, 0])
                x0, y0, x1, y1 = bbox
                max_sz = max(sp.get("size", 10.0) for sp in spans)
                is_bold = any(bool(sp.get("flags", 0) & 16) or "bold" in (sp.get("font") or "").lower() for sp in spans)

                in_header = y1 <= ph * 0.11
                in_footer = y0 >= ph * 0.88

                if in_header or in_footer:
                    hf_lines.append((ltxt, bbox, max_sz))
                    # Cek overflow & terpotong di header/footer
                    if y1 > ph - 3.0 or y0 < 1.5 or x1 > pw - 3.0 or x0 < 1.5:
                        msg = f"Hal. {pno}: header/footer keluar batas tepi ({ltxt[:50]!r})"
                        report["clipped_overflow"].append(msg)
                        report["blocking_errors"].append(msg)
                        issue_pages.add(pno)
                    elif CLIPPED_TAIL_RE.search(ltxt):
                        msg = f"Hal. {pno}: teks header/footer terpotong di ujung ({ltxt[:60]!r})"
                        report["clipped_overflow"].append(msg)
                        report["blocking_errors"].append(msg)
                        issue_pages.add(pno)
                    elif len(re.sub(r"\W", "", ltxt)) >= 4 and (y1 - y0) < max_sz * 0.55:
                        msg = f"Hal. {pno}: tinggi kotak teks header/footer terpotong vertikal ({ltxt[:50]!r})"
                        report["clipped_overflow"].append(msg)
                        report["blocking_errors"].append(msg)
                        issue_pages.add(pno)

                    if pno >= 2:
                        for yr in YEAR_RE.findall(ltxt):
                            hf_years.add(yr)
                        if in_footer and ltxt.strip().lower() == "x":
                            static_x_pages += 1
                else:
                    body_lines.append((ltxt, bbox, max_sz, is_bold))

                # 5a. Aksara Arab terpecah per huruf (disconnected glyphs)
                if DISCONNECTED_ARABIC_RE.search(ltxt):
                    msg = f"Hal. {pno}: aksara Arab terpisah per huruf / gagal shaping ({ltxt[:70]!r})"
                    report["arabic_render_issues"].append(msg)
                    report["blocking_errors"].append(msg)
                    issue_pages.add(pno)

                # 5b. Bounding box Arab bertabrakan (overlap) dengan span Latin pada baris yang sama
                ar_spans = [sp for sp in spans if ARABIC_RE.search(sp.get("text") or "")]
                lat_spans = [sp for sp in spans if LATIN_LETTER_RE.search(sp.get("text") or "") and not ARABIC_RE.search(sp.get("text") or "")]
                for asp in ar_spans:
                    for lsp in lat_spans:
                        ox, oy = _rect_overlap(asp["bbox"], lsp["bbox"])
                        if ox > 4.0 and oy > 3.0:
                            msg = (
                                f"Hal. {pno}: teks Arab bertabrakan (overlap {ox:.1f}x{oy:.1f}pt) "
                                f"dengan Latin ({asp['text'][:25]!r} vs {lsp['text'][:25]!r})"
                            )
                            report["arabic_render_issues"].append(msg)
                            report["blocking_errors"].append(msg)
                            issue_pages.add(pno)

        # Kumpulkan ISSN & tahun untuk audit lintas halaman
        for issn in ISSN_RE.findall(raw_text):
            all_issns.add(issn.upper())
            if pno == 1:
                p1_issns.add(issn.upper())
        if pno == 1:
            for ltxt, _, _, _ in body_lines[:8]:
                for yr in YEAR_RE.findall(ltxt):
                    p1_years.add(yr)

        # 2. Halaman widow (1-4 baris isi pada halaman tengah dokumen)
        if 2 <= pno < total_pages and 1 <= len(body_lines) <= 4 and len(images) == 0:
            preview = " ".join(x[0] for x in body_lines)[:80]
            msg = f"Hal. {pno}: halaman widow hanya {len(body_lines)} baris ({preview!r})"
            report["widow_pages"].append(msg)
            report["warnings"].append(msg)
            issue_pages.add(pno)

        # 4. Heading / label kutipan yatim di dasar halaman
        if body_lines:
            last_txt, last_bbox, _, last_bold = body_lines[-1]
            if last_bbox[1] >= ph * 0.78 and len(last_txt.split()) <= 7:
                if last_bold or ORPHAN_LABEL_RE.match(last_txt):
                    msg = f"Hal. {pno}: heading/label yatim di dasar halaman ({last_txt!r})"
                    report["orphan_headings"].append(msg)
                    report["warnings"].append(msg)
                    issue_pages.add(pno)

    report["cross_page_issns"] = sorted(all_issns)
    report["cross_page_years"] = {"page1": sorted(p1_years), "running_headers_footers": sorted(hf_years)}
    report["static_x_page_numbers"] = static_x_pages

    if len(all_issns) > 2:
        msg = f"Ditemukan >2 ISSN berbeda lintas dokumen {sorted(all_issns)} (indikasi residu kotak CC-BY/template jurnal lain)."
        report["blocking_errors"].append(msg)
        issue_pages.add(1)
    if p1_years and hf_years and not (p1_years & hf_years):
        msg = f"Tahun header halaman 1 ({sorted(p1_years)}) tidak cocok dengan running header/footer ({sorted(hf_years)})."
        report["warnings"].append(msg)
    if static_x_pages >= 3:
        report["warnings"].append(
            f"Nomor halaman footer masih berupa placeholder statis 'x' pada {static_x_pages} halaman (cek field PAGE)."
        )

    if export_png_dir and issue_pages:
        os.makedirs(export_png_dir, exist_ok=True)
        for pno in sorted(issue_pages)[:10]:
            out_img = os.path.join(export_png_dir, f"issue_page_{pno:02d}.png")
            doc[pno - 1].get_pixmap(dpi=150).save(out_img)
            report["exported_pngs"].append(out_img)

    doc.close()
    exit_code = 1 if report["blocking_errors"] else 0
    return report, exit_code


def print_report(rep):
    print(f"=== PDF VISUAL & LAYOUT GATE: {rep['pdf']} ({rep['pages']} halaman) ===")
    print(f"  Halaman kosong penuh        : {len(rep['blank_pages'])} -> {rep['blank_pages']}")
    print(f"  Footer/header terpotong     : {len(rep['clipped_overflow'])}")
    for x in rep["clipped_overflow"][:8]:
        print(f"    - {x}")
    print(f"  Aksara Arab rusak/overlap   : {len(rep['arabic_render_issues'])}")
    for x in rep["arabic_render_issues"][:8]:
        print(f"    - {x}")
    print(f"  Heading/label yatim         : {len(rep['orphan_headings'])}")
    for x in rep["orphan_headings"][:8]:
        print(f"    - {x}")
    print(f"  Halaman widow (1-4 baris)   : {len(rep['widow_pages'])}")
    for x in rep["widow_pages"][:8]:
        print(f"    - {x}")
    print(f"  ISSN terdeteksi             : {rep['cross_page_issns']} | Tahun: {rep['cross_page_years']} | Static 'x' page={rep['static_x_page_numbers']}")
    if rep["exported_pngs"]:
        print(f"  PNG halaman bermasalah      : {rep['exported_pngs']}")
    print(f"  Warnings                    : {len(rep['warnings'])}")
    for w in rep["warnings"][:8]:
        print(f"    [WARN] {w}")
    print(f"  Blocking Errors             : {len(rep['blocking_errors'])}")
    for e in rep["blocking_errors"][:10]:
        print(f"    [FAIL] {e}")
    print(f"  STATUS                      : {'FAIL' if rep['blocking_errors'] else 'PASS'}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gerbang audit visual & tata letak semua halaman PDF pasca-ekspor Word")
    ap.add_argument("pdf_path", help="Path berkas PDF hasil ekspor Word")
    ap.add_argument("--json", action="store_true", help="Keluarkan hasil dalam format JSON")
    ap.add_argument("--export-issue-pngs", default=None, help="Direktori ekspor PNG hanya untuk halaman bermasalah")
    args = ap.parse_args()

    rep, rc = audit_pdf_layout(args.pdf_path, export_png_dir=args.export_issue_pngs)
    if rep is None:
        sys.exit(rc)
    if args.json:
        print(json.dumps(rep, ensure_ascii=False, indent=2))
    else:
        print_report(rep)
    sys.exit(rc)
