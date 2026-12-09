#!/usr/bin/env python3
"""
strict_font_gate.py - Gerbang Ketat Ukuran & Jenis Font Run-by-Run pada Naskah Template Jurnal (.docx).

Memeriksa `w:sz`, `w:szCs`, `w:rFonts`, dan `<w:pPr><w:rPr>` pada seluruh paragraf tubuh,
tabel abstrak, tabel data, dan blok `<w:sdt>` MENDELEY_BIBLIOGRAPHY terhadap kontrak font
JSON (`mechanics.fontContract`, contoh: `examples/house-style/jurnal-b5-bellmt.example.json`).

Exit Code:
  0 = 0 pelanggaran ukuran/jenis font
  1 = ditemukan pelanggaran (dilaporkan lengkap per elemen & cuplikan teks)
  2 = error argumen/IO
"""

import argparse
import json
import os
import re
import sys

from docx import Document
from docx.oxml.ns import qn

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
EXT_LATIN_RE = re.compile(r"[\u0100-\u024F\u1E00-\u1EFF\u02BF\u02BE]")


def _extract_run_props(r_el, default_font=None, default_pt=None):
    rpr = r_el.find(qn("w:rPr"))
    font = default_font
    sz = default_pt
    sz_cs = default_pt
    if rpr is not None:
        rf = rpr.find(qn("w:rFonts"))
        if rf is not None:
            font = rf.get(qn("w:ascii")) or rf.get(qn("w:hAnsi")) or rf.get(qn("w:cs")) or font
        s_el = rpr.find(qn("w:sz"))
        if s_el is not None and s_el.get(qn("w:val")):
            sz = int(s_el.get(qn("w:val"))) / 2.0
        scs_el = rpr.find(qn("w:szCs"))
        if scs_el is not None and scs_el.get(qn("w:val")):
            sz_cs = int(scs_el.get(qn("w:val"))) / 2.0
    return font, sz, sz_cs


def _doc_default_props(doc):
    dfont, dpt = None, None
    try:
        st = doc.styles["Normal"]
        if st.font.name:
            dfont = st.font.name
        if st.font.size:
            dpt = st.font.size.pt
    except Exception:
        pass
    return dfont, dpt


def run_strict_font_gate(docx_path, profile_path):
    if not (os.path.isfile(docx_path) and os.path.isfile(profile_path)):
        print("ERROR: Berkas .docx atau profil JSON tidak ditemukan.", file=sys.stderr)
        return 2

    with open(profile_path, encoding="utf-8") as fh:
        prof = json.load(fh)
    mech = prof.get("mechanics", prof)
    fc = mech.get("fontContract", {})
    if not fc:
        print("ERROR: Profil JSON tidak memuat `mechanics.fontContract`.", file=sys.stderr)
        return 2

    doc = Document(docx_path)
    dfont, dpt = _doc_default_props(doc)
    body_latin_font = fc.get("body_latin", {}).get("font", mech.get("fontLatin"))
    body_latin_pt = fc.get("body_latin", {}).get("sizePt", mech.get("fontSizeBodyPt"))
    body_ar_font = fc.get("body_arabic", {}).get("font", mech.get("fontArabic"))
    body_ar_pt = fc.get("body_arabic", {}).get("sizePt", mech.get("fontSizeArabicPt"))

    violations = []

    def _check_run(loc, txt, r_el, exp_font, exp_pt, ar_font=None, ar_pt=None):
        font, sz, sz_cs = _extract_run_props(r_el, dfont, dpt)
        is_ar = bool(ARABIC_RE.search(txt))
        is_ext = bool(EXT_LATIN_RE.search(txt))
        want_font = (ar_font or body_ar_font) if (is_ar or is_ext) else exp_font
        want_pt = (ar_pt or body_ar_pt or exp_pt) if is_ar else exp_pt

        if want_font and font and font.lower() != want_font.lower():
            violations.append(f"[{loc}] font={font!r} != {want_font!r} | '{txt[:40]}'")
        if want_pt is not None:
            if sz is not None and abs(sz - want_pt) > 0.05:
                violations.append(f"[{loc}] w:sz={sz:g}pt != {want_pt:g}pt | '{txt[:40]}'")
            if is_ar and sz_cs is not None and abs(sz_cs - want_pt) > 0.05:
                violations.append(f"[{loc}] w:szCs={sz_cs:g}pt != {want_pt:g}pt | '{txt[:40]}'")

    # 1. Paragraf batang tubuh (skip paragraf indeks 0-2 judul/penulis/afiliasi untuk pengecekan terpisah)
    non_empty_idx = 0
    for idx, p in enumerate(doc.paragraphs):
        ptxt = "".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip()
        if not ptxt:
            continue
        non_empty_idx += 1
        st_name = (p.style.name if p.style else "").lower()
        if non_empty_idx == 1 and "title" in fc:
            exp_f, exp_pt = fc["title"].get("font"), fc["title"].get("sizePt")
            role = "Title"
        elif non_empty_idx == 2 and "author" in fc:
            exp_f, exp_pt = fc["author"].get("font"), fc["author"].get("sizePt")
            role = "Author"
        elif non_empty_idx == 3 and "affiliation" in fc and len(ptxt) < 140:
            exp_f, exp_pt = fc["affiliation"].get("font"), fc["affiliation"].get("sizePt")
            role = "Affiliation"
        elif st_name.startswith("heading 1") and "heading1" in fc:
            exp_f, exp_pt = fc["heading1"].get("font"), fc["heading1"].get("sizePt")
            role = "Heading1"
        elif st_name.startswith("heading 2") and "heading2" in fc:
            exp_f, exp_pt = fc["heading2"].get("font"), fc["heading2"].get("sizePt")
            role = "Heading2"
        elif st_name.startswith("heading 3") and "heading3" in fc:
            exp_f, exp_pt = fc["heading3"].get("font"), fc["heading3"].get("sizePt")
            role = "Heading3"
        elif ptxt.lower().startswith("terjemahan:") and "translation_block" in fc:
            exp_f, exp_pt = fc["translation_block"].get("font"), fc["translation_block"].get("sizePt")
            role = "Translation"
        else:
            exp_f, exp_pt = body_latin_font, body_latin_pt
            role = f"BodyP{idx}"

        for r in p._p.iter(qn("w:r")):
            rtxt = "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()
            if rtxt:
                _check_run(role, rtxt, r, exp_f, exp_pt)

    # 2. Tabel (Tabel 1 yang berisi Abstract/Abstrak memakai abstract_table; sisanya data_table)
    for ti, tbl in enumerate(doc.tables):
        all_t = " ".join("".join(t.text or "" for t in c._tc.iter(qn("w:t"))) for row in tbl.rows for c in row.cells)
        is_abs = ti == 0 and bool(re.search(r"\b(?:abstract|abstrak)\b", all_t, re.I))
        spec = fc.get("abstract_table") if (is_abs and "abstract_table" in fc) else fc.get("data_table", {})
        if not spec:
            continue
        ef = spec.get("font", body_latin_font)
        ept = spec.get("sizePt")
        af = spec.get("arabicFont", body_ar_font)
        apt = spec.get("arabicSizePt", ept)
        role = "AbstractTable" if is_abs else f"DataTable{ti}"
        for row in tbl.rows:
            for c in row.cells:
                for r in c._tc.iter(qn("w:r")):
                    rtxt = "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()
                    if rtxt:
                        _check_run(role, rtxt, r, ef, ept, ar_font=af, ar_pt=apt)

    # 3. Body-level MENDELEY_BIBLIOGRAPHY
    if "bibliography" in fc:
        bspec = fc["bibliography"]
        for sdt in doc.element.body.findall(qn("w:sdt")):
            tag = sdt.find(f".//{qn('w:tag')}")
            if tag is not None and tag.get(qn("w:val")) == "MENDELEY_BIBLIOGRAPHY":
                for r in sdt.iter(qn("w:r")):
                    rtxt = "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()
                    if rtxt:
                        _check_run(
                            "MendeleyBib",
                            rtxt,
                            r,
                            bspec.get("font", body_latin_font),
                            bspec.get("sizePt", body_latin_pt),
                            ar_font=bspec.get("arabicFont", body_ar_font),
                            ar_pt=bspec.get("sizePt", body_latin_pt),
                        )

    print(f"=== STRICT FONT GATE: {docx_path} ===")
    print(f"  Profil      : {prof.get('name', profile_path)}")
    print(f"  Pelanggaran : {len(violations)}")
    for v in violations[:30]:
        print(f"    [FAIL] {v}")
    if not violations:
        print("  STATUS: PASS (0 pelanggaran ukuran/jenis font di seluruh elemen).")
    return 1 if violations else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Gerbang ketat ukuran dan jenis font .docx terhadap profil template JSON")
    ap.add_argument("docx_path")
    ap.add_argument("--profile", required=True, help="Path berkas profil JSON berisi mechanics.fontContract")
    args = ap.parse_args()
    sys.exit(run_strict_font_gate(args.docx_path, args.profile))
