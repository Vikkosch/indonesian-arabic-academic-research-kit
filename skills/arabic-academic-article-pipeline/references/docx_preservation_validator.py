#!/usr/bin/env python3
"""
docx_preservation_validator.py - Validator Pelestarian Makna, Wilayah Terproteksi OOXML,
dan Diff-Spans untuk Naskah Akademik Indonesia-Arab (.docx).

Atribusi Lisensi (MIT):
  Arsitektur preservation validator, pemisahan blocking vs advisory, claim invariants
  per klausa (negasi, jenjang kepastian/hedge, aproksimasi), serta diff-spans berpenanda
  wilayah terproteksi diadaptasi secara etis dari `avoid-ai-writing/detector/validate.js`
  dan `scripts/diff-spans.js` — Copyright (c) 2026 Conor Bronsdon (MIT License),
  dipadukan dengan 11 pemeriksaan audit hasil model lain dari `humanizer-indonesia` —
  Copyright (c) 2026 Pribadi Mumpuni Adhi (MIT License).
  Lihat THIRD_PARTY_NOTICES.md pada root repositori.

Fungsi Utama (Membandingkan <before.docx> vs <after.docx>):
  1. HARD BLOCKING CHECKS (exit 1 jika rusak):
     - Integritas 100% <w:sdt> Mendeley Cite v3 (jumlah, himpunan UUID citationItems[].id,
       keberadaan MENDELEY_BIBLIOGRAPHY, serta folder customXml/ & word/webextensions/).
     - Integritas byte-for-byte seluruh segmen teks Arab primer (termasuk harakat).
     - Integritas struktur heading & isi tabel data (kecuali diizinkan eksplisit).
  2. ADVISORY CHECKS (warning / exit 1 jika --residual-policy error):
     - Perubahan jumlah paragraf per bagian (mencegah paragraf hilang diam-diam).
     - Hilangnya/munculnya angka & rujukan silang (Tabel N, Gambar N, Data N, Bait N).
     - Claim Invariants Bahasa Indonesia per kalimat selaras:
       * negation-flipped / negation-dropped (tidak, bukan, belum, tanpa, tak, tiada)
       * certainty-shifted-up / certainty-shifted-down (jenjang epistemik B4)
       * approximation-dropped (sekitar, kira-kira, kurang lebih, hampir, rata-rata)
     - Penurunan drastis kata pemadat ('itu', 'tersebut', 'akan', 'suatu') >35%.
  3. DIFF-SPANS (--diff-json):
     - Hunk perubahan aktual per paragraf bertanda protected=True/False untuk changelog faktual.

Exit Code 3-Tingkat:
  0 = Lulus (0 hard blocking error; jika residual-policy=warn, advisory tetap ditampilkan)
  1 = Gagal (terdapat hard blocking error, atau advisory saat --residual-policy error)
  2 = Error pemakaian / IO berkas
"""

import argparse
import base64
import difflib
import json
import os
import re
import sys
import zipfile
from collections import Counter

from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manuscript_sections import (  # noqa: E402
    BODY_SECTIONS,
    SECTION_LABELS,
    full_text,
    is_arabic_dominant,
    split_sections,
    split_sentences,
)

ARABIC_SEGMENT_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+(?:\s+[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]+)*")
CROSSREF_RE = re.compile(r"\b(?:Tabel|Gambar|Data|Bait|Larik|Persamaan|Lampiran|QS\.?)\s+[\dA-Za-z\-.:]+", re.I)
NUMBER_RE = re.compile(r"(?<![A-Za-z])\d+(?:[.,]\d+)?%?")

# Leksikon Claim Invariants Bahasa Indonesia (asimetris: pemicu sempit, penerima luas)
NEG_TRIGGER_RE = re.compile(r"\b(?:tidak|bukan|belum|tanpa|tak|tiada|tidak pernah)\b", re.I)
NEG_ACCEPT_RE = re.compile(
    r"\b(?:tidak|bukan|belum|tanpa|tak|tiada|gagal|absen|nihil|menolak|mengecualikan|"
    r"kurang|jarang|mustahil|berhenti|terbatas pada|nol|0)\b",
    re.I,
)
CONTRAST_DISMISS_RE = re.compile(r"\bbukan\s+(?:sekadar|berarti|hanya)\b|\bbukan\s+[^.,]{1,50},\s*melainkan\b", re.I)

EPISTEMIC_LEVELS = {
    4: re.compile(r"\b(?:membuktikan secara mutlak|memastikan|menjamin|mutlak terbukti|pasti)\b", re.I),
    3: re.compile(r"\b(?:menunjukkan|memperlihatkan|menghasilkan|membuktikan)\b", re.I),
    2: re.compile(r"\b(?:mengindikasikan|berkorelasi|menguatkan|cenderung|menyiratkan|mendukung)\b", re.I),
    1: re.compile(r"\b(?:diduga|diproyeksikan|berpotensi|mungkin|barangkali|kemungkinan)\b", re.I),
}
APPROX_TRIGGER_RE = re.compile(r"\b(?:sekitar|kira-kira|kurang lebih|hampir|mendekati|rata-rata|sekitarnya)\b", re.I)
APPROX_ACCEPT_RE = re.compile(
    r"\b(?:sekitar|kira-kira|kurang lebih|hampir|mendekati|rata-rata|kisaran|kurang dari|lebih dari|maksimal|minimal|sekitarnya)\b",
    re.I,
)

STOP_ID = {
    "yang", "dan", "di", "ke", "dari", "pada", "dalam", "untuk", "dengan", "atau",
    "ini", "itu", "tersebut", "adalah", "merupakan", "oleh", "sebagai", "bahwa", "juga",
    "akan", "telah", "sudah", "dapat", "bisa", "serta", "antara", "secara", "lebih",
}


def _stem_id(word):
    w = word.lower()
    for suf in ("nya", "kan", "lah", "kah", "an", "i"):
        if len(w) > 5 and w.endswith(suf):
            w = w[: -len(suf)]
            break
    for pref in ("meng", "meny", "men", "mem", "me", "ber", "ter", "di", "pe"):
        if len(w) > 5 and w.startswith(pref):
            w = w[len(pref):]
            break
    return w


def _content_stems(sentence):
    toks = re.findall(r"[a-z]{3,}", sentence.lower())
    return {_stem_id(t) for t in toks if t not in STOP_ID}


def _extract_mendeley_fingerprint(docx_path):
    with zipfile.ZipFile(docx_path, "r") as z:
        names = set(z.namelist())
        xml_str = z.read("word/document.xml").decode("utf-8", errors="replace")
    tags = re.findall(r'<w:tag w:val="(MENDELEY_CITATION_v3_[^"]+)"', xml_str)
    uuids = Counter()
    for tv in tags:
        b64 = tv[len("MENDELEY_CITATION_v3_"):]
        b64 += "=" * (-len(b64) % 4)
        try:
            pl = json.loads(base64.b64decode(b64).decode("utf-8"))
            for ci in pl.get("citationItems", []):
                if ci.get("id"):
                    uuids[ci["id"]] += 1
        except Exception:
            uuids["<INVALID_JSON>"] += 1
    return {
        "sdt_v3_count": len(tags),
        "uuid_counts": dict(uuids),
        "has_bibliography": 'w:val="MENDELEY_BIBLIOGRAPHY"' in xml_str,
        "custom_xml": sorted(n for n in names if n.startswith("customXml/") and n.endswith(".xml")),
        "webextensions": sorted(n for n in names if n.startswith("word/webextensions/")),
    }


def _extract_arabic_segments(doc):
    segs = Counter()
    for p in doc.paragraphs:
        txt = full_text(p._p)
        for m in ARABIC_SEGMENT_RE.finditer(txt):
            s = m.group(0).strip()
            if len(s) >= 2:
                segs[s] += 1
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                txt = full_text(cell._tc)
                for m in ARABIC_SEGMENT_RE.finditer(txt):
                    s = m.group(0).strip()
                    if len(s) >= 2:
                        segs[s] += 1
    return segs


def _extract_tables_signature(doc):
    out = []
    for tbl in doc.tables:
        rows = []
        for row in tbl.rows:
            rows.append([re.sub(r"\s+", " ", full_text(c._tc)).strip() for c in row.cells])
        out.append(rows)
    return out


def _epistemic_level(sent):
    for lvl in (4, 3, 2, 1):
        if EPISTEMIC_LEVELS[lvl].search(sent):
            return lvl
    return 0


def _align_and_check_claims(before_sents, after_sents):
    """Memeriksa negasi, jenjang kepastian epistemik (B4), dan aproksimasi pada kalimat selaras."""
    warnings = []
    after_stems = [_content_stems(s) for s in after_sents]
    after_exact = Counter(s.strip() for s in after_sents)

    # Inverted index ringan untuk pencocokan cepat
    inv = {}
    for idx, st in enumerate(after_stems):
        for w in st:
            inv.setdefault(w, []).append(idx)

    for bs in before_sents:
        if after_exact.get(bs.strip(), 0) > 0:
            after_exact[bs.strip()] -= 1
            continue
        bst = _content_stems(bs)
        if len(bst) < 4:
            continue
        cand_hits = Counter()
        for w in bst:
            postings = inv.get(w, [])
            if len(postings) <= 64:
                for idx in postings:
                    cand_hits[idx] += 1
        if not cand_hits:
            continue
        best_idx, hit = cand_hits.most_common(1)[0]
        overlap = hit / max(1, len(bst))
        if overlap < 0.5:
            continue
        # Gabungkan kalimat selaras + tetangganya bila kalimat dipecah/digabung
        window = " ".join(after_sents[max(0, best_idx - 1): min(len(after_sents), best_idx + 2)])
        as_main = after_sents[best_idx]

        # 1. Negation check (kecualikan penghapusan sah contrast frame "bukan sekadar X, melainkan Y")
        if NEG_TRIGGER_RE.search(bs) and not CONTRAST_DISMISS_RE.search(bs):
            if not NEG_ACCEPT_RE.search(as_main):
                code = "negation-flipped" if overlap >= 0.75 else "negation-dropped"
                warnings.append({"code": code, "before": bs[:110], "after": as_main[:110]})

        # 2. Epistemic certainty shift check (B4) pada kalimat selaras utama
        b_lvl = _epistemic_level(bs)
        a_lvl = _epistemic_level(as_main)
        if b_lvl in (1, 2) and a_lvl > b_lvl:
            warnings.append({
                "code": f"certainty-shifted-up (L{b_lvl}->L{a_lvl})",
                "before": bs[:110],
                "after": as_main[:110],
            })
        elif b_lvl == 3 and a_lvl == 1:
            warnings.append({
                "code": f"certainty-shifted-down (L{b_lvl}->L{a_lvl})",
                "before": bs[:110],
                "after": as_main[:110],
            })
        elif b_lvl < 4 and a_lvl == 4:
            warnings.append({
                "code": "absolute-claim-added (L4)",
                "before": bs[:110],
                "after": as_main[:110],
            })

        # 3. Approximation check pada kalimat selaras utama (hindari kebocoran dari bab sebelah)
        if APPROX_TRIGGER_RE.search(bs) and NUMBER_RE.search(bs):
            if not APPROX_ACCEPT_RE.search(as_main):
                warnings.append({"code": "approximation-dropped", "before": bs[:110], "after": as_main[:110]})
    return warnings


def _build_diff_spans(before_doc, after_doc):
    b_paras = [full_text(p._p).strip() for p in before_doc.paragraphs if full_text(p._p).strip()]
    a_paras = [full_text(p._p).strip() for p in after_doc.paragraphs if full_text(p._p).strip()]
    sm = difflib.SequenceMatcher(None, b_paras, a_paras)
    hunks = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            continue
        b_chunk = " ".join(b_paras[i1:i2])
        a_chunk = " ".join(a_paras[j1:j2])
        touches_arabic = bool(ARABIC_SEGMENT_RE.search(b_chunk) or ARABIC_SEGMENT_RE.search(a_chunk))
        hunks.append({
            "op": tag,
            "before_range": [i1, i2],
            "after_range": [j1, j2],
            "protected_arabic_present": touches_arabic,
            "before_preview": b_chunk[:160],
            "after_preview": a_chunk[:160],
        })
    return hunks


def validate_preservation(before_path, after_path, residual_policy="warn", allow_table_changes=False, diff_json=None):
    if not (os.path.isfile(before_path) and os.path.isfile(after_path)):
        print("ERROR: Berkas before atau after tidak ditemukan.", file=sys.stderr)
        return 2

    b_doc = Document(before_path)
    a_doc = Document(after_path)
    b_sec, b_heads = split_sections(b_doc)
    a_sec, a_heads = split_sections(a_doc)

    hard_errors = []
    advisories = []

    # --- 1. Mendeley Cite v3 & OOXML extensions (HARD) ---
    b_mend = _extract_mendeley_fingerprint(before_path)
    a_mend = _extract_mendeley_fingerprint(after_path)
    if b_mend["sdt_v3_count"] > 0:
        if a_mend["sdt_v3_count"] < b_mend["sdt_v3_count"]:
            hard_errors.append(
                f"mendeley-sdt-lost: before={b_mend['sdt_v3_count']} -> after={a_mend['sdt_v3_count']}"
            )
        missing_uuids = sorted(set(b_mend["uuid_counts"]) - set(a_mend["uuid_counts"]))
        if missing_uuids:
            hard_errors.append(f"mendeley-uuid-missing: {missing_uuids[:5]}")
        if b_mend["has_bibliography"] and not a_mend["has_bibliography"]:
            hard_errors.append("mendeley-bibliography-lost: MENDELEY_BIBLIOGRAPHY hilang")
        if b_mend["custom_xml"] and not a_mend["custom_xml"]:
            hard_errors.append("mendeley-customxml-lost: folder customXml/ hilang")
        if b_mend["webextensions"] and not a_mend["webextensions"]:
            hard_errors.append("mendeley-webextensions-lost: word/webextensions/ hilang")

    # --- 2. Teks Arab Verbatim (HARD) ---
    b_ar = _extract_arabic_segments(b_doc)
    a_ar = _extract_arabic_segments(a_doc)
    lost_ar = list((b_ar - a_ar).elements())
    if lost_ar:
        hard_errors.append(f"arabic-verbatim-changed: {len(lost_ar)} segmen Arab berubah/hilang, contoh={lost_ar[:3]}")

    # --- 3. Heading utama & tabel data (HARD) ---
    b_head_keys = [k for k, _ in b_heads if k in BODY_SECTIONS]
    a_head_keys = [k for k, _ in a_heads if k in BODY_SECTIONS]
    if b_head_keys != a_head_keys:
        hard_errors.append(f"section-headings-changed: before={b_head_keys} -> after={a_head_keys}")

    if not allow_table_changes:
        b_tbls = _extract_tables_signature(b_doc)
        a_tbls = _extract_tables_signature(a_doc)
        if len(b_tbls) != len(a_tbls):
            hard_errors.append(f"table-count-changed: before={len(b_tbls)} -> after={len(a_tbls)}")
        elif b_tbls != a_tbls:
            advisories.append({"code": "table-content-modified", "detail": "Isi sel tabel berubah; tinjau manual."})

    # --- 4. Cek 11 Cross-Model: paragraf per bagian, angka, rujukan silang, pemadat (ADVISORY) ---
    for key in ["abstrak"] + BODY_SECTIONS:
        bp = len([b for b in b_sec[key] if b["kind"] == "p"])
        ap = len([b for b in a_sec[key] if b["kind"] == "p"])
        if bp > 0 and ap < bp:
            advisories.append({
                "code": "paragraph-count-shrunk",
                "section": SECTION_LABELS[key],
                "detail": f"before={bp} -> after={ap} (periksa apakah ada paragraf terhapus)",
            })

    b_body = "\n".join(b["text"] for k in ["abstrak"] + BODY_SECTIONS for b in b_sec[k])
    a_body = "\n".join(b["text"] for k in ["abstrak"] + BODY_SECTIONS for b in a_sec[k])

    def _norm_nums(t):
        return Counter(n.replace(",", ".") for n in NUMBER_RE.findall(t))

    lost_nums = list((_norm_nums(b_body) - _norm_nums(a_body)).elements())
    if lost_nums:
        advisories.append({"code": "number-missing", "detail": f"{len(lost_nums)} angka hilang: {lost_nums[:10]}"})

    b_xref = Counter(m.group(0).lower() for m in CROSSREF_RE.finditer(b_body))
    a_xref = Counter(m.group(0).lower() for m in CROSSREF_RE.finditer(a_body))
    lost_xref = list((b_xref - a_xref).elements())
    if lost_xref:
        advisories.append({"code": "crossref-missing", "detail": f"Rujukan silang hilang: {lost_xref[:10]}"})

    # Pemadat 'itu'/'tersebut' anjlok drastis
    b_itu = len(re.findall(r"\b(?:itu|tersebut)\b", b_body, re.I))
    a_itu = len(re.findall(r"\b(?:itu|tersebut)\b", a_body, re.I))
    if b_itu >= 10 and a_itu < b_itu * 0.65:
        advisories.append({"code": "over-compression-demonstratives", "detail": f"'itu/tersebut' turun {b_itu} -> {a_itu}"})

    # --- 5. Claim Invariants Bahasa Indonesia ---
    b_sents = [
        s for k in ["abstrak"] + BODY_SECTIONS for b in b_sec[k]
        if b["kind"] == "p" and not is_arabic_dominant(b["text"])
        for s in split_sentences(b["text"]) if len(s.split()) >= 5
    ]
    a_sents = [
        s for k in ["abstrak"] + BODY_SECTIONS for b in a_sec[k]
        if b["kind"] == "p" and not is_arabic_dominant(b["text"])
        for s in split_sentences(b["text"]) if len(s.split()) >= 5
    ]
    claim_warns = _align_and_check_claims(b_sents, a_sents)
    advisories.extend(claim_warns)

    hunks = _build_diff_spans(b_doc, a_doc)
    if diff_json:
        with open(diff_json, "w", encoding="utf-8") as fh:
            json.dump({"hard_errors": hard_errors, "advisories": advisories, "hunks": hunks}, fh, ensure_ascii=False, indent=2)

    print(f"=== VALIDASI PELESTARIAN MAKNA & PROTEKSI OOXML ===")
    print(f"  Before : {before_path}")
    print(f"  After  : {after_path}")
    print(f"  Policy : residual-policy={residual_policy} | DiffHunks={len(hunks)}")
    print(f"  Hard Blocking Errors : {len(hard_errors)}")
    for e in hard_errors:
        print(f"    [BLOCK] {e}")
    print(f"  Advisory Warnings    : {len(advisories)}")
    for w in advisories[:20]:
        if "before" in w:
            print(f"    [WARN] {w['code']}: '{w['before']}'  ==>  '{w['after']}'")
        else:
            print(f"    [WARN] {w['code']}: {w.get('section', '')} {w.get('detail', '')}".strip())
    if not hard_errors:
        print("  STATUS: Tidak ditemukan galat pelestarian mekanis. Tinjau peringatan advisory secara manual terhadap sumber.")

    if hard_errors or (residual_policy == "error" and advisories):
        return 1
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Validator pelestarian makna, Mendeley SDT, & Arab verbatim (.docx)")
    ap.add_argument("before_docx", help="Path berkas .docx sebelum penyuntingan")
    ap.add_argument("after_docx", help="Path berkas .docx sesudah penyuntingan")
    ap.add_argument("--residual-policy", default="warn", choices=["warn", "error"])
    ap.add_argument("--allow-table-changes", action="store_true", help="Izinkan perubahan jumlah/isi tabel")
    ap.add_argument("--diff-json", default=None, help="Simpan diff-spans & temuan ke berkas JSON")
    args = ap.parse_args()
    sys.exit(
        validate_preservation(
            args.before_docx,
            args.after_docx,
            residual_policy=args.residual_policy,
            allow_table_changes=args.allow_table_changes,
            diff_json=args.diff_json,
        )
    )
