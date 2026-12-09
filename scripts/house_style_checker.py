#!/usr/bin/env python3
"""
house_style_checker.py - Validator Deklaratif Profil House-Style (examples/house-style/*.json)
terhadap berkas naskah .docx.

Atribusi Lisensi (MIT):
  Konsep pemisahan `register` (model-applied) vs `mechanics` (hard / advisory / model-only)
  dan exit code 3-tingkat (0 clean, 1 hard violation, 2 tool/IO error) diadaptasi dari
  `avoid-ai-writing/scripts/check-style.js` — Copyright (c) 2026 Conor Bronsdon (MIT License).

Penggunaan CLI:
  python scripts/house_style_checker.py "naskah.docx" --style "examples/house-style/jurnal-sinta-id.json"
"""

import argparse
import json
import os
import re
import sys

from docx import Document
from docx.oxml.ns import qn

PIPELINE_REF_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "skills",
    "arabic-academic-article-pipeline",
    "references",
)
sys.path.insert(0, PIPELINE_REF_DIR)
from manuscript_sections import (  # noqa: E402
    BODY_SECTIONS,
    count_words,
    full_text,
    is_arabic_dominant,
    split_sections,
)

DIAC_RE = re.compile(r"[ḥṣṭḍẓāīūʿʾḤṢṬḌẒĀĪŪ]")
EN_DASH_RANGE_RE = re.compile(r"\d\s?\u2013\s?\d")
ALLOWED_MECHANIC_KEYS = {
    "paperSizeCm", "marginsCm", "fontLatin", "fontSizeBodyPt", "fontArabic",
    "fontSizeArabicPt", "citationStyle", "citationPageNumbers", "transliteration",
    "dataMode", "emDash", "enDashInProse", "guillemets", "boldInProse",
    "pronounSaya", "forbidBila", "forbidEtAlInNonCitationProse",
    "wordRange", "abstractWords", "titleMaxWords", "conclusionMaxParagraphs",
    "affiliationFormat", "fontContract",
}


def check_house_style(docx_path, style_path):
    if not (os.path.isfile(docx_path) and os.path.isfile(style_path)):
        print("ERROR: Berkas .docx atau berkas profil style JSON tidak ditemukan.", file=sys.stderr)
        return 2

    with open(style_path, encoding="utf-8") as fh:
        cfg = json.load(fh)
    mech = cfg.get("mechanics", {})
    unknown = sorted(set(mech.keys()) - ALLOWED_MECHANIC_KEYS)

    doc = Document(docx_path)
    sections, _ = split_sections(doc)
    body_text = "\n".join(b["text"] for k in ["abstrak"] + BODY_SECTIONS for b in sections[k])
    full_doc_text = full_text(doc.element.body)

    hard = []
    advisory = []

    if unknown:
        advisory.append(f"Kunci mechanics tak dikenal (diabaikan): {unknown}")

    # 1. Em-dash
    if mech.get("emDash") == "never":
        cnt = body_text.count("\u2014")
        if cnt > 0:
            hard.append(f"emDash=never dilanggar: ditemukan {cnt} em-dash (—) di batang tubuh.")

    # 2. En-dash non-rentang di prosa
    if mech.get("enDashInProse") in ("never", "range-only"):
        non_range = body_text.count("\u2013") - len(EN_DASH_RANGE_RE.findall(body_text))
        if non_range > 0:
            hard.append(f"enDashInProse={mech['enDashInProse']} dilanggar: {non_range} en-dash non-rentang di prosa.")

    # 3. Guillemets
    if mech.get("guillemets") == "never":
        cnt = full_doc_text.count("«") + full_doc_text.count("»")
        if cnt > 0:
            hard.append(f"guillemets=never dilanggar: ditemukan {cnt} guillemet («/»).")

    # 4. Bold acak di prosa
    if mech.get("boldInProse") == "never":
        bold_hits = 0
        for k in ["abstrak"] + BODY_SECTIONS:
            for b in sections[k]:
                if b["kind"] != "p" or len(b["text"].strip()) <= 140 or is_arabic_dominant(b["text"]):
                    continue
                if (b["style"] or "").lower().startswith("heading"):
                    continue
                runs = [r for r in b["el"].iter(qn("w:r")) if "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()]
                for r in runs[1:]:
                    rpr = r.find(qn("w:rPr"))
                    be = rpr.find(qn("w:b")) if rpr is not None else None
                    if be is not None and be.get(qn("w:val")) not in ("0", "false"):
                        bold_hits += 1
                        break
        if bold_hits > 0:
            hard.append(f"boldInProse=never dilanggar: {bold_hits} paragraf narasi memuat cetak tebal acak di tengah paragraf.")

    # 5. Transliterasi Non-Diakritik di batang tubuh
    if mech.get("transliteration") == "plain-ascii-apostrophe":
        diacs = DIAC_RE.findall(body_text)
        if diacs:
            hard.append(f"transliteration=plain-ascii-apostrophe dilanggar: {len(diacs)} diakritik Latin di batang tubuh ({sorted(set(diacs))[:6]}).")

    # 6. Kata ganti 'saya' di luar kutipan
    if mech.get("pronounSaya") == "never":
        no_quotes = re.sub(r'["\u201c][^"\u201d]*["\u201d]', " ", body_text)
        cnt = len(re.findall(r"\b(?:saya|aku)\b", no_quotes, re.I))
        if cnt > 0:
            hard.append(f"pronounSaya=never dilanggar: ditemukan {cnt} kemunculan 'saya/aku' di luar kutipan.")

    # 7. et al. non-sitasi
    if mech.get("forbidEtAlInNonCitationProse"):
        cnt = len(re.findall(r"\bet\s+al\.(?!\s*,?\s*\(?(?:1[5-9]|20)\d{2})", body_text, re.I))
        if cnt > 0:
            hard.append(f"forbidEtAlInNonCitationProse dilanggar: {cnt} 'et al.' non-sitasi (ganti 'dan kawan-kawan').")

    # 8. hlm./pp. pada sitasi teori
    if mech.get("citationPageNumbers") == "forbid-for-theory":
        cnt = len(re.findall(r"\((?:1[5-9]|20)\d{2}[a-z]?,\s*(?:hlm\.|h\.|p\.|pp\.)\s*\d+", body_text, re.I))
        if cnt > 0:
            hard.append(f"citationPageNumbers=forbid-for-theory dilanggar: {cnt} sitasi memuat hlm./pp.")

    # 9. Advisory: ukuran kertas, rentang kata, abstrak, paragraf kesimpulan, batas kata judul
    if "paperSizeCm" in mech and doc.sections:
        w_cm = round(doc.sections[0].page_width.cm, 1)
        h_cm = round(doc.sections[0].page_height.cm, 1)
        ew, eh = mech["paperSizeCm"]
        if abs(w_cm - ew) > 0.4 or abs(h_cm - eh) > 0.4:
            advisory.append(f"Ukuran kertas {w_cm}x{h_cm} cm berbeda dari profil {ew}x{eh} cm.")

    body_words = sum(count_words(b["text"])[0] for k in BODY_SECTIONS for b in sections[k])
    if "wordRange" in mech:
        lo, hi = mech["wordRange"]
        if not (lo <= body_words <= hi):
            advisory.append(f"Jumlah kata body A-D = {body_words} di luar rentang profil {lo}-{hi}.")

    abs_words = sum(count_words(b["text"])[0] for b in sections["abstrak"])
    if "abstractWords" in mech and abs_words > 0:
        lo, hi = mech["abstractWords"]
        if not (lo <= abs_words <= hi):
            advisory.append(f"Jumlah kata Abstrak = {abs_words} di luar rentang profil {lo}-{hi}.")

    if "conclusionMaxParagraphs" in mech:
        cp = len([b for b in sections["kesimpulan"] if b["kind"] == "p"])
        if cp > mech["conclusionMaxParagraphs"]:
            advisory.append(f"Paragraf Kesimpulan = {cp} melebihi batas profil ({mech['conclusionMaxParagraphs']}).")

    if "titleMaxWords" in mech and sections["judul"]:
        tw = count_words(sections["judul"][0]["text"])[0]
        if tw > mech["titleMaxWords"]:
            advisory.append(f"Judul berjumlah {tw} kata melebihi batas profil ({mech['titleMaxWords']} kata).")

    print(f"=== HOUSE-STYLE CHECK: {cfg.get('name', style_path)} ===")
    print(f"  Dokumen      : {docx_path}")
    print(f"  Hard Errors  : {len(hard)}")
    for h in hard:
        print(f"    [HARD] {h}")
    print(f"  Advisories   : {len(advisory)}")
    for a in advisory:
        print(f"    [WARN] {a}")
    if not hard:
        print("  STATUS: Checkable hard mechanics verified (0 hard violations).")
    return 1 if hard else 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Validator deklaratif profil house-style JSON terhadap .docx")
    ap.add_argument("docx_path")
    ap.add_argument("--style", required=True, help="Path ke berkas examples/house-style/*.json")
    args = ap.parse_args()
    sys.exit(check_house_style(args.docx_path, args.style))
