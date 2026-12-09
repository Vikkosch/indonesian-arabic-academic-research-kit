"""
Utilitas Bedah Mikro XML .docx, Audit Higiene & Prosa Akademik,
Kendali Panjang Naskah (jatah kata per bagian), Pemeriksaan Konsistensi Lintas Bagian,
Inspeksi & Sanitasi Metadata Luar (.docx), serta Pengukuran Halaman/Kata Word COM.

Dependensi:
  pip install python-docx lxml
  Modul pendamping (satu folder): manuscript_sections.py, id_prose_metrics.py

Penggunaan CLI:
  python docx-builder-and-word-audit.py audit "naskah.docx"
  python docx-builder-and-word-audit.py audit "naskah.docx" --pages --config audit-config.json
  python docx-builder-and-word-audit.py wordcount "naskah.docx" --target 5000 --scope body
  python docx-builder-and-word-audit.py wordcount "naskah.docx" --target 6000 --scope abstract+body --min 3000 --max 8000 --word-com
  python docx-builder-and-word-audit.py consistency "naskah.docx"
  python docx-builder-and-word-audit.py prose "naskah.docx" --per-section
  python docx-builder-and-word-audit.py check-meta "naskah.docx"
  python docx-builder-and-word-audit.py clean-meta "naskah.docx" --output "clean.docx" --author "Nama Penulis"
  python docx-builder-and-word-audit.py clean-meta "naskah.docx" --output "blind.docx" --anonymous

Catatan kejujuran:
  * Semua pemeriksaan berbasis pola (regex/heuristik). Temuan adalah bahan tinjauan
    manusia, bukan vonis otomatis.
  * Hitungan kata skrip ini berbasis spasi pada body dokumen (tanpa catatan kaki, header,
    footer, dan kotak teks). Angka resmi yang dipakai jurnal sebaiknya dicocokkan dengan
    hitungan Microsoft Word (opsi --word-com atau --pages).
"""

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import unicodedata
import zipfile

from lxml import etree
from docx import Document
from docx.oxml.ns import qn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manuscript_sections import (  # noqa: E402
    ARABIC_CHAR_RE,
    BODY_SECTIONS,
    SECTION_LABELS,
    SECTION_ORDER,
    body_sections_for_genre,
    count_words,
    detect_genre,
    full_text,
    is_arabic_dominant,
    section_labels_for_genre,
    split_sections,
    split_sentences,
)

DIAC_RE = re.compile(r"[ḥṣṭḍẓāīūʿʾḤṢṬḌẒĀĪŪáíúéóàèìòùâêîôûñÑ]")
# Tanda khas AI pada prosa Indonesia: guillemet, em-dash, dan tanda hubung ganda.
# En-dash dihitung terpisah (lihat count_en_dash) karena rentang angka "190–250" sah.
AI_SYMBOL_RE = re.compile(r"([«»]|\u2014|--)")
EN_DASH_RANGE_RE = re.compile(r"\d\s?\u2013\s?\d")
# Catatan BiDi: U+200E (LRM) sengaja TIDAK dihapus karena berfungsi mengisolasi tanda baca
# LTR di batas kutipan Arab inline. Hanya karakter sampah tersembunyi yang dibersihkan.
HIDDEN_UNICODE_RE = re.compile(r"[\u200B\u2060\uFEFF\u00AD]")
LRM_CHAR = "\u200E"
URL_OR_DOI_RE = re.compile(r"(?:https?://\S+|doi\.org/\S+|\b10\.\d{4,9}/[^\s,;)]+)", re.I)
BIB_TITLECASE_CONJ_RE = re.compile(
    r"(?<=[a-z,]\s)\b(Dan|Dengan|Di|Pada|Dari|Untuk|Dalam|Yang|Atau)\b(?=\s+[A-Z])"
)
MIXED_MONONYM_RE = re.compile(r"^[A-Z][a-z]+,\s+[A-Z][a-z]+,\s+[A-Z][a-z]+,?\s+&")
SUSPECT_GENERATOR_RE = re.compile(
    r"(python-docx|pandoc|libreoffice|openoffice|chatgpt|openai|claude|gemini|antigravity|calibre|latex)", re.I
)
CITATION_PAREN_RE = re.compile(r"\([^()]*?\b(?:1[5-9]|20)\d{2}[a-z]?\b[^()]*\)")
CITATION_KEY_RE = re.compile(
    r"\b([A-Z][A-Za-z'\-]+)(?:\s+(?:et al\.|dkk\.)|\s+(?:&|dan|and)\s+[A-Z][A-Za-z'\-]+)?,?\s+\(?((?:1[5-9]|20)\d{2})[a-z]?\b"
)
CITATION_STOP_WORDS = {
    "Tahun", "Pada", "Dalam", "Sejak", "Hingga", "Sampai", "Bulan", "Januari", "Februari", "Maret",
    "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember",
    "Undang", "Abad", "Edisi", "Volume", "Vol", "No", "Nomor", "In", "The", "Tabel", "Gambar",
}

CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC_NS = "http://purl.org/dc/elements/1.1/"
DCTERMS_NS = "http://purl.org/dc/terms/"
EP_NS = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"

# Konfigurasi bawaan yang generik. Pola khusus proyek (kode internal, domain polusi URL,
# nama platform) dapat ditambahkan lewat --config berkas.json (lihat audit-config.example.json).
DEFAULT_CONFIG = {
    "internal_code_patterns": [r"D\d+", r"KD\d*", r"KM\d*", r"KT\d*"],
    "url_pollution_domains": ["archive.org"],
    "non_italic_names": ["TikTok", "YouTube", "Instagram", "Facebook", "WhatsApp", "Google Scholar"],
    "allowed_bold_label_regex": r"^(Data|Bait|Larik|Kutipan|Korpus|Teks|Contoh|Informan|Partisipan|Responden|Tabel|Gambar)\s*[\dA-Z]",
    "section_aliases": {},
    "word_budget_shares": {"pendahuluan": 18, "metode": 13, "hasil_pembahasan": 62, "kesimpulan": 7},
    "section_tolerance_pct": 10,
    "abstract_words": [190, 250],
    "redundancy_threshold": 0.6,
    "forbid_page_in_theory_citations": False,
    "forbid_paragraph_location_markers": False,
}


def load_config(path=None):
    """Memuat konfigurasi bawaan lalu menimpanya dengan isi berkas JSON pengguna (bila ada)."""
    cfg = json.loads(json.dumps(DEFAULT_CONFIG))
    if path:
        with open(path, encoding="utf-8") as fh:
            user = json.load(fh)
        for k, v in user.items():
            if k.startswith("_"):
                continue
            cfg[k] = v
    return cfg


def replace_in_direct_runs(paragraph, old, new):
    """
    Mengganti teks secara aman hanya pada <w:r> anak langsung paragraf,
    sehingga seluruh <w:sdt> Mendeley Cite v3 tetap utuh 100%.
    """
    for r in paragraph.runs:
        if old in r.text:
            r.text = r.text.replace(old, new)
            return True
    runs = list(paragraph.runs)
    for i in range(len(runs)):
        acc = ""
        for j in range(i, min(i + 6, len(runs))):
            if j > i and runs[j - 1]._r.getnext() is not runs[j]._r:
                break
            acc += runs[j].text
            if old in acc:
                runs[i].text = acc.replace(old, new, 1)
                for k in range(i + 1, j + 1):
                    runs[k].text = ""
                return True
    return False


def fix_suppress_author_prefix(paragraph, year_text, author_full_name, expected_prefix):
    """
    Memastikan SDT suppress-author (mis. '(1962)') memiliki properties.mode='suppress-author'
    dan nama lengkap penulis berada di run teks biasa tepat sebelum SDT agar aman saat Refresh.
    """
    fixed = 0
    for sdt in paragraph._p.findall(qn("w:sdt")):
        txt = full_text(sdt).strip()
        if txt == year_text:
            sdtPr = sdt.find(qn("w:sdtPr"))
            if sdtPr is not None:
                tg = sdtPr.find(qn("w:tag"))
                if tg is not None and (tg.get(qn("w:val")) or "").startswith("MENDELEY_CITATION_v3_"):
                    b64 = tg.get(qn("w:val"))[len("MENDELEY_CITATION_v3_"):]
                    b64 += "=" * (-len(b64) % 4)
                    pl = json.loads(base64.b64decode(b64).decode("utf-8"))
                    pl.setdefault("properties", {})["mode"] = "suppress-author"
                    raw = json.dumps(pl, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
                    tg.set(qn("w:val"), "MENDELEY_CITATION_v3_" + base64.b64encode(raw).decode("ascii"))
            prev = sdt.getprevious()
            if prev is not None and prev.tag == qn("w:r"):
                t_els = list(prev.findall(qn("w:t")))
                if t_els and author_full_name.split()[-1] not in (t_els[-1].text or ""):
                    cur_t = t_els[-1].text or ""
                    if cur_t.rstrip().endswith(expected_prefix.rstrip()):
                        t_els[-1].text = cur_t.rstrip() + f" {author_full_name} "
                        t_els[-1].set(qn("xml:space"), "preserve")
                        fixed += 1
    return fixed


def read_docx_metadata(docx_path):
    """Membaca metadata eksternal docProps, customXml, comments, dan karakter tersembunyi."""
    info = {
        "creator": "",
        "lastModifiedBy": "",
        "title": "",
        "subject": "",
        "description": "",
        "keywords": "",
        "application": "",
        "company": "",
        "template": "",
        "has_custom_props": False,
        "has_comments": False,
        "custom_xml_files": [],
        "hidden_unicode_count": 0,
        "suspect_flags": [],
    }
    with zipfile.ZipFile(docx_path, "r") as z:
        names = z.namelist()
        info["has_custom_props"] = "docProps/custom.xml" in names
        info["has_comments"] = "word/comments.xml" in names
        info["custom_xml_files"] = [n for n in names if n.startswith("customXml/") and n.endswith(".xml")]

        if "docProps/core.xml" in names:
            root = etree.fromstring(z.read("docProps/core.xml"))
            tag_map = {
                "creator": f"{{{DC_NS}}}creator",
                "lastModifiedBy": f"{{{CP_NS}}}lastModifiedBy",
                "title": f"{{{DC_NS}}}title",
                "subject": f"{{{DC_NS}}}subject",
                "description": f"{{{DC_NS}}}description",
                "keywords": f"{{{CP_NS}}}keywords",
            }
            for k, qtag in tag_map.items():
                el = root.find(qtag)
                if el is not None and el.text:
                    info[k] = el.text.strip()

        if "docProps/app.xml" in names:
            root = etree.fromstring(z.read("docProps/app.xml"))
            for k, tag_name in [("application", "Application"), ("company", "Company"), ("template", "Template")]:
                el = root.find(f"{{{EP_NS}}}{tag_name}")
                if el is not None and el.text:
                    info[k] = el.text.strip()

        if "word/document.xml" in names:
            doc_root = etree.fromstring(z.read("word/document.xml"))
            all_t = "".join(t.text or "" for t in doc_root.iter(qn("w:t")))
            info["hidden_unicode_count"] = len(HIDDEN_UNICODE_RE.findall(all_t))

    for field in ("creator", "lastModifiedBy", "application", "description", "keywords", "company"):
        val = info[field]
        if val and SUSPECT_GENERATOR_RE.search(val):
            info["suspect_flags"].append(f"{field}={val!r}")
    if info["has_custom_props"]:
        info["suspect_flags"].append("docProps/custom.xml present")
    if info["has_comments"]:
        info["suspect_flags"].append("word/comments.xml present")
    if info["hidden_unicode_count"] > 0:
        info["suspect_flags"].append(f"hidden_unicode={info['hidden_unicode_count']}")
    return info


def check_metadata_cli(docx_path):
    """Menampilkan laporan audit metadata eksternal secara read-only."""
    info = read_docx_metadata(docx_path)
    print(f"=== AUDIT METADATA LUAR: {docx_path} ===")
    print(f"  docProps/core.xml : creator={info['creator']!r} | lastModifiedBy={info['lastModifiedBy']!r} | title={info['title']!r}")
    print(f"                      subject={info['subject']!r} | description={info['description']!r} | keywords={info['keywords']!r}")
    print(f"  docProps/app.xml  : Application={info['application']!r} | Company={info['company']!r} | Template={info['template']!r}")
    print(f"  Properti/Komentar : custom.xml={info['has_custom_props']} | comments.xml={info['has_comments']} | HiddenUnicode={info['hidden_unicode_count']}")
    print(f"  Mendeley/OfficeJS : customXml={info['custom_xml_files']} (WAJIB DILINDUNGI)")
    print(f"  Temuan Jejak Luar : {len(info['suspect_flags'])} -> {info['suspect_flags']}")


def clean_docx_metadata(docx_path, output_path, author="", anonymous=False, strip_hidden_unicode=True):
    """
    Membersihkan jejak metadata pembangkit eksternal (python-docx, alat pihak ketiga,
    properti kustom, dan karakter Unicode tak kasatmata) ke berkas keluaran baru
    sambil MELINDUNGI 100% customXml/ dan <w:sdt> Mendeley Cite v3.
    """
    if os.path.abspath(docx_path) == os.path.abspath(output_path):
        raise ValueError("output_path harus berbeda dari docx_path agar berkas asli tetap aman.")

    target_author = "" if anonymous else author
    cleaned_unicode = 0

    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(output_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            name = item.filename
            data = zin.read(name)

            if name == "docProps/core.xml":
                root = etree.fromstring(data)

                def _set_or_clear(qtag, val):
                    el = root.find(qtag)
                    if val:
                        if el is None:
                            el = etree.SubElement(root, qtag)
                        el.text = val
                    elif el is not None:
                        el.text = ""

                _set_or_clear(f"{{{DC_NS}}}creator", target_author)
                _set_or_clear(f"{{{CP_NS}}}lastModifiedBy", target_author)
                _set_or_clear(f"{{{DC_NS}}}description", "")
                _set_or_clear(f"{{{CP_NS}}}keywords", "")
                _set_or_clear(f"{{{DC_NS}}}subject", "")
                if anonymous:
                    _set_or_clear(f"{{{DC_NS}}}title", "")
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")

            elif name == "docProps/app.xml":
                root = etree.fromstring(data)
                app_el = root.find(f"{{{EP_NS}}}Application")
                if app_el is not None:
                    app_el.text = "Microsoft Office Word"
                comp_el = root.find(f"{{{EP_NS}}}Company")
                if comp_el is not None:
                    comp_el.text = ""
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")

            elif name == "word/document.xml" and strip_hidden_unicode:
                root = etree.fromstring(data)
                changed = False
                for t in root.iter(qn("w:t")):
                    if t.text and HIDDEN_UNICODE_RE.search(t.text):
                        found = HIDDEN_UNICODE_RE.findall(t.text)
                        cleaned_unicode += len(found)
                        t.text = HIDDEN_UNICODE_RE.sub("", t.text)
                        changed = True
                if changed:
                    data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")

            zout.writestr(item, data)

    print("=== SANITASI METADATA SELESAI ===")
    print(f"  Input          : {docx_path}")
    print(f"  Output         : {output_path}")
    print(f"  Mode           : {'ANONYMOUS (Double-Blind)' if anonymous else f'AUTHOR={target_author!r}'}")
    print(f"  HiddenUnicode  : {cleaned_unicode} karakter dibersihkan")
    print("  Proteksi       : customXml/ dan seluruh <w:sdt> Mendeley Cite dipertahankan utuh.")


# ---------------------------------------------------------------------------
# Helper run-level (bold/italic) yang membaca XML langsung agar <w:sdt> ikut terbaca.
# ---------------------------------------------------------------------------

def _run_text(r):
    return "".join(t.text or "" for t in r.iter(qn("w:t")))


def _run_flag(r, tag):
    rpr = r.find(qn("w:rPr"))
    if rpr is None:
        return False
    el = rpr.find(qn(tag))
    return el is not None and el.get(qn("w:val")) not in ("0", "false")


def unstructured_bold_runs(p_el, label_rx):
    """
    Mengembalikan daftar teks run tebal yang TIDAK terstruktur di paragraf narasi.
    Run tebal di awal paragraf dianggap label sah bila cocok dengan label_rx
    (mis. 'Data 3', 'Bait 12') atau berupa label pendek (<= 6 kata) yang diakhiri ':' / '.'.
    """
    runs = [r for r in p_el.iter(qn("w:r")) if _run_text(r).strip()]
    flagged = []
    leading = True
    lead_text = ""
    for r in runs:
        txt = _run_text(r)
        bold = _run_flag(r, "w:b")
        if leading and bold:
            lead_text += txt
            continue
        if leading:
            leading = False
            lt = lead_text.strip()
            if lt and not (label_rx.search(lt) or (len(lt.split()) <= 6 and lt.endswith((":", ".")))):
                flagged.append(lt)
        if bold:
            flagged.append(txt.strip())
    if leading and lead_text.strip():
        # Seluruh paragraf panjang tebal: tetap ditandai.
        flagged.append(lead_text.strip()[:60])
    return flagged


def count_en_dash(text):
    """Mengembalikan (en-dash non-rentang, en-dash rentang angka)."""
    total = text.count("\u2013")
    ranges = len(EN_DASH_RANGE_RE.findall(text))
    return total - ranges, ranges


def section_text(blocks, include_tables=True, skip_arabic=False):
    parts = []
    for b in blocks:
        if b["kind"] == "table" and not include_tables:
            continue
        if skip_arabic and is_arabic_dominant(b["text"]):
            continue
        parts.append(b["text"])
    return "\n".join(parts)


def run_word_com(docx_path, section_headings=None, export_png_dir=None):
    """Membuka dokumen read-only di Microsoft Word (Windows), membaca statistik resmi,
    memetakan halaman tiap heading, dan opsional mengekspor PDF -> PNG pratinjau."""
    if os.name != "nt":
        return {"error": "Word COM hanya tersedia di Windows."}
    abs_docx = os.path.abspath(docx_path).replace("'", "''")
    extra_ps = ""
    if section_headings:
        for htxt in section_headings[:8]:
            esc = htxt.replace("'", "''")[:60]
            extra_ps += (
                f"$r=$d.Content; if($r.Find.Execute('{esc}')){{ "
                f"Write-Output ('SecPage[{esc}]=' + $r.Information(3)) }}; "
            )
    pdf_out = ""
    if export_png_dir:
        os.makedirs(export_png_dir, exist_ok=True)
        pdf_out = os.path.abspath(os.path.join(export_png_dir, "_word_preview.pdf")).replace("'", "''")
        extra_ps += f"$d.ExportAsFixedFormat('{pdf_out}', 17); "

    ps_cmd = (
        "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
        f"try {{ $d = $w.Documents.Open('{abs_docx}', $false, $true); "
        "Write-Output ('WordPages=' + $d.ComputeStatistics(2)); "
        "Write-Output ('WordWords=' + $d.ComputeStatistics(0)); "
        "Write-Output ('WordWordsWithNotes=' + $d.ComputeStatistics(0, $true)); "
        "Write-Output ('WordContentControls=' + $d.ContentControls.Count); "
        + extra_ps
        + "$d.Close($false) } finally { $w.Quit() }"
    )
    res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
    out = {}
    for ln in res.stdout.splitlines():
        if "=" in ln:
            k, v = ln.strip().split("=", 1)
            out[k] = v
    if not out:
        out["error"] = (res.stderr or "Word COM tidak mengembalikan data.").strip()[:300]
    if export_png_dir and os.path.isfile(os.path.join(export_png_dir, "_word_preview.pdf")):
        try:
            import pymupdf
            pdoc = pymupdf.open(os.path.join(export_png_dir, "_word_preview.pdf"))
            rendered = []
            for idx in range(min(3, len(pdoc))):
                pimg = os.path.join(export_png_dir, f"page_{idx + 1}.png")
                pdoc[idx].get_pixmap(dpi=150).save(pimg)
                rendered.append(pimg)
            out["PreviewPNGs"] = ", ".join(rendered)
        except Exception as exc:
            out["PreviewPNGError"] = str(exc)
    return out


# ---------------------------------------------------------------------------
# PEMERIKSAAN KHUSUS v2.1.0:
#   1. Larangan mutlak sitasi/rujukan bentuk apa pun di Kesimpulan.
#   2. Paritas 2-arah sitasi in-text <-> Daftar Pustaka + integritas entri akhir.
#   3. OOXML anti-orphan, anti-split Bagan/Kutipan, & risiko BiDi Arab inline.
# ---------------------------------------------------------------------------

def _strip_diacritics_ascii(s):
    nf = unicodedata.normalize("NFKD", s or "")
    return "".join(ch for ch in nf if not unicodedata.combining(ch)).lower()


def _extract_citation_pairs(text):
    """Mengekstrak pasangan (nama_inti_ascii, tahun, label_tampil) dari teks in-text."""
    pairs = []
    # 1. Pola standar Nama (Tahun) / (Nama, Tahun) / (Nama & Nama, Tahun) / (Nama et al., Tahun)
    for m in CITATION_KEY_RE.finditer(text):
        name, year = m.group(1), m.group(2)
        if name in CITATION_STOP_WORDS:
            continue
        pairs.append((_strip_diacritics_ascii(name).replace("'", "").replace("-", ""), year, f"{name} {year}"))
    return pairs


def check_conclusion_citations(concl_blocks):
    """
    Larangan mutlak sitasi/rujukan bentuk apa pun di Kesimpulan:
      - <w:sdt> Mendeley Cite v3
      - <w:footnoteReference> / <w:endnoteReference>
      - Sitasi parentetis (Author, 2024) / (2024)
      - Sitasi naratif Author (2024)
      - URL / DOI langsung
    """
    violations = []
    for b in concl_blocks:
        el = b.get("el")
        txt = b.get("text", "")
        if el is not None:
            for tg in el.iter(qn("w:tag")):
                val = tg.get(qn("w:val")) or ""
                if val.startswith("MENDELEY_CITATION_v3_"):
                    violations.append(f"MendeleySDT({full_text(tg.getparent().getparent()).strip()[:40]})")
            for fn in el.iter(qn("w:footnoteReference")):
                violations.append(f"FootnoteRef(id={fn.get(qn('w:id'))})")
            for en in el.iter(qn("w:endnoteReference")):
                violations.append(f"EndnoteRef(id={en.get(qn('w:id'))})")
        for m in CITATION_PAREN_RE.finditer(txt):
            # Abaikan rentang tahun periode data semata seperti "(2021-2026)" bila tanpa nama penulis
            seg = m.group(0)
            if re.match(r"^\(\s*(?:19|20)\d{2}\s*[\-\u2013]\s*(?:19|20)\d{2}\s*\)$", seg):
                continue
            violations.append(f"ParenCite{seg}")
        for _, _, lbl in _extract_citation_pairs(txt):
            violations.append(f"KeyCite({lbl})")
        for um in URL_OR_DOI_RE.finditer(txt):
            violations.append(f"URL/DOI({um.group(0)[:45]})")
    # Deduplikasi sambil mempertahankan urutan
    seen = set()
    uniq = []
    for v in violations:
        if v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq


def audit_bibliography_parity(sections, body_keys):
    """
    Memeriksa paritas 2-arah Sitasi In-Text <-> Daftar Pustaka, keutuhan entri terakhir,
    perataan justify Daftar Pustaka, konjungsi kapital auto-Title-Case, mononim campuran,
    serta aksara Arab tak ter-shape di Daftar Pustaka.
    """
    res = {
        "bib_entries": 0,
        "missing_in_bib": [],
        "uncited_in_text": [],
        "truncated_last_entry": None,
        "justified_bib_paras": 0,
        "titlecase_conj_entries": [],
        "arabic_unshaped_risk": [],
        "mixed_mononym_entries": [],
    }
    bib_blocks = [b for b in sections.get("daftar_pustaka", []) if b["kind"] == "p" and b["text"].strip()]
    res["bib_entries"] = len(bib_blocks)
    if not bib_blocks:
        return res

    # Kumpulkan sitasi in-text dari abstrak + bagian isi (kecuali kesimpulan tetap ikut dideteksi jika ada)
    in_text_str = "\n".join(section_text(sections[k]) for k in (["abstrak"] + list(body_keys)))
    cited_pairs = _extract_citation_pairs(in_text_str)
    cited_by_key = {}
    for norm_name, yr, lbl in cited_pairs:
        cited_by_key.setdefault((norm_name, yr), lbl)

    bib_parsed = []
    for b in bib_blocks:
        txt = b["text"].strip()
        el = b["el"]
        # Cek justify (w:jc="both")
        ppr = el.find(qn("w:pPr"))
        jc = ppr.find(qn("w:jc")) if ppr is not None else None
        if jc is not None and jc.get(qn("w:val")) == "both":
            res["justified_bib_paras"] += 1
        # Cek konjungsi kapital auto-Title-Case
        if BIB_TITLECASE_CONJ_RE.search(txt):
            res["titlecase_conj_entries"].append(txt[:85])
        # Cek format mononim campuran (mis. "NamaA, NamaB, NamaC, & NamaD, I.")
        if MIXED_MONONYM_RE.search(txt):
            res["mixed_mononym_entries"].append(txt[:80])
        # Cek aksara Arab tanpa <w:rtl/> atau memakai italic tanpa font <w:cs/>
        if ARABIC_CHAR_RE.search(txt):
            bad_ar = False
            for r in el.iter(qn("w:r")):
                rt = _run_text(r)
                if not ARABIC_CHAR_RE.search(rt):
                    continue
                rpr = r.find(qn("w:rPr"))
                has_rtl = rpr is not None and rpr.find(qn("w:rtl")) is not None
                has_i = _run_flag(r, "w:i")
                rfonts = rpr.find(qn("w:rFonts")) if rpr is not None else None
                cs_font = (rfonts.get(qn("w:cs")) or "") if rfonts is not None else ""
                if (not has_rtl) or (has_i and not cs_font):
                    bad_ar = True
                    break
            if bad_ar:
                res["arabic_unshaped_risk"].append(txt[:85])

        # Parse tahun & blok penulis untuk paritas 2-arah
        ym = re.search(r"\(((?:1[5-9]|20)\d{2})[a-z]?\)", txt)
        yr = ym.group(1) if ym else ""
        author_head = txt[:ym.start()] if ym else txt[:60]
        author_norm = _strip_diacritics_ascii(author_head).replace("'", "").replace("-", "")
        author_tokens = re.findall(r"[a-z]{2,}", author_norm)
        bib_parsed.append((txt, yr, author_norm, set(author_tokens)))

    # 1. Sitasi in-text yang tidak ditemukan di Daftar Pustaka
    for (norm_name, yr), lbl in sorted(cited_by_key.items()):
        found = any(
            (byr == yr and (norm_name in atoks or norm_name in anorm))
            for _, byr, anorm, atoks in bib_parsed
        )
        if not found:
            res["missing_in_bib"].append(lbl)

    # 2. Entri Daftar Pustaka yang tidak tersitir di teks
    in_text_norm = _strip_diacritics_ascii(in_text_str).replace("'", "").replace("-", "")
    for txt, yr, anorm, atoks in bib_parsed:
        if not yr:
            continue
        lead_tok = re.findall(r"[a-z]{3,}", anorm)
        if not lead_tok:
            continue
        # Cocokkan bila nama utama (token pertama atau kedua untuk "al-..."/"ibn...") + tahun muncul di teks
        cands = [lead_tok[0]] + (lead_tok[1:2] if lead_tok[0] in ("al", "ibn", "abu", "abd", "bin") and len(lead_tok) > 1 else [])
        matched = any(
            (c in in_text_norm and re.search(rf"\b{re.escape(c)}[^\n]{{0,60}}\b{yr}\b", in_text_norm))
            for c in cands
        )
        if not matched:
            res["uncited_in_text"].append(txt[:75])

    # 3. Cek entri terakhir terpotong di tengah kalimat
    last_txt = bib_blocks[-1]["text"].strip()
    if not re.search(r"(?:[.?!)]|https?://\S+|doi\.org/\S+)\s*$", last_txt):
        res["truncated_last_entry"] = last_txt[-90:]

    return res


def audit_ooxml_layout_and_bidi(doc, sections):
    """Memeriksa anti-orphan Heading/Kutipan, anti-split Bagan 1-kolom, & risiko BiDi Arab inline."""
    out = {
        "orphan_headings_no_keepnext": 0,
        "quote_blocks_no_keepnext": 0,
        "diagram_tables_splittable": 0,
        "rtl_run_with_ltr_punct": 0,
        "space_before_arabic_comma": 0,
        "padded_quote_spaces": 0,
        "inline_arabic_punct_no_lrm": 0,
        "lrm_count": 0,
    }
    paras = list(doc.element.body.iter(qn("w:p")))
    for idx, p in enumerate(paras):
        txt = full_text(p).strip()
        if not txt:
            continue
        out["lrm_count"] += txt.count(LRM_CHAR)
        ppr = p.find(qn("w:pPr"))
        has_keep_next = ppr is not None and ppr.find(qn("w:keepNext")) is not None
        pstyle = ""
        if ppr is not None and ppr.find(qn("w:pStyle")) is not None:
            pstyle = (ppr.find(qn("w:pStyle")).get(qn("w:val")) or "").lower()

        if "heading" in pstyle and not has_keep_next:
            out["orphan_headings_no_keepnext"] += 1

        # Cek pasangan Bait/Data -> Arab -> Terjemahan tanpa keepNext
        nxt_txt = full_text(paras[idx + 1]).strip() if idx + 1 < len(paras) else ""
        if (re.match(r"^(?:Bait|Data|Larik|Kutipan)\s+\d+", txt) or (is_arabic_dominant(txt) and nxt_txt.startswith("Terjemahan:"))):
            if nxt_txt and not has_keep_next:
                out["quote_blocks_no_keepnext"] += 1

        # Cek spasi sebelum koma Arab ( ،) dan spasi di dalam tanda petik (" teks ")
        out["space_before_arabic_comma"] += len(re.findall(r"\S\s+\u060C", txt))
        out["padded_quote_spaces"] += len(re.findall(r'(?<!\w)"\s+[^"\n]{2,60}"|"(?:[^"\n]{2,60})\s+"(?!\w)', txt))

        # Cek BiDi inline pada paragraf Indonesia yang memuat kutipan Arab
        if ARABIC_CHAR_RE.search(txt) and not is_arabic_dominant(txt):
            for r in p.iter(qn("w:r")):
                rt = _run_text(r)
                if not rt:
                    continue
                rpr = r.find(qn("w:rPr"))
                is_rtl = rpr is not None and rpr.find(qn("w:rtl")) is not None
                if is_rtl and re.search(r'[()\[\]"]', rt):
                    out["rtl_run_with_ltr_punct"] += 1
            # Cek tanda baca LTR ()[]", menempel langsung ke huruf Arab tanpa LRM
            if re.search(r'[\u0621-\u064A\u064B-\u0652][)\]",\u060C]|[(["\u060C][\u0621-\u064A]', txt):
                if LRM_CHAR not in txt:
                    out["inline_arabic_punct_no_lrm"] += 1

    # Cek tabel 1-kolom (pola Bagan Kerangka Berpikir) yang bisa terbelah lintas halaman
    for tbl in doc.tables:
        trs = tbl._tbl.findall(qn("w:tr"))
        if len(trs) >= 3 and all(len(tr.findall(qn("w:tc"))) == 1 for tr in trs):
            splittable = False
            for tr in trs[:-1]:
                trpr = tr.find(qn("w:trPr"))
                has_cs = trpr is not None and trpr.find(qn("w:cantSplit")) is not None
                ps_in_tr = tr.findall(".//" + qn("w:p"))
                has_kn = any(
                    (pp.find(qn("w:pPr")) is not None and pp.find(qn("w:pPr")).find(qn("w:keepNext")) is not None)
                    for pp in ps_in_tr
                )
                if not (has_cs and has_kn):
                    splittable = True
                    break
            if splittable:
                out["diagram_tables_splittable"] += 1
    return out


# ---------------------------------------------------------------------------
# AUDIT HIGIENE
# ---------------------------------------------------------------------------

def audit_manuscript(docx_path, check_pages=False, cfg=None, mode=None, export_png_dir=None, genre="auto"):
    """Menjalankan audit higiene, bold terstruktur, variasi kalimat, SDT, OOXML tabel/BiDi,
    larangan sitasi di Kesimpulan, paritas 2-arah Daftar Pustaka, & metadata luar."""
    cfg = cfg or load_config()
    active_mode = mode or cfg.get("mode", "pure-narrative")
    doc = Document(docx_path)
    body = doc.element.body
    all_text = full_text(body)
    sections, headings = split_sections(doc, cfg.get("section_aliases"))
    active_genre = detect_genre(headings) if genre == "auto" else genre
    body_keys = body_sections_for_genre(active_genre)
    labels = section_labels_for_genre(active_genre)

    code_rx = re.compile(r"\b(?:" + "|".join(cfg["internal_code_patterns"]) + r")\b") if cfg["internal_code_patterns"] else None
    label_rx = re.compile(cfg["allowed_bold_label_regex"])
    url_rx = (
        re.compile("|".join(re.escape(d) for d in cfg["url_pollution_domains"]), re.I)
        if cfg["url_pollution_domains"] else None
    )

    diacs = DIAC_RE.findall(all_text)
    ai_syms = AI_SYMBOL_RE.findall(all_text)
    en_dash_prose, en_dash_range = count_en_dash(all_text)
    hidden_uni = HIDDEN_UNICODE_RE.findall(all_text)
    codes = code_rx.findall(all_text) if code_rx else []

    # Cek properti OOXML tabel bila ada tabel (w:tblHeader & w:cantSplit)
    tables_missing_header = 0
    tables_missing_cantsplit = 0
    for tbl in doc.tables:
        trs = tbl._tbl.findall(qn("w:tr"))
        if trs:
            trpr0 = trs[0].find(qn("w:trPr"))
            if trpr0 is None or trpr0.find(qn("w:tblHeader")) is None:
                tables_missing_header += 1
            if any(
                (tr.find(qn("w:trPr")) is None or tr.find(qn("w:trPr")).find(qn("w:cantSplit")) is None)
                for tr in trs
            ):
                tables_missing_cantsplit += 1

    # Cek residu markdown (*, **) dan backtick liar
    md_residue = len(re.findall(r"\*\*[^*\n]{1,60}\*\*|`[^`\n]{1,40}`", all_text))

    # Cek pertanyaan retoris di kalimat pertama Pendahuluan
    intro_blocks = [b["text"].strip() for b in sections["pendahuluan"] if b["kind"] == "p" and b["text"].strip()]
    intro_q = 0
    if intro_blocks:
        first_s = (split_sentences(intro_blocks[0]) or [""])[0]
        if first_s.rstrip().endswith("?"):
            intro_q = 1

    # Cek penyebutan hlm./pp. di dalam sitasi parentetik & penanda (paragraf N)
    page_in_cite = len(re.findall(r"\((?:1[5-9]|20)\d{2}[a-z]?,\s*(?:hlm\.|h\.|p\.|pp\.)\s*\d+", all_text, re.I))
    para_marker_cnt = len(re.findall(r"\(paragraf\s+\d+\)", all_text, re.I))
    ai_utm_cnt = len(re.findall(r"utm_source=(?:chatgpt|openai|claude|perplexity|grok)", all_text, re.I))

    # Nama platform/situs yang dicetak miring & label "Terjemahan:" miring.
    italic_names = {}
    terj_ital = 0
    for r in body.iter(qn("w:r")):
        txt = _run_text(r)
        if not txt or not _run_flag(r, "w:i"):
            continue
        for name in cfg["non_italic_names"]:
            if name in txt:
                italic_names[name] = italic_names.get(name, 0) + 1
        if "Terjemahan:" in txt:
            terj_ital += 1

    # Bold acak & variasi kalimat per paragraf: hanya paragraf narasi (abstrak + bagian isi).
    unstructured_bold_paras = []
    sent_counts = []
    narrative_keys = ["abstrak"] + body_keys
    for key in narrative_keys:
        for b in sections[key]:
            if b["kind"] != "p":
                continue
            ptxt = b["text"].strip()
            if len(ptxt) <= 140 or (b["style"] or "").lower().startswith("heading") or is_arabic_dominant(ptxt):
                continue
            sc = len([s for s in split_sentences(ptxt) if len(s.split()) >= 3])
            if sc > 0:
                sent_counts.append(sc)
            flagged = unstructured_bold_runs(b["el"], label_rx)
            if flagged:
                unstructured_bold_paras.append((labels[key], ptxt[:50], flagged[:3]))

    if sent_counts:
        dist = {}
        for c in sent_counts:
            dist[c] = dist.get(c, 0) + 1
        top_share = max(dist.values()) / len(sent_counts) * 100
        sent_stats = (
            f"n={len(sent_counts)}, min={min(sent_counts)}, max={max(sent_counts)}, "
            f"unique_lens={len(set(sent_counts))}, modus_share={top_share:.0f}%"
        )
    else:
        sent_stats = "n=0"

    checks = {
        "missing_author_before_year": len(re.findall(r"(?:teori|semantik|buku|model)\s+\((?:19|20)\d{2}\)", all_text, re.I)),
        "double_close_paren": len(re.findall(r"\(\d{4}[a-z]?\)\)", all_text)),
        "space_before_comma": len(re.findall(r"\(\d{4}[a-z]?\)\s+,", all_text)),
        "space_before_punct": len(re.findall(r"[^\s\d]\s+[,.;:](?=\s|$)", all_text)),
        "berdasarkan_dari": len(re.findall(r"\bBerdasarkan dari\b", all_text, re.I)),
        "otentik_nonbaku": len(re.findall(r"\botentik\b", all_text, re.I)),
        "artinya_literal": len(re.findall(r"Artinya \(literal\)", all_text)),
        "penyair_sengaja": len(re.findall(r"penyair sengaja|pengarang sengaja|ambiguitas terencana|ketaksaan berencana", all_text, re.I)),
        "url_pollution": len(url_rx.findall(all_text)) if url_rx else 0,
        "ai_utm_tracker": ai_utm_cnt,
        "double_space": len(re.findall(r"(?<!\.\.)  (?!\.\.)", all_text)),
        "markdown_residue": md_residue,
        "intro_rhetorical_question": intro_q,
        "das_sein_raw_label": len(re.findall(r"\(\s*das\s+(?:sein|sollen)\s*\)|\bdas\s+(?:sein|sollen)\s*:", all_text, re.I)),
        "et_al_non_citation": len(re.findall(r"\bet\s+al\.(?!\s*,?\s*\(?(?:1[5-9]|20)\d{2})", all_text, re.I)),
        "page_in_citation": page_in_cite,
        "paragraph_marker_N": para_marker_cnt,
    }

    with zipfile.ZipFile(docx_path) as z:
        xml_str = z.read("word/document.xml").decode("utf-8", errors="replace")
    total_sdt = len(re.findall(r"<w:sdt[>\s]", xml_str))
    v3_count = len(re.findall(r'<w:tag w:val="MENDELEY_CITATION_v3_[^"]+"', xml_str))
    has_mb = 'w:val="MENDELEY_BIBLIOGRAPHY"' in xml_str

    has_abs = bool(sections["abstrak"]) or any(k == "abstrak" for k, _ in headings)
    membuktikan_cnt = len(re.findall(r"\bmembuktikan\b", all_text, re.I))
    absolute_claims = len(re.findall(r"\b(membuktikan|memastikan|menjamin|mutlak|pasti)\b", all_text, re.I))
    meta = read_docx_metadata(docx_path)
    concl_cites = check_conclusion_citations(sections["kesimpulan"])
    bib_audit = audit_bibliography_parity(sections, body_keys)
    layout_bidi = audit_ooxml_layout_and_bidi(doc, sections)

    body_words = sum(count_words(section_text(sections[k]))[0] for k in body_keys)
    abs_words = count_words(section_text(sections["abstrak"]))[0]

    print(f"=== AUDIT MANUSKRIP: {docx_path} (mode={active_mode}, genre={active_genre}) ===")
    print(f"  Sections detected={[labels[k] for k, _ in headings]}")
    print(f"  Words: Abstrak={abs_words} | Body={body_words}  (rincian: subperintah wordcount)")
    code_note = " (diizinkan pada mode coded-tables)" if active_mode == "coded-tables" else ""
    print(f"  Tables={len(doc.tables)} (noTblHeader={tables_missing_header}, noCantSplit={tables_missing_cantsplit}) | "
          f"Codes={len(codes)}{code_note} | Diacritics={len(diacs)} | AISymbols={len(ai_syms)} | "
          f"EnDashProse={en_dash_prose} (rentang angka sah={en_dash_range}) | HiddenUnicode={len(hidden_uni)}")
    print(f"  UnstructuredBoldInBody={len(unstructured_bold_paras)} | SentPerPara=({sent_stats})")
    for sec, head, flagged in unstructured_bold_paras[:8]:
        print(f"    - [{sec}] '{head}...' bold={flagged}")
    print(f"  ItalicPlatformNames={italic_names} | TerjemahanItal={terj_ital} | HasAbstrak={has_abs}")
    print(f"  Membuktikan={membuktikan_cnt} | AbsoluteClaimVerbs={absolute_claims}")
    print(f"  ConclusionCitations={len(concl_cites)} (WAJIB 0) -> {concl_cites[:10]}")
    print(f"  BibAudit: entries={bib_audit['bib_entries']} | missingInBib={len(bib_audit['missing_in_bib'])} "
          f"| uncitedInText={len(bib_audit['uncited_in_text'])} | truncatedLast={bool(bib_audit['truncated_last_entry'])} "
          f"| justified={bib_audit['justified_bib_paras']} | titleCaseConj={len(bib_audit['titlecase_conj_entries'])} "
          f"| arabicUnshapedRisk={len(bib_audit['arabic_unshaped_risk'])} | mixedMononym={len(bib_audit['mixed_mononym_entries'])}")
    if bib_audit["missing_in_bib"]:
        print(f"    - Sitasi in-text absen di Daftar Pustaka: {bib_audit['missing_in_bib'][:10]}")
    if bib_audit["truncated_last_entry"]:
        print(f"    - Entri terakhir Daftar Pustaka tampak terpotong: {bib_audit['truncated_last_entry']!r}")
    print(f"  LayoutBiDi={json.dumps(layout_bidi)}")
    print(f"  Total <w:sdt>={total_sdt} | Mendeley v3={v3_count} | MENDELEY_BIBLIOGRAPHY={has_mb}")
    print(f"  ExternalMetaFlags={len(meta['suspect_flags'])} -> {meta['suspect_flags']}")
    print(f"  PatternChecks={json.dumps(checks)}")
    if active_genre in ("proposal-skripsi", "skripsi-tesis"):
        # Checklist komponen fleksibel (tiap kampus/instansi dapat memiliki sistematika berbeda)
        comp_checks = {
            "rumusan_masalah": bool(re.search(r"rumusan\s+masalah|fokus\s+penelitian", all_text, re.I)),
            "tujuan_penelitian": bool(re.search(r"tujuan\s+penelitian", all_text, re.I)),
            "kajian_teori": bool(sections["landasan_teori"] or re.search(r"kajian\s+teori|landasan\s+teori|tinjauan\s+pustaka", all_text, re.I)),
            "penelitian_terdahulu": bool(re.search(r"penelitian\s+terdahulu|kajian\s+terdahulu|studi\s+terdahulu", all_text, re.I)),
            "kerangka_teori_berpikir": bool(re.search(r"kerangka\s+(?:teori|berpikir|konseptual)", all_text, re.I)),
            "metode_penelitian": bool(sections["metode"]),
            "daftar_pustaka": bool(sections["daftar_pustaka"]),
        }
        print(f"  ProposalChecklist (fleksibel sesuai pedoman instansi)={json.dumps(comp_checks)}")
    if sent_counts and len(set(sent_counts)) <= 2 and len(sent_counts) >= 6:
        print("  PERIKSA: jumlah kalimat per paragraf nyaris seragam (<= 2 variasi). Variasikan sesuai bobot gagasan.")

    if check_pages:
        wc = run_word_com(docx_path, section_headings=[h for _, h in headings], export_png_dir=export_png_dir)
        print("  Word COM:", " | ".join(f"{k}={v}" for k, v in wc.items()))


# ---------------------------------------------------------------------------
# WORDCOUNT: kendali panjang naskah 3000-8000 kata
# ---------------------------------------------------------------------------

SCOPES = {
    "body": BODY_SECTIONS,
    "abstract+body": ["abstrak"] + BODY_SECTIONS,
    "all-except-references": ["judul", "abstrak", "kata_kunci"] + BODY_SECTIONS + ["lampiran"],
    "all": SECTION_ORDER,
}


def wordcount_report(docx_path, target=None, scope="body", min_words=None, max_words=None, cfg=None, word_com=False, genre="auto"):
    """Menghitung kata per bagian, membandingkannya dengan jatah, dan memberi status per bagian."""
    cfg = cfg or load_config()
    doc = Document(docx_path)
    sections, headings = split_sections(doc, cfg.get("section_aliases"))
    active_genre = detect_genre(headings) if genre == "auto" else genre
    body_keys = body_sections_for_genre(active_genre)
    labels = section_labels_for_genre(active_genre)
    dynamic_scopes = {
        "body": body_keys,
        "abstract+body": ["abstrak"] + body_keys,
        "all-except-references": ["judul", "abstrak", "kata_kunci"] + body_keys + ["ucapan_terima_kasih", "lampiran"],
        "all": SECTION_ORDER,
    }
    in_scope = dynamic_scopes[scope]
    tol = float(cfg["section_tolerance_pct"])
    shares = cfg["word_budget_shares"]
    share_total = sum(shares.get(k, 0) for k in body_keys) or 100

    stats = {}
    for key in SECTION_ORDER:
        text = section_text(sections[key])
        words, arabic = count_words(text)
        sentences = len([s for s in split_sentences(section_text(sections[key], include_tables=False)) if len(s.split()) >= 3])
        paras = len([b for b in sections[key] if b["kind"] == "p"])
        cites = len(CITATION_PAREN_RE.findall(text))
        stats[key] = {"words": words, "arabic": arabic, "sentences": sentences, "paras": paras, "cites": cites}

    total_scope = sum(stats[k]["words"] for k in in_scope)
    non_body_in_scope = sum(stats[k]["words"] for k in in_scope if k not in body_keys)
    body_target = (target - non_body_in_scope) if target else None

    print(f"=== JATAH KATA PER BAGIAN: {docx_path} (genre={active_genre}) ===")
    print(f"  Lingkup hitung : {scope} -> {', '.join(labels[k] for k in in_scope)}")
    if target:
        print(f"  Target total   : {target} kata | target body = {body_target} kata | toleransi per bagian ±{tol:g}%")
    missing = [labels[k] for k in body_keys if not any(h == k for h, _ in headings)]
    if missing:
        print(f"  PERINGATAN     : heading tidak terdeteksi untuk {missing}. Periksa gaya heading atau tambahkan 'section_aliases' di konfigurasi.")
    print("-" * 104)
    print(f"  {'Bagian':<26}{'Kata':>7}{'Arab':>7}{'Kal.':>6}{'Par.':>6}{'Sitasi':>8}{'Sit/1000':>10}{'Jatah':>8}{'Selisih':>10}  Status")
    print("-" * 104)
    for key in SECTION_ORDER:
        s = stats[key]
        if s["words"] == 0 and key not in body_keys:
            continue
        per_k = (s["cites"] / s["words"] * 1000) if s["words"] else 0.0
        budget, diff_txt, status = "", "", ""
        if key in body_keys and body_target and active_genre == "article":
            budget_val = round(body_target * shares.get(key, 0) / share_total)
            budget = str(budget_val)
            if budget_val:
                dev = (s["words"] - budget_val) / budget_val * 100
                diff_txt = f"{dev:+.0f}%"
                status = "OK" if abs(dev) <= tol else ("KURANG" if dev < 0 else "LEBIH")
        elif key == "abstrak":
            lo, hi = cfg["abstract_words"]
            budget = f"{lo}-{hi}"
            status = "OK" if lo <= s["words"] <= hi else ("KURANG" if s["words"] < lo else "LEBIH")
        mark = "" if key in in_scope else " (di luar lingkup)"
        print(f"  {labels[key] + mark:<26}{s['words']:>7}{s['arabic']:>7}{s['sentences']:>6}{s['paras']:>6}"
              f"{s['cites']:>8}{per_k:>10.1f}{budget:>8}{diff_txt:>10}  {status}")
    print("-" * 104)
    print(f"  TOTAL LINGKUP  : {total_scope} kata")
    if target:
        dev_total = (total_scope - target) / target * 100
        print(f"  Selisih target : {total_scope - target:+d} kata ({dev_total:+.1f}%)")
    if min_words or max_words:
        lo = min_words or 0
        hi = max_words or float("inf")
        verdict = "DALAM RENTANG" if lo <= total_scope <= hi else "DI LUAR RENTANG"
        print(f"  Rentang jurnal : {min_words or '-'} s.d. {max_words or '-'} -> {verdict}")
    arabic_body = sum(stats[k]["arabic"] for k in body_keys)
    body_words = sum(stats[k]["words"] for k in body_keys)
    if body_words:
        print(f"  Token Arab body: {arabic_body} ({arabic_body / body_words * 100:.1f}% dari body). "
              "Kutipan verbatim ikut terhitung oleh Word; pastikan analisis Indonesia tetap dominan.")
    if word_com:
        wc = run_word_com(docx_path)
        print("  Word COM       :", " | ".join(f"{k}={v}" for k, v in wc.items()))
        print("                   (WordWords = seluruh dokumen tanpa catatan kaki; bandingkan dengan lingkup 'all').")
    print("  Catatan: hitungan berbasis spasi; catatan kaki, header/footer, dan kotak teks tidak dihitung.")


# ---------------------------------------------------------------------------
# CONSISTENCY: pengulangan lintas bagian, abstrak vs. isi, kata kunci, sitasi baru di
# Kesimpulan, dan pembuka subbab Pembahasan.
# ---------------------------------------------------------------------------

def _norm_words(s):
    return re.findall(r"[a-z0-9\u0600-\u06FF]+", s.lower())


def _shingles(words, n=4):
    return {" ".join(words[i:i + n]) for i in range(max(0, len(words) - n + 1))}


def _citation_keys(text):
    keys = set()
    for m in CITATION_KEY_RE.finditer(text):
        name, year = m.group(1), m.group(2)
        if name in CITATION_STOP_WORDS:
            continue
        keys.add(f"{name} {year}")
    return keys


def _norm_number(tok):
    return tok.replace(" ", "").replace(",", ".").rstrip(".")


def consistency_report(docx_path, cfg=None, genre="auto"):
    cfg = cfg or load_config()
    doc = Document(docx_path)
    sections, headings = split_sections(doc, cfg.get("section_aliases"))
    active_genre = detect_genre(headings) if genre == "auto" else genre
    body_keys = body_sections_for_genre(active_genre)
    labels = section_labels_for_genre(active_genre)
    threshold = float(cfg["redundancy_threshold"])
    issues = 0

    body_text = "\n".join(section_text(sections[k]) for k in body_keys)
    body_low = body_text.lower()
    print(f"=== KONSISTENSI LINTAS BAGIAN: {docx_path} (genre={active_genre}) ===")

    # 1. Angka di abstrak harus muncul di isi.
    abs_text = section_text(sections["abstrak"])
    num_rx = re.compile(r"\d+(?:[.,]\d+)?\s?%?")
    body_nums = {_norm_number(n) for n in num_rx.findall(body_text)}
    abs_nums = [_norm_number(n) for n in num_rx.findall(abs_text)]
    missing_nums = sorted({n for n in abs_nums if n not in body_nums})
    print(f"  1. Angka abstrak tanpa padanan di isi: {len(missing_nums)} {missing_nums[:12]}")
    issues += len(missing_nums)

    # 2. Kata kunci harus muncul di isi.
    kw_text = section_text(sections["kata_kunci"])
    keywords = [k.strip(" .;") for k in re.split(r"[,;]", kw_text) if k.strip(" .;")]
    missing_kw = [k for k in keywords if k.lower() not in body_low]
    print(f"  2. Kata kunci ({len(keywords)}) yang tidak muncul di isi: {len(missing_kw)} {missing_kw}")
    issues += len(missing_kw)

    # 3. Larangan mutlak sitasi/rujukan bentuk apa pun di Kesimpulan (WAJIB 0).
    concl_violations = check_conclusion_citations(sections["kesimpulan"])
    print(f"  3. Sitasi/rujukan bentuk apa pun di Kesimpulan (WAJIB 0): {len(concl_violations)} {concl_violations}")
    issues += len(concl_violations)

    # 4. Kalimat berulang lintas bagian (Jaccard shingle 4-kata).
    sents = []
    for k in body_keys:
        for b in sections[k]:
            if b["kind"] != "p" or is_arabic_dominant(b["text"]):
                continue
            for s in split_sentences(b["text"]):
                w = _norm_words(s)
                if len(w) >= 8:
                    sents.append((k, s, _shingles(w)))
    dup = []
    for i in range(len(sents)):
        for j in range(i + 1, len(sents)):
            a, b = sents[i][2], sents[j][2]
            if not a or not b:
                continue
            jac = len(a & b) / len(a | b)
            if jac >= threshold:
                dup.append((jac, sents[i], sents[j]))
    dup.sort(key=lambda x: -x[0])
    print(f"  4. Pasangan kalimat sangat mirip (Jaccard >= {threshold:g}): {len(dup)}")
    for jac, s1, s2 in dup[:10]:
        print(f"     - {jac:.2f} [{labels[s1[0]]}] {s1[1][:80]}")
        print(f"            [{labels[s2[0]]}] {s2[1][:80]}")
    issues += len(dup)

    # 5. Kalimat abstrak yang disalin hampir verbatim ke isi (informasi).
    abs_copy = 0
    for s in split_sentences(abs_text):
        w = _norm_words(s)
        if len(w) < 8:
            continue
        sh = _shingles(w)
        for _, bs, bsh in sents:
            if bsh and len(sh & bsh) / len(sh | bsh) >= 0.8:
                abs_copy += 1
                print(f"     ~ abstrak disalin ke isi: {s[:90]}")
                break
    print(f"  5. Kalimat abstrak yang disalin hampir verbatim ke isi: {abs_copy} (sebaiknya 0; abstrak ditulis ulang, bukan disalin)")

    # 6. Pembuka subbab Pembahasan wajib ringkasan temuan, bukan langsung sitasi.
    blocks = sections["hasil_pembahasan"]
    idx = None
    for i, b in enumerate(blocks):
        t = b["text"].strip()
        if b["kind"] == "p" and len(t) <= 60 and re.match(r"^\s*(?:\d+(?:\.\d+)*\.?\s+|[a-z]\.\s+)?(pembahasan|discussion)\b", t, re.I):
            idx = i
            break
    if idx is None:
        print("  6. Subbab 'Pembahasan' tidak ditemukan sebagai heading terpisah (lewati bila jurnal/proposal tidak memisahkannya).")
    else:
        nxt = next((b["text"] for b in blocks[idx + 1:] if b["kind"] == "p" and len(b["text"].strip()) > 60), "")
        first = (split_sentences(nxt) or [""])[0]
        cites_first = bool(CITATION_PAREN_RE.search(first)) or bool(re.match(r"^\s*(Menurut|According to)\b", first))
        verdict = "PERIKSA: kalimat pertama langsung bersitasi; buka dengan ringkasan temuan sendiri." if cites_first else "OK"
        print(f"  6. Pembuka Pembahasan: {verdict}")
        print(f"     > {first[:110]}")
        issues += 1 if cites_first else 0

    # 7. Paritas 2-arah Sitasi In-Text <-> Daftar Pustaka & keutuhan entri terakhir.
    bib_audit = audit_bibliography_parity(sections, body_keys)
    print(f"  7. Paritas Sitasi <-> Daftar Pustaka ({bib_audit['bib_entries']} entri): "
          f"absenDiDapus={len(bib_audit['missing_in_bib'])} | takTersitir={len(bib_audit['uncited_in_text'])} | "
          f"entriAkhirTerpotong={bool(bib_audit['truncated_last_entry'])}")
    if bib_audit["missing_in_bib"]:
        print(f"     - Sitasi in-text tanpa entri Daftar Pustaka: {bib_audit['missing_in_bib'][:12]}")
    if bib_audit["uncited_in_text"]:
        print(f"     - Entri Daftar Pustaka tidak tersitir di teks: {bib_audit['uncited_in_text'][:12]}")
    if bib_audit["truncated_last_entry"]:
        print(f"     - Entri terakhir Daftar Pustaka terpotong: {bib_audit['truncated_last_entry']!r}")
    issues += len(bib_audit["missing_in_bib"]) + len(bib_audit["uncited_in_text"]) + (1 if bib_audit["truncated_last_entry"] else 0)

    print(f"  TOTAL TEMUAN UNTUK DITINJAU: {issues}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auditor higiene, panjang naskah, konsistensi, metadata luar, & Word COM")
    ap.add_argument("--config", default=None, help="Berkas JSON konfigurasi audit (lihat audit-config.example.json)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("audit", help="Audit higiene, bold, variasi kalimat, OOXML tabel/BiDi, SDT, & metadata pada .docx")
    pa.add_argument("docx_path", help="Path berkas .docx")
    pa.add_argument("--pages", action="store_true", help="Ukur halaman, kata, & peta halaman bab via Word COM (Windows)")
    pa.add_argument("--mode", default=None, choices=["pure-narrative", "coded-tables"], help="Mode format data naskah")
    pa.add_argument("--genre", default="auto", choices=["auto", "article", "proposal-skripsi", "skripsi-tesis"], help="Genre naskah (default: auto)")
    pa.add_argument("--export-png", default=None, help="Direktori ekspor PNG pratinjau halaman 1-3 (butuh --pages & pymupdf)")
    pa.add_argument("--config", dest="config_sub", default=None, help=argparse.SUPPRESS)

    pw = sub.add_parser("wordcount", help="Hitung kata per bagian dan bandingkan dengan jatah target")
    pw.add_argument("docx_path", help="Path berkas .docx")
    pw.add_argument("--target", type=int, default=None, help="Target total kata pada lingkup terpilih (mis. 5000)")
    pw.add_argument("--scope", default="body", choices=sorted(SCOPES), help="Bagian yang ikut dihitung (default: body)")
    pw.add_argument("--genre", default="auto", choices=["auto", "article", "proposal-skripsi", "skripsi-tesis"], help="Genre naskah (default: auto)")
    pw.add_argument("--min", dest="min_words", type=int, default=None, help="Batas bawah jurnal (mis. 3000)")
    pw.add_argument("--max", dest="max_words", type=int, default=None, help="Batas atas jurnal (mis. 8000)")
    pw.add_argument("--word-com", action="store_true", help="Bandingkan dengan hitungan resmi Microsoft Word")
    pw.add_argument("--config", dest="config_sub", default=None, help=argparse.SUPPRESS)

    pk = sub.add_parser("consistency", help="Cek pengulangan lintas bagian, abstrak vs. isi, larangan sitasi Kesimpulan, & paritas Daftar Pustaka")
    pk.add_argument("docx_path", help="Path berkas .docx")
    pk.add_argument("--genre", default="auto", choices=["auto", "article", "proposal-skripsi", "skripsi-tesis"], help="Genre naskah (default: auto)")
    pk.add_argument("--config", dest="config_sub", default=None, help=argparse.SUPPRESS)

    pp = sub.add_parser("prose", help="Metrik gaya prosa Indonesia (port humanizer-indonesia, MIT)")
    pp.add_argument("docx_path", help="Path berkas .docx/.txt/.md")
    pp.add_argument("--preset", default="akademik", choices=["akademik", "ajar", "semiformal"])
    pp.add_argument("--per-section", action="store_true", help="Tampilkan ringkasan metrik per bagian (khusus .docx)")
    pp.add_argument("--json", action="store_true", help="Keluarkan hasil dalam format JSON")
    pp.add_argument("--config", dest="config_sub", default=None, help=argparse.SUPPRESS)

    ppr = sub.add_parser("preserve", help="Validasi pelestarian makna, Mendeley SDT, & Arab verbatim (before vs after)")
    ppr.add_argument("before_docx", help="Path berkas .docx sebelum revisi")
    ppr.add_argument("after_docx", help="Path berkas .docx sesudah revisi")
    ppr.add_argument("--residual-policy", default="warn", choices=["warn", "error"])
    ppr.add_argument("--allow-table-changes", action="store_true")
    ppr.add_argument("--diff-json", default=None, help="Simpan diff-spans ke berkas JSON")

    pm = sub.add_parser("check-meta", help="Periksa metadata luar (core.xml, app.xml, custom.xml, hidden Unicode)")
    pm.add_argument("docx_path", help="Path berkas .docx")

    pc = sub.add_parser("clean-meta", help="Bersihkan jejak metadata luar ke berkas .docx baru (melindungi Mendeley)")
    pc.add_argument("docx_path", help="Path berkas .docx sumber")
    pc.add_argument("--output", required=True, help="Path berkas .docx keluaran baru")
    pc.add_argument("--author", default="", help="Nama penulis resmi untuk docProps/core.xml")
    pc.add_argument("--anonymous", action="store_true", help="Kosongkan identitas penulis untuk double-blind review")

    args = ap.parse_args()
    config_path = getattr(args, "config_sub", None) or args.config
    if args.cmd == "audit":
        audit_manuscript(
            args.docx_path,
            check_pages=args.pages,
            cfg=load_config(config_path),
            mode=args.mode,
            export_png_dir=args.export_png,
            genre=args.genre,
        )
    elif args.cmd == "wordcount":
        wordcount_report(
            args.docx_path, target=args.target, scope=args.scope, min_words=args.min_words,
            max_words=args.max_words, cfg=load_config(config_path), word_com=args.word_com,
            genre=args.genre,
        )
    elif args.cmd == "consistency":
        consistency_report(args.docx_path, cfg=load_config(config_path), genre=args.genre)
    elif args.cmd == "prose":
        import docx_prose_metrics
        sys.exit(
            docx_prose_metrics.run(
                args.docx_path,
                preset=args.preset,
                per_section=args.per_section,
                cfg=load_config(config_path),
                as_json=args.json,
            )
        )
    elif args.cmd == "preserve":
        import docx_preservation_validator
        sys.exit(
            docx_preservation_validator.validate_preservation(
                args.before_docx,
                args.after_docx,
                residual_policy=args.residual_policy,
                allow_table_changes=args.allow_table_changes,
                diff_json=args.diff_json,
            )
        )
    elif args.cmd == "check-meta":
        check_metadata_cli(args.docx_path)
    elif args.cmd == "clean-meta":
        clean_docx_metadata(args.docx_path, args.output, author=args.author, anonymous=args.anonymous)
