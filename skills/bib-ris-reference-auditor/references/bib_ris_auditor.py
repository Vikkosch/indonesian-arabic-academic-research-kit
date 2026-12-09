#!/usr/bin/env python3
"""
bib_ris_auditor.py - Auditor & Utilitas Komprehensif Berkas .ris, .bib, Berkas Fisik Lokal, & Naskah .docx (v2.0.0)

Fitur:
  1. audit     : paritas 1-to-1 berkas fisik vs L1 (.ris) & file (.bib), cek polusi URL,
                 strict BibTeX brace-balance parser (tangkap bug seperti Tad}a>dd),
                 cek batas Mendeley `edition <= 20` karakter (ET / edition),
                 cek lembaga ({{...}} / koma trailing), cek mononim, cek berkas residu (.bak),
                 cek SP-EP vs halaman PDF, blokir Zona Dapus dari DOI hijacking,
                 deteksi kemiripan ortografi, dan audit dua arah .docx (XML-aware <w:sdt>).
  2. peek      : ekstrak halaman 1-2 & 2 halaman akhir PDF + ukuran biner riil (anti salah vonis 0 byte).
  3. dedup     : deteksi duplikat biner SHA-256 & kemiripan judul berekstensi sama
                 (menghormati aturan "no duplicates except different file extension types").
  4. subset    : ekspor tepat N entri tersitir dari master .ris/.bib untuk impor Mendeley yang bersih.
  5. check-doi : verifikasi live DOI terhadap Crossref REST API (menangkap DOI salah cetak / HTTP 404).
  6. rename    : penamaan ulang seragam berkas fisik berbasis metadata RIS (dry-run default, --apply untuk eksekusi).

Penggunaan CLI:
  python bib_ris_auditor.py audit "path/references" --ris "ref.ris" --bib "ref.bib" --docx "naskah.docx" --allowed-domains "doi.org"
  python bib_ris_auditor.py peek "path/references" --limit 5
  python bib_ris_auditor.py dedup "path/references"
  python bib_ris_auditor.py subset --ris "ref.ris" --bib "ref.bib" --keys "Ullmann1962,Ryding2005" --out-prefix "cited_only"
  python bib_ris_auditor.py check-doi --ris "ref.ris"
  python bib_ris_auditor.py rename "path/references" --ris "ref.ris" --pattern "{year} - {title}"
"""

import argparse
from difflib import SequenceMatcher
import hashlib
import json
import os
import re
import sys
import unicodedata
import urllib.error
import urllib.parse
import urllib.request

MENDELEY_MAX_EDITION_LEN = 20

INSTITUTION_HINTS = [
    "majma", "lughah", "kementerian", "ministry", "departemen", "badan ",
    "lembaga", "universitas", "university", "institute", "institut",
    "organization", "organisation", "council", "association", "committee",
    "unesco", "who", "bps", "mui", "kemenag",
]

TRAILING_EXCLUSION_HINTS = [
    "intentionally left blank",
    "halaman ini sengaja dikosongkan",
    "sengaja dikosongkan",
    "author guidelines",
    "editorial board",
    "list of reviewers",
    "call for papers",
]

COVER_SHEET_HINTS = [
    "downloaded from",
    "see discussions, stats, and author profiles",
    "provided by",
    "your use of the jstor archive",
]

BACKUP_EXTS = (".bak", ".full_bak", ".orig", ".tmp", ".old")

REFERENCES_HEADING_RE = re.compile(
    r"(?:^|\n)\s*(?:\d+\.?\s*)?(?:references|bibliography|works cited|daftar pustaka|kepustakaan|المصادر والمراجع|المراجع)\b",
    re.I,
)


def ascii_fold(text):
    nfkd = unicodedata.normalize("NFKD", text or "")
    s = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[‘’'ʻʼ`ʿʾ\-]", "", s).lower().strip()


def orthographic_skeleton(name):
    s = re.sub(r"[^a-z]", "", ascii_fold(name))
    s = re.sub(r"(.)\1+", r"\1", s)
    s = s.replace("y", "i")
    s = re.sub(r"[aeiou]+", "a", s)
    return s


def surname_of(au_str):
    return (au_str or "").split(",")[0].strip()


def detect_similarity_risks(entries, is_ris=True):
    records = []
    for e in entries:
        eid = e.get("ID", "?") if is_ris else e.get("_key", "?")
        py = e.get("PY", "") if is_ris else e.get("year", "")
        ti = e.get("TI", "") if is_ris else e.get("title", "")
        pb = e.get("PB", "") if is_ris else e.get("publisher", "")
        if is_ris:
            au_list = e.get("AU", [])
            f_path = (e.get("L1") or [""])[0]
        else:
            raw_au = e.get("author", "").strip("{}")
            au_list = [x.strip() for x in raw_au.split(" and ") if x.strip()]
            f_path = e.get("file", "")
        first_sur = surname_of(au_list[0]) if au_list else ""
        records.append({
            "id": eid, "year": py, "title": ti, "pub": pb,
            "authors": au_list, "first_sur": first_sur,
            "fname": os.path.basename(f_path) if f_path else "",
        })

    name_pairs = []
    all_surnames = {}
    for rec in records:
        for au in rec["authors"]:
            sur = surname_of(au)
            if len(sur) >= 4:
                all_surnames.setdefault(sur, set()).add(rec["id"])
    sur_keys = sorted(all_surnames.keys())
    for i in range(len(sur_keys)):
        for j in range(i + 1, len(sur_keys)):
            a, b = sur_keys[i], sur_keys[j]
            fa, fb = ascii_fold(a), ascii_fold(b)
            if fa == fb:
                continue
            sk_match = orthographic_skeleton(a) == orthographic_skeleton(b)
            sim = SequenceMatcher(None, fa, fb).ratio()
            if sk_match or sim >= 0.85:
                name_pairs.append((f"{a} ({sorted(all_surnames[a])[:2]})", f"{b} ({sorted(all_surnames[b])[:2]})", f"sim={sim:.2f}"))

    title_pairs = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            t1, t2 = ascii_fold(records[i]["title"]), ascii_fold(records[j]["title"])
            if len(t1) < 12 or len(t2) < 12:
                continue
            r = SequenceMatcher(None, t1, t2).ratio()
            if r >= 0.78:
                title_pairs.append((records[i]["id"], records[j]["id"], f"ratio={r:.2f}"))

    pub_pairs = []
    pubs = sorted({r["pub"] for r in records if len(r["pub"]) >= 6})
    for i in range(len(pubs)):
        for j in range(i + 1, len(pubs)):
            p1, p2 = ascii_fold(pubs[i]), ascii_fold(pubs[j])
            if p1 == p2:
                continue
            r = SequenceMatcher(None, p1, p2).ratio()
            if r >= 0.82:
                pub_pairs.append((pubs[i], pubs[j], f"ratio={r:.2f}"))

    ay_map = {}
    for rec in records:
        if rec["first_sur"] and rec["year"]:
            ay_map.setdefault((ascii_fold(rec["first_sur"]), rec["year"]), []).append(rec["id"])
    same_author_year = [(f"{k[0]} ({k[1]})", ids) for k, ids in sorted(ay_map.items()) if len(ids) > 1]

    return name_pairs, title_pairs, pub_pairs, same_author_year


def parse_ris(path):
    entries = []
    cur = None
    raw_lines = []
    with open(path, "r", encoding="utf-8-sig") as f:
        for line_no, raw in enumerate(f, 1):
            line = raw.rstrip("\r\n")
            if not line.strip():
                continue
            m = re.match(r"^([A-Z0-9]{2})\s{2}-\s?(.*)$", line)
            if not m:
                continue
            tag, val = m.group(1), m.group(2).strip()
            if tag == "TY":
                cur = {"_line": line_no, "TY": val, "AU": [], "UR": [], "L1": []}
                raw_lines = [line]
            elif tag == "ER":
                if cur is not None:
                    raw_lines.append(line)
                    cur["_raw_block"] = "\n".join(raw_lines)
                    entries.append(cur)
                cur = None
                raw_lines = []
            elif cur is not None:
                raw_lines.append(line)
                if tag in ("AU", "UR", "L1"):
                    cur.setdefault(tag, []).append(val)
                else:
                    cur[tag] = val
    return entries


def parse_bib(path):
    """
    Parser BibTeX sadar kurung kurawal (mendukung nilai multi-baris dan mendeteksi
    ketidakseimbangan kurung kurawal seperti kesalahan transliterasi ASCII `Tad}a>dd`).
    Mengembalikan (entries, syntax_errors).
    """
    with open(path, "r", encoding="utf-8-sig") as f:
        text = f.read()

    entries = []
    syntax_errors = []
    pattern = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
    starts = list(pattern.finditer(text))
    for i, m in enumerate(starts):
        etype = m.group(1).lower()
        key = m.group(2).strip()
        start_pos = m.start()
        end_pos = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        raw_entry = text[start_pos:end_pos].strip()

        # Cek keseimbangan kurung kurawal pada keseluruhan blok entri
        depth = 0
        premature_close = False
        body_start = m.end() - start_pos
        for idx_c, ch in enumerate(raw_entry):
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth < 0:
                    syntax_errors.append((key, "kurung kurawal tutup '}' berlebih/cacat"))
                    break
                if depth == 0 and idx_c < len(raw_entry) - 1:
                    trailing = raw_entry[idx_c + 1:].strip()
                    if trailing and not trailing.startswith("%"):
                        premature_close = True
                        syntax_errors.append((key, f"entri tertutup dini oleh '}}' sebelum selesai: {trailing[:45]!r}"))
                        break
        if depth > 0:
            syntax_errors.append((key, f"kurung kurawal terbuka '{{' tidak tertutup (selisih={depth})"))

        body = raw_entry[body_start:]
        fields = {"_type": etype, "_key": key, "_raw_entry": raw_entry}

        # Parse field dengan pelacakan kedalaman kurung kurawal (mendukung multiline & {{...}})
        pos = 0
        n = len(body)
        while pos < n:
            fm = re.search(r"([a-zA-Z0-9_\-]+)\s*=\s*", body[pos:])
            if not fm:
                break
            fname = fm.group(1).lower()
            vpos = pos + fm.end()
            while vpos < n and body[vpos].isspace():
                vpos += 1
            if vpos >= n:
                break
            if body[vpos] == "{":
                d = 1
                j = vpos + 1
                while j < n and d > 0:
                    if body[j] == "{":
                        d += 1
                    elif body[j] == "}":
                        d -= 1
                    j += 1
                val = body[vpos + 1: j - 1].strip() if d == 0 else body[vpos + 1:].strip()
                fields[fname] = re.sub(r"\s+", " ", val)
                pos = j
            elif body[vpos] == '"':
                j = vpos + 1
                while j < n and not (body[j] == '"' and body[j - 1] != "\\"):
                    j += 1
                fields[fname] = body[vpos + 1: j].strip()
                pos = j + 1
            else:
                j = vpos
                while j < n and body[j] not in ",}\r\n":
                    j += 1
                fields[fname] = body[vpos:j].strip()
                pos = j

        entries.append(fields)
    return entries, syntax_errors


def norm_path(p):
    return os.path.normpath(p.strip().replace("/", os.sep))


def audit_all(ref_dir, ris_path=None, bib_path=None, docx_path=None, allowed_domains=None):
    allowed_web_hosts = tuple(d.strip().lower() for d in (allowed_domains or ["doi.org"]) if d.strip())
    disk_files = {}
    backup_files = []
    for fn in os.listdir(ref_dir):
        full = os.path.join(ref_dir, fn)
        if not os.path.isfile(full) or fn.startswith("~$"):
            continue
        low = fn.lower()
        if low.endswith(BACKUP_EXTS):
            backup_files.append(fn)
            continue
        if low.endswith((".ris", ".bib")):
            continue
        disk_files[os.path.normcase(os.path.normpath(full))] = fn

    print("=== AUDIT REFERENSI (v2.0) ===")
    print(f"Folder fisik : {ref_dir} ({len(disk_files)} berkas dokumen | residu cadangan={len(backup_files)} {backup_files[:5]})")

    ris_entries = parse_ris(ris_path) if ris_path else []
    bib_entries, bib_syntax_errors = parse_bib(bib_path) if bib_path else ([], [])

    if ris_path:
        print(f"\n[1] Audit RIS: {ris_path} ({len(ris_entries)} entri)")
        ris_files = set()
        ur_pollutions = []
        missing_l1 = []
        inst_warn_ris = []
        missing_year_ris = []
        edition_too_long_ris = []
        titlecase_conj_ris = []
        arabic_title_ris = []

        for e in ris_entries:
            eid = e.get("ID", f"line {e.get('_line')}")
            ty = e.get("TY", "?")
            if not e.get("PY"):
                missing_year_ris.append(eid)
            if e.get("ET") and len(e["ET"]) > MENDELEY_MAX_EDITION_LEN:
                edition_too_long_ris.append((eid, len(e["ET"]), e["ET"]))
            for fld in ("TI", "T1", "T2", "JO"):
                fv = e.get(fld, "")
                if fv and re.search(r"(?<=[a-z,]\s)\b(?:Dan|Dengan|Di|Pada|Dari|Untuk|Dalam|Yang|Atau)\b(?=\s+[A-Z])", fv):
                    titlecase_conj_ris.append((eid, fld, fv[:70]))
                if fv and re.search(r"[\u0600-\u06FF]", fv):
                    arabic_title_ris.append((eid, fld, fv[:70]))
            if e.get("UR") and ty not in ("ELEC", "GEN"):
                ur_pollutions.append((eid, ty, e["UR"]))
            if not e.get("L1"):
                if ty != "ELEC":
                    missing_l1.append((eid, "Tanpa tag L1"))
            else:
                for p in e["L1"]:
                    np = os.path.normcase(norm_path(p))
                    ris_files.add(np)
                    if not os.path.exists(norm_path(p)):
                        missing_l1.append((eid, f"File tidak ditemukan: {p}"))
            for au in e.get("AU", []):
                low = au.lower()
                if any(h in low for h in INSTITUTION_HINTS) and "," not in au:
                    inst_warn_ris.append((eid, au))

        unindexed_ris = [fn for np, fn in sorted(disk_files.items(), key=lambda x: x[1]) if np not in ris_files]

        page_mismatches = []
        doi_checks = []
        try:
            import pymupdf
        except ImportError:
            pymupdf = None
        if pymupdf is not None:
            for e in ris_entries:
                if e.get("TY") != "JOUR" or not e.get("L1"):
                    continue
                fp = norm_path(e["L1"][0])
                sp, ep = e.get("SP", ""), e.get("EP", "")
                doi_val = (e.get("DO") or "").strip().lower()
                if os.path.exists(fp) and fp.lower().endswith(".pdf"):
                    try:
                        pdoc = pymupdf.open(fp)
                        if sp.isdigit() and ep.isdigit():
                            span = int(ep) - int(sp) + 1
                            if len(pdoc) != span:
                                last_txt = re.sub(r"\s+", " ", pdoc[-1].get_text("text")).strip()
                                reason = "blank/trailing exclusion" if (
                                    len(last_txt) < 180 or any(h in last_txt.lower() for h in TRAILING_EXCLUSION_HINTS)
                                ) else "cek cover/eLocator/selisih fisik"
                                page_mismatches.append((e.get("ID", "?"), f"SP-EP={sp}-{ep} ({span}p)", f"PDF={len(pdoc)}p", reason))
                        if doi_val:
                            front_txt = "\n".join(pdoc[k].get_text("text") for k in range(min(2, len(pdoc)))).lower()
                            if not front_txt.strip():
                                continue
                            if doi_val not in front_txt:
                                back_txt = "\n".join(pdoc[k].get_text("text") for k in range(max(2, len(pdoc) - 2), len(pdoc))).lower()
                                if doi_val in back_txt:
                                    doi_checks.append((e.get("ID", "?"), doi_val, "SUSPECT_DAPUS_DOI_HIJACK"))
                                else:
                                    doi_checks.append((e.get("ID", "?"), doi_val, "DOI_NOT_IN_P1_P2_CHECK_CROSSREF"))
                    except Exception:
                        pass

        print(f"    - Polusi UR (non-ELEC/GEN)   : {len(ur_pollutions)} -> {ur_pollutions[:5]}")
        print(f"    - L1 hilang / path putus     : {len(missing_l1)} -> {missing_l1[:5]}")
        print(f"    - Berkas fisik belum di-RIS  : {len(unindexed_ris)} -> {unindexed_ris[:5]}")
        print(f"    - Lembaga tanpa koma di RIS  : {len(inst_warn_ris)} -> {inst_warn_ris}")
        print(f"    - Tahun (PY) kosong          : {len(missing_year_ris)} -> {missing_year_ris}")
        print(f"    - ET > {MENDELEY_MAX_EDITION_LEN} char (bug Mendeley): {len(edition_too_long_ris)} -> {edition_too_long_ris}")
        print(f"    - Konjungsi kapital TitleCase: {len(titlecase_conj_ris)} -> {titlecase_conj_ris[:5]}")
        print(f"    - Aksara Arab di judul/jurnal: {len(arabic_title_ris)} (cek shaping RTL/non-italic) -> {arabic_title_ris[:5]}")
        print(f"    - Selisih SP-EP vs jml PDF   : {len(page_mismatches)} -> {page_mismatches}")
        print(f"    - Audit DOI Front-Matter     : {len(doi_checks)} -> {doi_checks}")

    if bib_path:
        print(f"\n[2] Audit BibTeX: {bib_path} ({len(bib_entries)} entri)")
        bib_files = set()
        url_pollutions = []
        missing_file_bib = []
        inst_warn_bib = []
        mononym_warn = []
        edition_too_long_bib = []
        titlecase_conj_bib = []
        arabic_title_bib = []

        for e in bib_entries:
            ekey = e["_key"]
            etype = e["_type"]
            if "edition" in e and len(e["edition"]) > MENDELEY_MAX_EDITION_LEN:
                edition_too_long_bib.append((ekey, len(e["edition"]), e["edition"]))
            for fld in ("title", "journal", "booktitle"):
                fv = e.get(fld, "")
                if fv and re.search(r"(?<=[a-z,]\s)\b(?:Dan|Dengan|Di|Pada|Dari|Untuk|Dalam|Yang|Atau)\b(?=\s+[A-Z])", fv):
                    titlecase_conj_bib.append((ekey, fld, fv[:70]))
                if fv and re.search(r"[\u0600-\u06FF]", fv):
                    arabic_title_bib.append((ekey, fld, fv[:70]))
            if "url" in e and etype not in ("misc", "online"):
                url_pollutions.append((ekey, etype, e["url"]))
            fval = e.get("file", "")
            if not fval:
                if etype not in ("misc", "online"):
                    missing_file_bib.append((ekey, "Tanpa field file={}"))
            else:
                np = os.path.normcase(norm_path(fval))
                bib_files.add(np)
                if not os.path.exists(norm_path(fval)):
                    missing_file_bib.append((ekey, f"File tidak ditemukan: {fval}"))

            raw_author = e.get("author", "")
            is_double_braced = raw_author.startswith("{") and raw_author.endswith("}")
            if any(h in raw_author.lower() for h in INSTITUTION_HINTS) and not is_double_braced:
                inst_warn_bib.append((ekey, raw_author))
            if raw_author and "," in raw_author:
                parts = [x.strip() for x in raw_author.split(" and ")]
                for pt in parts:
                    halves = [h.strip() for h in pt.split(",")]
                    if len(halves) == 2 and halves[0] == halves[1] and not is_double_braced:
                        mononym_warn.append((ekey, pt))

        unindexed_bib = [fn for np, fn in sorted(disk_files.items(), key=lambda x: x[1]) if np not in bib_files]
        print(f"    - Galat sintaks kurung BibTeX : {len(bib_syntax_errors)} -> {bib_syntax_errors}")
        print(f"    - Polusi url= (non-misc)      : {len(url_pollutions)} -> {url_pollutions[:5]}")
        print(f"    - File={{}} hilang/putus        : {len(missing_file_bib)} -> {missing_file_bib[:5]}")
        print(f"    - Berkas fisik belum di-BIB   : {len(unindexed_bib)} -> {unindexed_bib[:5]}")
        print(f"    - Lembaga tanpa {{{{...}}}}       : {len(inst_warn_bib)} -> {inst_warn_bib}")
        print(f"    - Dugaan mononim terduplikasi : {len(mononym_warn)} -> {mononym_warn}")
        print(f"    - edition > {MENDELEY_MAX_EDITION_LEN} char (Mendeley): {len(edition_too_long_bib)} -> {edition_too_long_bib}")
        print(f"    - Konjungsi kapital TitleCase : {len(titlecase_conj_bib)} -> {titlecase_conj_bib[:5]}")
        print(f"    - Aksara Arab di judul/jurnal : {len(arabic_title_bib)} (cek shaping RTL/non-italic di Word) -> {arabic_title_bib[:5]}")

    if ris_path and bib_path:
        ris_ids = {e.get("ID") for e in ris_entries if e.get("ID")}
        bib_ids = {e["_key"] for e in bib_entries}
        print("\n[3] Paritas RIS vs BIB")
        print(f"    - Di RIS tetapi tidak di BIB: {sorted(ris_ids - bib_ids)}")
        print(f"    - Di BIB tetapi tidak di RIS: {sorted(bib_ids - ris_ids)}")

    sim_source = ris_entries if ris_entries else bib_entries
    if sim_source:
        n_pairs, t_pairs, p_pairs, ay_col = detect_similarity_risks(sim_source, is_ris=bool(ris_entries))
        print("\n[4] Deteksi Risiko Kemiripan & Potensi Halusinasi (Disambiguasi Wajib)")
        print(f"    - Varian nama mirip (cek ejaan) : {len(n_pairs)} -> {n_pairs}")
        print(f"    - Judul mirip/edisi ganda       : {len(t_pairs)} -> {t_pairs}")
        print(f"    - Penerbit mirip                : {len(p_pairs)} -> {p_pairs}")
        print(f"    - Penulis 1 + Tahun sama (a/b)  : {len(ay_col)} -> {ay_col}")

    if docx_path:
        try:
            from docx import Document
            from docx.oxml.ns import qn

            doc = Document(docx_path)
            all_lines = ["".join(t.text or "" for t in p._p.iter(qn("w:t"))).strip() for p in doc.paragraphs]

            mb_entries = []
            for sdt in doc.element.body.findall(qn("w:sdt")):
                tag = sdt.find(f".//{qn('w:tag')}")
                if tag is not None and tag.get(qn("w:val")) == "MENDELEY_BIBLIOGRAPHY":
                    content = sdt.find(qn("w:sdtContent"))
                    if content is not None:
                        for p in content.findall(qn("w:p")):
                            txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                            if txt:
                                mb_entries.append(txt)

            dp_idx = next((i for i, t in enumerate(all_lines) if t.upper() in ("DAFTAR PUSTAKA", "REFERENCES")), -1)
            if mb_entries:
                bib_source = "MENDELEY_BIBLIOGRAPHY SDT"
                bib_doc = mb_entries
                body_lines = all_lines[:dp_idx] if dp_idx >= 0 else all_lines
            elif dp_idx >= 0:
                bib_source = "Paragraf manual (DAFTAR PUSTAKA)"
                bib_doc = [t for t in all_lines[dp_idx + 1:] if t]
                body_lines = all_lines[:dp_idx]
            else:
                bib_source = "Tidak ditemukan"
                bib_doc = []
                body_lines = all_lines

            body_fold = ascii_fold("\n".join(body_lines))
            uncited = []
            url_pollution_docx = []

            for entry_txt in bib_doc:
                ym = re.search(r"\((t\.t\.|n\.d\.|\d{4}[a-z]?)\)", entry_txt)
                yr = ym.group(1) if ym else ""
                fam_raw = entry_txt[: ym.start()].split("&")[0].split(",")[0].strip().rstrip(".") if ym else entry_txt[:25]
                fam_fold = ascii_fold(fam_raw)
                if yr and fam_fold:
                    yr_fold = ascii_fold(yr)
                    matched = bool(re.search(rf"{re.escape(fam_fold)}[^\n]{{0,80}}\b{re.escape(yr_fold)}\b", body_fold))
                    if not matched and len(fam_fold.split()) >= 2:
                        parts = [w for w in fam_fold.split() if len(w) >= 3]
                        if parts:
                            matched = bool(re.search(rf"{re.escape(parts[0])}[^\n]{{0,80}}\b{re.escape(yr_fold)}\b", body_fold))
                    if not matched:
                        uncited.append(f"{fam_raw} ({yr})")

                for u in re.findall(r"https?://[^\s<>]+", entry_txt, re.I):
                    if not any(h in u.lower() for h in allowed_web_hosts):
                        url_pollution_docx.append((fam_raw, u))

            full_docx_text = "\n".join(body_lines + bib_doc)
            diacritic_chars = re.findall(r"[\u0100-\u024F\u1E00-\u1EFF\u02BF\u02BE]", full_docx_text)

            print(f"\n[5] Audit Naskah Word: {docx_path}")
            print(f"    - Sumber Daftar Pustaka     : {bib_source} (allowed_domains={list(allowed_web_hosts)})")
            print(f"    - Entri Daftar Pustaka DOCX : {len(bib_doc)}")
            print(f"    - Potensi tak tersitir      : {len(uncited)} -> {uncited}")
            print(f"    - Polusi URL di Dapus DOCX  : {len(url_pollution_docx)} -> {url_pollution_docx}")
            print(f"    - Diakritik Latin di DOCX   : {len(diacritic_chars)}")
        except Exception as exc:
            print(f"\n[5] Gagal mengaudit DOCX: {exc}")


def peek_sources(ref_dir, limit=10, filter_text=""):
    """Membaca teks halaman awal (header & SP), 2 halaman akhir (cek EP), serta ukuran biner riil."""
    try:
        import pymupdf
    except ImportError:
        pymupdf = None

    count = 0
    for fn in sorted(os.listdir(ref_dir)):
        if filter_text and filter_text.lower() not in fn.lower():
            continue
        if count >= limit:
            break
        full = os.path.join(ref_dir, fn)
        if not os.path.isfile(full):
            continue
        low = fn.lower()
        if low.endswith(".pdf") and pymupdf is not None:
            count += 1
            size_kb = os.path.getsize(full) / 1024.0
            print(f"\n=== [{count}] {fn} ({size_kb:.1f} KB) ===")
            if size_kb <= 0:
                print("  [ERROR] Berkas benar-benar 0 byte.")
                continue
            try:
                doc = pymupdf.open(full)
                n = len(doc)
                print(f"Pages={n}")
                page_indices = []
                for idx in [0, 1, n - 2, n - 1]:
                    if 0 <= idx < n and idx not in page_indices:
                        page_indices.append(idx)

                extracted_any = False
                in_ref_zone = False
                for idx in page_indices:
                    raw = doc[idx].get_text("text")
                    txt = re.sub(r"\s+", " ", raw).strip()
                    if not txt:
                        continue
                    extracted_any = True
                    lines = [ln.strip() for ln in raw.splitlines() if ln.strip()]
                    hdr = " | ".join(lines[:2])[:140] if lines else ""
                    ftr = " | ".join(lines[-2:])[:120] if lines else ""
                    flags = []
                    low_txt = txt.lower()
                    if idx == 0 and (len(txt) < 250 or any(h in low_txt for h in COVER_SHEET_HINTS)):
                        flags.append("SUSPECT_COVER_SHEET")
                    is_excluded_end = idx >= n - 2 and (len(txt) < 180 or any(h in low_txt for h in TRAILING_EXCLUSION_HINTS))
                    if is_excluded_end:
                        flags.append("EXCLUDE_END_PAGE")
                    if idx >= max(2, n - 2) and not is_excluded_end and (
                        in_ref_zone
                        or REFERENCES_HEADING_RE.search(raw)
                        or (len(re.findall(r"\(\d{4}\)", txt)) >= 3 and "doi.org/" in low_txt)
                    ):
                        in_ref_zone = True
                        flags.append("IN_REFERENCES_ZONE_BLACKLIST_METADATA")
                    if idx == 1 and re.search(r"\b\d{5,7}\b", hdr) and re.search(r"\(\d{4}\)", hdr):
                        flags.append("POSSIBLE_ARTICLE_NUMBER")
                    flag_str = f" [{' '.join(flags)}]" if flags else ""
                    print(f"  P{idx + 1}{flag_str} (len={len(txt)}): HDR={hdr!r}")
                    if ftr and ftr != hdr:
                        print(f"     FTR={ftr!r}")
                if not extracted_any:
                    print("  [Info] Teks kosong tetapi ukuran berkas > 0 KB (PDF pindaian/OCR dibutuhkan; BUKAN file korup 0 byte!).")
            except Exception as e:
                print(f"  ERROR PDF (ukuran={size_kb:.1f} KB — uji buka manual/render sebelum memvonis korup): {e}")


def cmd_dedup(ref_dir):
    """Deteksi duplikat biner SHA-256 dan duplikat judul dengan ekstensi sejenis."""
    by_hash = {}
    files = []
    for fn in sorted(os.listdir(ref_dir)):
        full = os.path.join(ref_dir, fn)
        if not os.path.isfile(full) or fn.startswith("~$") or fn.lower().endswith((".ris", ".bib") + BACKUP_EXTS):
            continue
        h = hashlib.sha256()
        with open(full, "rb") as fh:
            for chunk in iter(lambda: fh.read(65536), b""):
                h.update(chunk)
        digest = h.hexdigest()
        by_hash.setdefault(digest, []).append(fn)
        stem, ext = os.path.splitext(fn)
        files.append((fn, ascii_fold(re.sub(r"^\d{4}\s*-\s*", "", stem)), ext.lower(), os.path.getsize(full)))

    exact_dups = [v for v in by_hash.values() if len(v) > 1]
    same_ext_near = []
    diff_ext_allowed = []
    for i in range(len(files)):
        for j in range(i + 1, len(files)):
            f1, s1, e1, sz1 = files[i]
            f2, s2, e2, sz2 = files[j]
            if len(s1) < 4 or len(s2) < 4:
                continue
            r = SequenceMatcher(None, s1, s2).ratio()
            if r >= 0.85:
                if e1 == e2:
                    same_ext_near.append((f1, f2, f"sim={r:.2f}", f"{sz1/1024:.0f}KB vs {sz2/1024:.0f}KB"))
                else:
                    diff_ext_allowed.append((f1, f2, f"{e1} vs {e2}"))

    print(f"=== AUDIT DUPLIKASI REFERENSI: {ref_dir} ===")
    print(f"  Total berkas diperiksa             : {len(files)}")
    print(f"  Duplikat biner identik (SHA-256)   : {len(exact_dups)}")
    for grp in exact_dups:
        print(f"    [EXACT] {grp}")
    print(f"  Dugaan duplikat ekstensi SEJENIS   : {len(same_ext_near)}")
    for pair in same_ext_near:
        print(f"    [SAME-EXT] {pair}")
    print(f"  Ekstensi BERBEDA (diizinkan sah)   : {len(diff_ext_allowed)}")
    for pair in diff_ext_allowed:
        print(f"    [DIFF-EXT OK] {pair}")


def cmd_subset(ris_path, bib_path, keys_csv, out_prefix):
    want = {k.strip() for k in keys_csv.split(",") if k.strip()}
    if not want:
        print("ERROR: --keys kosong.", file=sys.stderr)
        sys.exit(2)
    print(f"=== EKSPOR SUBSET REFERENSI ({len(want)} kunci) ===")
    if ris_path:
        ris_entries = parse_ris(ris_path)
        kept = [e for e in ris_entries if e.get("ID") in want]
        missing = sorted(want - {e.get("ID") for e in kept})
        out_ris = out_prefix + ".ris"
        with open(out_ris, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n\n".join(e["_raw_block"] for e in kept) + "\n")
        print(f"  RIS -> {out_ris}: {len(kept)}/{len(want)} entri | tidak ditemukan={missing}")
    if bib_path:
        bib_entries, _ = parse_bib(bib_path)
        kept = [e for e in bib_entries if e["_key"] in want]
        missing = sorted(want - {e["_key"] for e in kept})
        out_bib = out_prefix + ".bib"
        with open(out_bib, "w", encoding="utf-8", newline="\n") as fh:
            fh.write("\n\n".join(e["_raw_entry"] for e in kept) + "\n")
        print(f"  BIB -> {out_bib}: {len(kept)}/{len(want)} entri | tidak ditemukan={missing}")


def cmd_check_doi(ris_path=None, bib_path=None):
    dois = []
    if ris_path:
        for e in parse_ris(ris_path):
            if e.get("DO"):
                dois.append((e.get("ID", "?"), e["DO"].strip(), e.get("TI", "")))
    elif bib_path:
        entries, _ = parse_bib(bib_path)
        for e in entries:
            if e.get("doi"):
                dois.append((e["_key"], e["doi"].strip(), e.get("title", "")))
    print(f"=== VERIFIKASI LIVE DOI CROSSREF ({len(dois)} entri) ===")
    for eid, doi, title in dois:
        clean_doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", doi, flags=re.I)
        url = "https://api.crossref.org/works/" + urllib.parse.quote(clean_doi, safe="")
        req = urllib.request.Request(url, headers={"User-Agent": "IndonesianArabicAcademicResearchKit/2.0"})
        try:
            with urllib.request.urlopen(req, timeout=12) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace")).get("message", {})
                cr_title = (data.get("title") or [""])[0]
                sim = SequenceMatcher(None, ascii_fold(title), ascii_fold(cr_title)).ratio()
                flag = "OK" if sim >= 0.7 else f"CEK_JUDUL (sim={sim:.2f})"
                print(f"  [{flag}] {eid} | DOI={clean_doi} | Crossref={cr_title[:75]!r}")
        except urllib.error.HTTPError as he:
            print(f"  [HTTP {he.code} SALAH_CETAK?] {eid} | DOI={clean_doi} | lokal={title[:60]!r}")
        except Exception as exc:
            print(f"  [ERR] {eid} | DOI={clean_doi} -> {exc}")


def cmd_rename(ref_dir, ris_path, pattern="{year} - {title}", apply=False):
    entries = parse_ris(ris_path)
    print(f"=== RENCANA PENAMAAN ULANG ({'APPLY' if apply else 'DRY-RUN'}) ===")
    for e in entries:
        l1s = e.get("L1") or []
        if not l1s:
            continue
        src = norm_path(l1s[0])
        if not os.path.isfile(src):
            print(f"  [SKIP] File tidak ada: {src}")
            continue
        ext = os.path.splitext(src)[1]
        year = e.get("PY", "nd")
        author = surname_of(e["AU"][0]) if e.get("AU") else "Anon"
        title = re.sub(r'[\\/:*?"<>|]+', "", e.get("TI", "Untitled")).strip()[:110]
        new_base = pattern.format(year=year, author=author, title=title).strip()
        dst = os.path.join(ref_dir, new_base + ext)
        if os.path.normcase(src) == os.path.normcase(dst):
            continue
        print(f"  {os.path.basename(src)}  ==>  {os.path.basename(dst)}")
        if apply and not os.path.exists(dst):
            os.rename(src, dst)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auditor & Utilitas .ris/.bib vs berkas fisik dan naskah .docx (v2.0)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("audit", help="Audit paritas, polusi URL, edition<=20, sintaks BibTeX, lembaga, & naskah")
    pa.add_argument("ref_dir", help="Direktori berisi berkas fisik referensi")
    pa.add_argument("--ris", help="Path berkas .ris")
    pa.add_argument("--bib", help="Path berkas .bib")
    pa.add_argument("--docx", help="Path berkas naskah .docx (opsional)")
    pa.add_argument("--allowed-domains", default="doi.org", help="Domain URL yang diizinkan di Dapus DOCX, dipisah koma")

    pp = sub.add_parser("peek", help="Intip header halaman awal, pengecualian akhir PDF, & ukuran biner riil")
    pp.add_argument("ref_dir", help="Direktori referensi")
    pp.add_argument("--limit", type=int, default=5)
    pp.add_argument("--filter", default="")

    pd = sub.add_parser("dedup", help="Cek duplikat SHA-256 & ekstensi sejenis (hormati ekstensi berbeda)")
    pd.add_argument("ref_dir")

    ps = sub.add_parser("subset", help="Ekspor subset khusus entri tersitir dari master .ris/.bib")
    ps.add_argument("--ris", default=None)
    ps.add_argument("--bib", default=None)
    ps.add_argument("--keys", required=True, help="Daftar ID/key dipisah koma")
    ps.add_argument("--out-prefix", required=True, help="Awalan path keluaran (tanpa ekstensi)")

    pc = sub.add_parser("check-doi", help="Verifikasi live DOI terhadap Crossref REST API")
    pc.add_argument("--ris", default=None)
    pc.add_argument("--bib", default=None)

    pr = sub.add_parser("rename", help="Penamaan ulang seragam berkas fisik berbasis RIS (default dry-run)")
    pr.add_argument("ref_dir")
    pr.add_argument("--ris", required=True)
    pr.add_argument("--pattern", default="{year} - {title}")
    pr.add_argument("--apply", action="store_true")

    args = ap.parse_args()
    if args.cmd == "audit":
        audit_all(
            args.ref_dir,
            args.ris,
            args.bib,
            args.docx,
            allowed_domains=[x.strip() for x in args.allowed_domains.split(",")],
        )
    elif args.cmd == "peek":
        peek_sources(args.ref_dir, args.limit, args.filter)
    elif args.cmd == "dedup":
        cmd_dedup(args.ref_dir)
    elif args.cmd == "subset":
        cmd_subset(args.ris, args.bib, args.keys, args.out_prefix)
    elif args.cmd == "check-doi":
        cmd_check_doi(args.ris, args.bib)
    elif args.cmd == "rename":
        cmd_rename(args.ref_dir, args.ris, pattern=args.pattern, apply=args.apply)
