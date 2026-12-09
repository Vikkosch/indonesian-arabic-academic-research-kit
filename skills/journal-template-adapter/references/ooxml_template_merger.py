#!/usr/bin/env python3
"""
ooxml_template_merger.py - Utilitas Bedah OOXML untuk Adaptasi Template Jurnal Berbasis Shell:
  1. split_ltr_comma_inside_arabic_runs() : memisahkan koma Latin ', ' dari dalam run Arab <w:rtl/>
                                            agar urutan daftar kata Arab tidak terbalik saat patah baris.
  2. apply_glyph_fallback()               : mengalihkan HANYA run beraksara Arab atau diakritik Latin lanjutan
                                            ke font fallback (mis. Times New Roman) pada ukuran pt identik
                                            ketika template memakai font non-Arab (mis. Bell MT).
  3. sync_paragraph_mark_rpr()            : menyeragamkan <w:pPr><w:rPr> agar kursor akhir paragraf tidak
                                            melompat ke font/ukuran bawaan lama.
  4. patch_header_year_zip()              : memperbarui tahun pada word/header*.xml (termasuk teks tahun yang
                                            terpecah lintas <w:r>, mis. '202' + '4' -> '2026').
  5. copy_mendeley_webextensions()        : menyalin word/webextensions/* + mendaftarkan Content_Types & _rels/.rels.
  6. safe_save_docx()                     : simpan aman Windows dengan fallback nama bila berkas terkunci Word.

Penggunaan CLI:
  python ooxml_template_merger.py fix-runs "naskah.docx" --output "naskah_fixed.docx" --latin-font "Bell MT" --fallback-font "Times New Roman" --body-pt 12
  python ooxml_template_merger.py patch-year "naskah.docx" --old-year 2024 --new-year 2026 --output "naskah_2026.docx"
"""

import argparse
import copy
import os
import re
import sys
import zipfile

from lxml import etree
from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")
EXT_LATIN_RE = re.compile(r"[\u0100-\u024F\u1E00-\u1EFF\u02BF\u02BE]")
LRM_CHAR = "\u200E"
REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"


def _set_run_font_and_size(r_el, font_name, size_pt=None, rtl=None):
    rpr = r_el.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        r_el.insert(0, rpr)
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for attr in ("w:ascii", "w:hAnsi", "w:cs", "w:eastAsia"):
        rf.set(qn(attr), font_name)
    if size_pt is not None:
        half_pt = str(int(round(size_pt * 2)))
        for tag in ("w:sz", "w:szCs"):
            el = rpr.find(qn(tag))
            if el is None:
                el = OxmlElement(tag)
                rpr.append(el)
            el.set(qn("w:val"), half_pt)
    if rtl is True and rpr.find(qn("w:rtl")) is None:
        rpr.append(OxmlElement("w:rtl"))
    elif rtl is False:
        for old_rtl in list(rpr.findall(qn("w:rtl"))):
            rpr.remove(old_rtl)


def split_ltr_comma_inside_arabic_runs(paragraph_el):
    """
    Memecah run <w:r> yang memuat teks Arab diselingi koma Latin ', ' menjadi
    run Arab (<w:rtl/>) + run koma LTR terpisah agar urutan kata tidak terbalik di Word.
    Mengembalikan jumlah run yang dipecah.
    """
    splits = 0
    for r in list(paragraph_el.findall(qn("w:r"))):
        txt = "".join(t.text or "" for t in r.iter(qn("w:t")))
        if not (ARABIC_RE.search(txt) and ", " in txt):
            continue
        parts = re.split(r"(,\s+)", txt)
        if len(parts) <= 1:
            continue
        base_rpr = r.find(qn("w:rPr"))
        parent = r.getparent()
        idx = list(parent).index(r)
        new_runs = []
        for seg in parts:
            if not seg:
                continue
            nr = OxmlElement("w:r")
            nrpr = copy.deepcopy(base_rpr) if base_rpr is not None else OxmlElement("w:rPr")
            if seg.startswith(","):
                for old_rtl in list(nrpr.findall(qn("w:rtl"))):
                    nrpr.remove(old_rtl)
            elif ARABIC_RE.search(seg) and nrpr.find(qn("w:rtl")) is None:
                nrpr.append(OxmlElement("w:rtl"))
            nr.append(nrpr)
            nt = OxmlElement("w:t")
            if seg.startswith(" ") or seg.endswith(" "):
                nt.set(qn("xml:space"), "preserve")
            nt.text = seg
            nr.append(nt)
            new_runs.append(nr)
        parent.remove(r)
        for offset, nr in enumerate(new_runs):
            parent.insert(idx + offset, nr)
        splits += 1
    return splits


def sync_paragraph_mark_rpr(p_el, font_name, size_pt):
    """Menyeragamkan <w:pPr><w:rPr> pada paragraf agar tanda akhir paragraf cocok dengan font tubuh."""
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p_el.insert(0, ppr)
    rpr = ppr.find(qn("w:rPr"))
    if rpr is None:
        rpr = OxmlElement("w:rPr")
        ppr.append(rpr)
    rf = rpr.find(qn("w:rFonts"))
    if rf is None:
        rf = OxmlElement("w:rFonts")
        rpr.insert(0, rf)
    for attr in ("w:ascii", "w:hAnsi", "w:cs"):
        rf.set(qn(attr), font_name)
    half_pt = str(int(round(size_pt * 2)))
    for tag in ("w:sz", "w:szCs"):
        el = rpr.find(qn(tag))
        if el is None:
            el = OxmlElement(tag)
            rpr.append(el)
        el.set(qn("w:val"), half_pt)


def apply_glyph_fallback(doc, latin_font, fallback_font="Times New Roman", body_pt=None):
    """
    Memindai seluruh paragraf dan sel tabel:
      - Memisahkan koma LTR di dalam run Arab.
      - Menyetel run berkarakter Arab atau diakritik Latin lanjutan ke `fallback_font`
        pada ukuran identik (mempertahankan `latin_font` untuk teks Latin biasa).
      - Menyelaraskan paragraph mark <w:pPr><w:rPr>.
    """
    stats = {"comma_splits": 0, "fallback_runs": 0, "pmarks_synced": 0}

    def _process_p(p_el, target_pt):
        stats["comma_splits"] += split_ltr_comma_inside_arabic_runs(p_el)
        for r in p_el.iter(qn("w:r")):
            txt = "".join(t.text or "" for t in r.iter(qn("w:t")))
            if not txt:
                continue
            rpr = r.find(qn("w:rPr"))
            cur_pt = target_pt
            if cur_pt is None and rpr is not None:
                sz = rpr.find(qn("w:sz"))
                if sz is not None and sz.get(qn("w:val")):
                    cur_pt = int(sz.get(qn("w:val"))) / 2.0
            if ARABIC_RE.search(txt):
                _set_run_font_and_size(r, fallback_font, size_pt=cur_pt, rtl=True)
                stats["fallback_runs"] += 1
            elif EXT_LATIN_RE.search(txt):
                _set_run_font_and_size(r, fallback_font, size_pt=cur_pt, rtl=False)
                stats["fallback_runs"] += 1
        if target_pt is not None:
            sync_paragraph_mark_rpr(p_el, latin_font, target_pt)
            stats["pmarks_synced"] += 1

    for p in doc.paragraphs:
        _process_p(p._p, body_pt)
    for tbl in doc.tables:
        for row in tbl.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    _process_p(p._p, None)
    return stats


def patch_header_year_zip(docx_path, old_year, new_year, output_path):
    """
    Memperbarui tahun pada seluruh `word/header*.xml` dan `word/footer*.xml`,
    termasuk teks tahun yang terpecah lintas <w:r> (mis. '202' + '4' -> '2026').
    """
    if os.path.abspath(docx_path) == os.path.abspath(output_path):
        raise ValueError("output_path harus berbeda dari docx_path.")
    old_s, new_s = str(old_year), str(new_year)
    patched_files = []

    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if re.match(r"^word/(?:header|footer)\d*\.xml$", item.filename):
                root = etree.fromstring(data)
                changed = False
                for p in root.iter(qn("w:p")):
                    t_els = list(p.iter(qn("w:t")))
                    combined = "".join(t.text or "" for t in t_els)
                    if old_s in combined:
                        # Ganti pada run tunggal jika ada, atau satukan sementara bila terpecah lintas run
                        replaced_single = False
                        for t in t_els:
                            if t.text and old_s in t.text:
                                t.text = t.text.replace(old_s, new_s)
                                replaced_single = True
                                changed = True
                        if not replaced_single and t_els:
                            t_els[0].text = combined.replace(old_s, new_s)
                            t_els[0].set(qn("xml:space"), "preserve")
                            for extra_t in t_els[1:]:
                                extra_t.text = ""
                            changed = True
                if changed:
                    patched_files.append(item.filename)
                    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
            zout.writestr(item, data)

    print(f"=== PATCH TAHUN HEADER/FOOTER: {old_s} -> {new_s} ===")
    print(f"  Output         : {output_path}")
    print(f"  XML diperbarui : {patched_files}")
    return patched_files


def _ensure_ppr_child(p_el, tag_name):
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        ppr = OxmlElement("w:pPr")
        p_el.insert(0, ppr)
    el = ppr.find(qn(tag_name))
    if el is None:
        el = OxmlElement(tag_name)
        ppr.append(el)
    return el


def _is_arabic_dominant_text(txt):
    toks = [t for t in txt.split() if re.search(r"\w", t)]
    if not toks:
        return False
    ar = sum(1 for t in toks if ARABIC_RE.search(t))
    return ar / len(toks) > 0.5


def fix_bidi_and_layout(doc, fallback_font="Times New Roman", left_align_bib=False, add_lrm=True):
    """
    Perbaikan OOXML terpadu v2.1.0:
      1. BiDi inline Arab pada paragraf campuran Indonesia-Arab:
         - Mengeluarkan tanda kurung (), [], tanda petik ", dan koma tepi dari dalam run <w:rtl/>
           menjadi run LTR terpisah agar kurung/koma tidak terbalik di Word/PDF.
         - Menyisipkan LRM (U+200E) di batas run Arab -> tanda baca LTR (bila add_lrm=True).
         - Membersihkan spasi sebelum koma Arab (' ،' -> '،').
      2. Proteksi aksara Arab di Daftar Pustaka:
         - Menyetel <w:rtl/> + font Arab <w:cs> dan menghapus miring (<w:i/>) pada run Arab
           di zona Daftar Pustaka agar tidak pecah per huruf atau bertabrakan.
         - Opsional left_align_bib=True: mengganti perataan 'both' -> 'left' di Daftar Pustaka.
      3. Anti-Orphan & Anti-Split:
         - Menyuntikkan <w:keepNext/> pada Heading, label 'Bait N'/'Data N', dan blok Arab sebelum 'Terjemahan:'.
         - Menyuntikkan <w:cantSplit/> & <w:keepNext/> pada tabel Bagan 1-kolom (>= 3 baris).
    """
    stats = {
        "bidi_punct_splits": 0,
        "lrm_inserted": 0,
        "arabic_comma_space_fixed": 0,
        "bib_arabic_fixed": 0,
        "bib_left_aligned": 0,
        "keepnext_added": 0,
        "diagram_tables_locked": 0,
    }
    in_bib = False
    paras = list(doc.element.body.iter(qn("w:p")))

    for idx, p_el in enumerate(paras):
        ptxt = "".join(t.text or "" for t in p_el.iter(qn("w:t"))).strip()
        if not ptxt:
            continue

        if re.match(r"^(?:daftar pustaka|daftar rujukan|references|bibliography)\s*$", ptxt, re.I):
            in_bib = True

        # 3a. Anti-orphan Heading & pasangan Bait/Data -> Arab -> Terjemahan:
        ppr = p_el.find(qn("w:pPr"))
        pstyle = ""
        if ppr is not None and ppr.find(qn("w:pStyle")) is not None:
            pstyle = (ppr.find(qn("w:pStyle")).get(qn("w:val")) or "").lower()
        nxt_txt = "".join(t.text or "" for t in paras[idx + 1].iter(qn("w:t"))).strip() if idx + 1 < len(paras) else ""
        needs_kn = (
            "heading" in pstyle
            or bool(re.match(r"^(?:Bait|Data|Larik|Kutipan)\s+\d+", ptxt))
            or (_is_arabic_dominant_text(ptxt) and nxt_txt.startswith("Terjemahan:"))
        )
        if needs_kn and (ppr is None or ppr.find(qn("w:keepNext")) is None):
            _ensure_ppr_child(p_el, "w:keepNext")
            stats["keepnext_added"] += 1

        # 2. Zona Daftar Pustaka: proteksi shaping Arab + opsional rata kiri
        if in_bib and not re.match(r"^(?:daftar pustaka|daftar rujukan|references|bibliography)\s*$", ptxt, re.I):
            if left_align_bib:
                jc = _ensure_ppr_child(p_el, "w:jc")
                if jc.get(qn("w:val")) != "left":
                    jc.set(qn("w:val"), "left")
                    stats["bib_left_aligned"] += 1
            if ARABIC_RE.search(ptxt):
                for r in p_el.iter(qn("w:r")):
                    rt = "".join(t.text or "" for t in r.iter(qn("w:t")))
                    if not ARABIC_RE.search(rt):
                        continue
                    _set_run_font_and_size(r, fallback_font, size_pt=None, rtl=True)
                    rpr = r.find(qn("w:rPr"))
                    if rpr is not None:
                        for it in list(rpr.findall(qn("w:i"))) + list(rpr.findall(qn("w:iCs"))):
                            rpr.remove(it)
                    stats["bib_arabic_fixed"] += 1

        # 1a. Bersihkan spasi sebelum koma Arab (' ،' -> '،')
        for t in p_el.iter(qn("w:t")):
            if t.text and re.search(r"\S\s+\u060C", t.text):
                new_t, n = re.subn(r"(\S)\s+\u060C", r"\1" + "\u060C", t.text)
                t.text = new_t
                stats["arabic_comma_space_fixed"] += n

        # 1b. BiDi inline pada paragraf Indonesia-Arab (bukan blok Arab penuh)
        if ARABIC_RE.search(ptxt) and not _is_arabic_dominant_text(ptxt):
            stats["bidi_punct_splits"] += split_ltr_comma_inside_arabic_runs(p_el)
            # Pisahkan tanda kurung ()[] dan tanda petik " keluar dari run Arab
            for r in list(p_el.findall(qn("w:r"))):
                rt = "".join(t.text or "" for t in r.iter(qn("w:t")))
                if not (ARABIC_RE.search(rt) and re.search(r'[()\[\]"]', rt)):
                    continue
                parts = re.split(r'([()\[\]"]+)', rt)
                if len(parts) <= 1:
                    continue
                base_rpr = r.find(qn("w:rPr"))
                parent = r.getparent()
                pos = list(parent).index(r)
                new_runs = []
                for seg in parts:
                    if not seg:
                        continue
                    nr = OxmlElement("w:r")
                    nrpr = copy.deepcopy(base_rpr) if base_rpr is not None else OxmlElement("w:rPr")
                    if re.fullmatch(r'[()\[\]"]+', seg):
                        for old_rtl in list(nrpr.findall(qn("w:rtl"))):
                            nrpr.remove(old_rtl)
                    elif ARABIC_RE.search(seg) and nrpr.find(qn("w:rtl")) is None:
                        nrpr.append(OxmlElement("w:rtl"))
                    nr.append(nrpr)
                    nt = OxmlElement("w:t")
                    if seg.startswith(" ") or seg.endswith(" "):
                        nt.set(qn("xml:space"), "preserve")
                    nt.text = seg
                    nr.append(nt)
                    new_runs.append(nr)
                parent.remove(r)
                for off, nr in enumerate(new_runs):
                    parent.insert(pos + off, nr)
                stats["bidi_punct_splits"] += 1

            # Sisipkan LRM (U+200E) pada awal run LTR yang langsung mengikuti run Arab dan dimulai tanda baca LTR
            if add_lrm:
                runs = list(p_el.findall(qn("w:r")))
                for ri in range(len(runs) - 1):
                    cur_txt = "".join(t.text or "" for t in runs[ri].iter(qn("w:t")))
                    nxt_t_els = list(runs[ri + 1].findall(qn("w:t")))
                    if not (ARABIC_RE.search(cur_txt) and nxt_t_els):
                        continue
                    nt0 = nxt_t_els[0]
                    ntxt = nt0.text or ""
                    if ntxt and not ntxt.startswith(LRM_CHAR) and re.match(r'^[)\]",;:.]', ntxt):
                        nt0.text = LRM_CHAR + ntxt
                        nt0.set(qn("xml:space"), "preserve")
                        stats["lrm_inserted"] += 1

    # 3b. Kunci tabel Bagan 1-kolom (>= 3 baris) agar tidak terbelah lintas halaman
    for tbl in doc.tables:
        trs = tbl._tbl.findall(qn("w:tr"))
        if len(trs) >= 3 and all(len(tr.findall(qn("w:tc"))) == 1 for tr in trs):
            locked = False
            for r_idx, tr in enumerate(trs):
                trpr = tr.find(qn("w:trPr"))
                if trpr is None:
                    trpr = OxmlElement("w:trPr")
                    tr.insert(0, trpr)
                if trpr.find(qn("w:cantSplit")) is None:
                    trpr.append(OxmlElement("w:cantSplit"))
                    locked = True
                if r_idx < len(trs) - 1:
                    for pp in tr.findall(".//" + qn("w:p")):
                        ppr = pp.find(qn("w:pPr"))
                        if ppr is None or ppr.find(qn("w:keepNext")) is None:
                            _ensure_ppr_child(pp, "w:keepNext")
                            locked = True
            if locked:
                stats["diagram_tables_locked"] += 1

    return stats


def safe_save_docx(doc, primary_path):
    """Menyimpan .docx dengan fallback otomatis bila berkas terkunci di Microsoft Word Windows."""
    try:
        doc.save(primary_path)
        return primary_path
    except PermissionError:
        stem, ext = os.path.splitext(primary_path)
        fallback = f"{stem}_v2{ext}"
        doc.save(fallback)
        print(f"PERINGATAN: {primary_path} terkunci di Word; disimpan ke {fallback}", file=sys.stderr)
        return fallback


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Helper OOXML adaptasi template jurnal (glyph fallback, koma Arab, header year)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pf = sub.add_parser("fix-runs", help="Terapkan pemisahan koma LTR-Arab, fallback glif, & sync paragraph mark")
    pf.add_argument("docx_path")
    pf.add_argument("--output", required=True)
    pf.add_argument("--latin-font", required=True)
    pf.add_argument("--fallback-font", default="Times New Roman")
    pf.add_argument("--body-pt", type=float, default=None)

    py = sub.add_parser("patch-year", help="Perbarui tahun pada header/footer XML termasuk run terpecah")
    py.add_argument("docx_path")
    py.add_argument("--old-year", required=True)
    py.add_argument("--new-year", required=True)
    py.add_argument("--output", required=True)

    pl = sub.add_parser("fix-layout", help="Perbaiki BiDi inline Arab (LRM/kurung), proteksi Arab Dapus, anti-orphan/Bagan")
    pl.add_argument("docx_path")
    pl.add_argument("--output", required=True)
    pl.add_argument("--fallback-font", default="Times New Roman")
    pl.add_argument("--left-align-bib", action="store_true", help="Ubah perataan Daftar Pustaka menjadi rata kiri (left)")
    pl.add_argument("--no-lrm", action="store_true", help="Jangan sisipkan LRM (U+200E) di batas Arab-tanda baca LTR")

    args = ap.parse_args()
    if args.cmd == "fix-runs":
        d = Document(args.docx_path)
        st = apply_glyph_fallback(d, args.latin_font, fallback_font=args.fallback_font, body_pt=args.body_pt)
        saved = safe_save_docx(d, args.output)
        print(f"=== FIX RUNS SELESAI -> {saved} === {st}")
    elif args.cmd == "patch-year":
        patch_header_year_zip(args.docx_path, args.old_year, args.new_year, args.output)
    elif args.cmd == "fix-layout":
        d = Document(args.docx_path)
        st = fix_bidi_and_layout(
            d,
            fallback_font=args.fallback_font,
            left_align_bib=args.left_align_bib,
            add_lrm=not args.no_lrm,
        )
        saved = safe_save_docx(d, args.output)
        print(f"=== FIX LAYOUT & BIDI SELESAI -> {saved} === {st}")
