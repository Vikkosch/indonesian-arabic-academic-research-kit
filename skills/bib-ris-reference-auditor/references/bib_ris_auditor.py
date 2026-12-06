"""
Auditor Komprehensif Berkas .ris, .bib, Berkas Fisik Lokal, & Naskah .docx

Fitur:
  1. Memeriksa paritas 1-to-1 antara berkas fisik (PDF/DOCX/TXT) di folder references
     dengan entri L1 (.ris) dan file (.bib).
  2. Mendeteksi polusi URL generik (UR di .ris / url= di .bib) di luar entri web (@misc/ELEC).
  3. Mendeteksi dugaan nama lembaga tanpa {{...}} di .bib atau berpotensi pecah di .ris.
  4. Membandingkan kesetaraan jumlah entri dan judul antara .ris dan .bib.
  5. Opsional (--docx): memeriksa sinkronisasi sitasi & daftar pustaka dengan tag SDT Mendeley.
  6. Mode 'peek <folder>': mengekstrak teks 3 halaman pertama PDF/DOCX guna verifikasi judul/tahun/DOI.

Penggunaan:
  python bib_ris_auditor.py audit "D:\\path\\references" --ris "ref.ris" --bib "ref.bib"
  python bib_ris_auditor.py audit "D:\\path\\references" --ris "ref.ris" --bib "ref.bib" --docx "naskah.docx"
  python bib_ris_auditor.py peek "D:\\path\\references" --limit 5
"""

import argparse
from difflib import SequenceMatcher
import os
import re
import sys
import unicodedata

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

REFERENCES_HEADING_RE = re.compile(
    r"(?:^|\n)\s*(?:\d+\.?\s*)?(?:references|bibliography|works cited|daftar pustaka|kepustakaan|المصادر والمراجع|المراجع)\b",
    re.I,
)


def ascii_fold(text):
    """Melipat huruf berdiakritik menjadi ASCII dasar khusus untuk deteksi kemiripan."""
    nfkd = unicodedata.normalize("NFKD", text or "")
    s = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[‘’'ʻʼ`ʿʾ\-]", "", s).lower().strip()


def orthographic_skeleton(name):
    """
    Menghasilkan kerangka ortografi untuk mendeteksi varian ejaan mirip
    seperti Mohammed/Mohammad/Muhammad/Muhamad atau Sugiyono/Sugiono/Sugino.
    Hanya dipakai untuk alarm deteksi, tidak pernah mengubah data asli.
    """
    s = re.sub(r"[^a-z]", "", ascii_fold(name))
    s = re.sub(r"(.)\1+", r"\1", s)
    s = s.replace("y", "i")
    s = re.sub(r"[aeiou]+", "a", s)
    return s


def surname_of(au_str):
    return (au_str or "").split(",")[0].strip()


def detect_similarity_risks(entries, is_ris=True):
    """Mendeteksi risiko halusinasi kemiripan nama penulis, judul, penerbit, dan tahun sama."""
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

    # 1. Varian ejaan nama antar entri (contoh: Sugiyono vs Sugino, Mohammed vs Muhammad)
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

    # 2. Kemiripan judul tinggi (edisi berbeda / kitab ganda)
    title_pairs = []
    for i in range(len(records)):
        for j in range(i + 1, len(records)):
            t1, t2 = ascii_fold(records[i]["title"]), ascii_fold(records[j]["title"])
            if len(t1) < 12 or len(t2) < 12:
                continue
            r = SequenceMatcher(None, t1, t2).ratio()
            if r >= 0.78:
                title_pairs.append((records[i]["id"], records[j]["id"], f"ratio={r:.2f}"))

    # 3. Kemiripan penerbit (tidak identik tetapi dekat)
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

    # 4. Tabrakan Penulis Pertama + Tahun Sama
    ay_map = {}
    for rec in records:
        if rec["first_sur"] and rec["year"]:
            ay_map.setdefault((ascii_fold(rec["first_sur"]), rec["year"]), []).append(rec["id"])
    same_author_year = [(f"{k[0]} ({k[1]})", ids) for k, ids in sorted(ay_map.items()) if len(ids) > 1]

    return name_pairs, title_pairs, pub_pairs, same_author_year


def parse_ris(path):
    entries = []
    cur = {}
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
            elif tag == "ER":
                if cur:
                    entries.append(cur)
                cur = {}
            elif cur is not None:
                if tag in ("AU", "UR", "L1"):
                    cur.setdefault(tag, []).append(val)
                else:
                    cur[tag] = val
    return entries


def parse_bib(path):
    with open(path, "r", encoding="utf-8-sig") as f:
        text = f.read()

    entries = []
    pattern = re.compile(r"@(\w+)\s*\{\s*([^,\s]+)\s*,", re.MULTILINE)
    starts = list(pattern.finditer(text))
    for i, m in enumerate(starts):
        etype = m.group(1).lower()
        key = m.group(2).strip()
        start_pos = m.end()
        end_pos = starts[i + 1].start() if i + 1 < len(starts) else len(text)
        block = text[start_pos:end_pos]
        fields = {"_type": etype, "_key": key, "_raw": block}
        for fm in re.finditer(r"^\s*([a-zA-Z0-9_]+)\s*=\s*\{(.*?)\}\s*,?\s*$", block, re.MULTILINE):
            fields[fm.group(1).lower()] = fm.group(2).strip()
        entries.append(fields)
    return entries


def norm_path(p):
    return os.path.normpath(p.strip().replace("/", os.sep))


def audit_all(ref_dir, ris_path=None, bib_path=None, docx_path=None):
    disk_files = {
        os.path.normcase(os.path.normpath(os.path.join(ref_dir, fn))): fn
        for fn in os.listdir(ref_dir)
        if os.path.isfile(os.path.join(ref_dir, fn))
        and not fn.lower().endswith((".ris", ".bib", ".tmp"))
        and not fn.startswith("~$")
    }
    print(f"=== AUDIT REFERENSI ===")
    print(f"Folder fisik : {ref_dir} ({len(disk_files)} berkas dokumen)")

    ris_entries = parse_ris(ris_path) if ris_path else []
    bib_entries = parse_bib(bib_path) if bib_path else []

    if ris_path:
        print(f"\n[1] Audit RIS: {ris_path} ({len(ris_entries)} entri)")
        ris_files = set()
        ur_pollutions = []
        missing_l1 = []
        inst_warn_ris = []
        missing_year_ris = []

        for e in ris_entries:
            eid = e.get("ID", f"line {e.get('_line')}")
            ty = e.get("TY", "?")
            if not e.get("PY"):
                missing_year_ris.append(eid)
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

        # Cek konsistensi rentang SP-EP vs jumlah halaman PDF & verifikasi DOI bukan dari zona Dapus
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

        print(f"    - Polusi UR (non-ELEC/GEN)  : {len(ur_pollutions)} -> {ur_pollutions[:5]}")
        print(f"    - L1 hilang / path putus    : {len(missing_l1)} -> {missing_l1[:5]}")
        print(f"    - Berkas fisik belum di-RIS  : {len(unindexed_ris)} -> {unindexed_ris[:5]}")
        print(f"    - Lembaga tanpa koma di RIS : {len(inst_warn_ris)} -> {inst_warn_ris}")
        print(f"    - Tahun (PY) kosong         : {len(missing_year_ris)} -> {missing_year_ris}")
        print(f"    - Selisih SP-EP vs jml PDF  : {len(page_mismatches)} -> {page_mismatches}")
        print(f"    - Audit DOI Front-Matter    : {len(doi_checks)} -> {doi_checks}")

    if bib_path:
        print(f"\n[2] Audit BibTeX: {bib_path} ({len(bib_entries)} entri)")
        bib_files = set()
        url_pollutions = []
        missing_file_bib = []
        inst_warn_bib = []
        mononym_warn = []

        for e in bib_entries:
            ekey = e["_key"]
            etype = e["_type"]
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
        print(f"    - Polusi url= (non-misc)    : {len(url_pollutions)} -> {url_pollutions[:5]}")
        print(f"    - File={{}} hilang/putus      : {len(missing_file_bib)} -> {missing_file_bib[:5]}")
        print(f"    - Berkas fisik belum di-BIB  : {len(unindexed_bib)} -> {unindexed_bib[:5]}")
        print(f"    - Lembaga tanpa {{{{...}}}}     : {len(inst_warn_bib)} -> {inst_warn_bib}")
        print(f"    - Dugaan mononim terduplikasi: {len(mononym_warn)} -> {mononym_warn}")

    if ris_path and bib_path:
        ris_ids = {e.get("ID") for e in ris_entries if e.get("ID")}
        bib_ids = {e["_key"] for e in bib_entries}
        print(f"\n[3] Paritas RIS vs BIB")
        print(f"    - Di RIS tetapi tidak di BIB: {sorted(ris_ids - bib_ids)}")
        print(f"    - Di BIB tetapi tidak di RIS: {sorted(bib_ids - ris_ids)}")

    sim_source = ris_entries if ris_entries else bib_entries
    if sim_source:
        n_pairs, t_pairs, p_pairs, ay_col = detect_similarity_risks(sim_source, is_ris=bool(ris_entries))
        print(f"\n[4] Deteksi Risiko Kemiripan & Potensi Halusinasi (Disambiguasi Wajib)")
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

            # Cek body-level <w:sdt> MENDELEY_BIBLIOGRAPHY terlebih dahulu (diabaikan oleh doc.paragraphs!)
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

            dp_idx = next((i for i, t in enumerate(all_lines) if t.upper() == "DAFTAR PUSTAKA"), -1)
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
            allowed_web_hosts = ("doi.org/", "aldiwan.net")

            for entry_txt in bib_doc:
                ym = re.search(r"\((t\.t\.|n\.d\.|\d{4}[a-z]?)\)", entry_txt)
                yr = ym.group(1) if ym else ""
                fam_raw = entry_txt[:ym.start()].split("&")[0].split(",")[0].strip().rstrip(".") if ym else entry_txt[:25]
                fam_fold = ascii_fold(fam_raw)
                if yr and fam_fold:
                    # Cocokkan marga + tahun pada teks isi (termasuk sitasi dalam <w:sdt>)
                    yr_fold = ascii_fold(yr)
                    matched = bool(re.search(rf"{re.escape(fam_fold)}[^\n]{{0,80}}\b{re.escape(yr_fold)}\b", body_fold))
                    if not matched and len(fam_fold.split()) >= 2:
                        # Fallback untuk nama lembaga / marga majemuk (mis. kata pertama + terakhir)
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
            print(f"    - Sumber Daftar Pustaka     : {bib_source}")
            print(f"    - Entri Daftar Pustaka DOCX : {len(bib_doc)}")
            print(f"    - Potensi tak tersitir      : {len(uncited)} -> {uncited}")
            print(f"    - Polusi URL di Dapus DOCX  : {len(url_pollution_docx)} -> {url_pollution_docx}")
            print(f"    - Diakritik Latin di DOCX   : {len(diacritic_chars)}")
        except Exception as exc:
            print(f"\n[5] Gagal mengaudit DOCX: {exc}")


def peek_sources(ref_dir, limit=10, filter_text=""):
    """Membaca teks halaman awal (header & SP) serta 2 halaman akhir (cek pengecualian EP)."""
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
            print(f"\n=== [{count}] {fn} ===")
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
                    print(f"  P{idx+1}{flag_str} (len={len(txt)}): HDR={hdr!r}")
                    if ftr and ftr != hdr:
                        print(f"     FTR={ftr!r}")
                if not extracted_any:
                    print("  [Info] Teks halaman awal/akhir kosong (kemungkinan PDF hasil pindaian gambar/OCR dibutuhkan).")
            except Exception as e:
                print(f"  ERROR PDF: {e}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auditor .ris/.bib vs berkas fisik dan naskah .docx")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("audit", help="Audit paritas, polusi URL, lembaga, halaman PDF, dan naskah")
    pa.add_argument("ref_dir", help="Direktori berisi berkas fisik referensi")
    pa.add_argument("--ris", help="Path berkas .ris")
    pa.add_argument("--bib", help="Path berkas .bib")
    pa.add_argument("--docx", help="Path berkas naskah .docx (opsional)")

    pp = sub.add_parser("peek", help="Intip header halaman awal dan pengecualian halaman akhir PDF")
    pp.add_argument("ref_dir", help="Direktori referensi")
    pp.add_argument("--limit", type=int, default=5, help="Jumlah maksimal file yang dibaca")
    pp.add_argument("--filter", default="", help="Filter nama berkas PDF (opsional)")

    args = ap.parse_args()
    if args.cmd == "audit":
        audit_all(args.ref_dir, args.ris, args.bib, args.docx)
    elif args.cmd == "peek":
        peek_sources(args.ref_dir, args.limit, args.filter)
