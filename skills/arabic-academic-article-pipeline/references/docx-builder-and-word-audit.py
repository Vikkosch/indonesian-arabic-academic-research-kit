"""
Utilitas Bedah Mikro XML .docx, Audit Higiene & Prosa Akademik,
Inspeksi & Sanitasi Metadata Luar (.docx/.pdf), serta Pengukuran Halaman Word COM.

Dependensi:
  pip install python-docx lxml
  (Opsional untuk PDF metadata: pip install pymupdf)

Penggunaan CLI:
  python docx-builder-and-word-audit.py audit "path/to/manuscript.docx"
  python docx-builder-and-word-audit.py audit "path/to/manuscript.docx" --pages
  python docx-builder-and-word-audit.py check-meta "path/to/manuscript.docx"
  python docx-builder-and-word-audit.py clean-meta "path/to/manuscript.docx" --output "clean.docx" --author "Nama Penulis"
  python docx-builder-and-word-audit.py clean-meta "path/to/manuscript.docx" --output "blind.docx" --anonymous
"""

import argparse
import base64
import json
import os
import re
import subprocess
import sys
import zipfile
from lxml import etree
from docx import Document
from docx.oxml.ns import qn

DIAC_RE = re.compile(r"[ḥṣṭḍẓāīūʿʾḤṢṬḌẒĀĪŪáíúéóàèìòùâêîôûñÑ]")
AI_SYMBOL_RE = re.compile(r"([«»]|\u2014|--)")
HIDDEN_UNICODE_RE = re.compile(r"[\u200B\u2060\uFEFF\u00AD]")
CODE_RE = re.compile(r"\b(D0|D\d+|KD\d*|KM\d*|KT\d*|JP|PP|MF|AG|SA|FIG|AMB|V-ref|V-ort)\b")
SUSPECT_GENERATOR_RE = re.compile(r"(python-docx|pandoc|libreoffice|openoffice|chatgpt|openai|claude|gemini|antigravity|calibre|latex)", re.I)

CP_NS = "http://schemas.openxmlformats.org/package/2006/metadata/core-properties"
DC_NS = "http://purl.org/dc/elements/1.1/"
DCTERMS_NS = "http://purl.org/dc/terms/"
EP_NS = "http://schemas.openxmlformats.org/officeDocument/2006/extended-properties"


def full_text(el):
    """Membaca teks utuh termasuk teks di dalam <w:sdt> Mendeley Cite."""
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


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

    print(f"=== SANITASI METADATA SELESAI ===")
    print(f"  Input          : {docx_path}")
    print(f"  Output         : {output_path}")
    print(f"  Mode           : {'ANONYMOUS (Double-Blind)' if anonymous else f'AUTHOR={target_author!r}'}")
    print(f"  HiddenUnicode  : {cleaned_unicode} karakter dibersihkan")
    print("  Proteksi       : customXml/ dan seluruh <w:sdt> Mendeley Cite dipertahankan utuh.")


def audit_manuscript(docx_path, check_pages=False):
    """Menjalankan audit higiene, bold terstruktur, variasi kalimat, SDT, & metadata luar pada .docx."""
    doc = Document(docx_path)
    body = doc.element.body
    all_text = full_text(body)

    diacs = DIAC_RE.findall(all_text)
    ai_syms = AI_SYMBOL_RE.findall(all_text)
    hidden_uni = HIDDEN_UNICODE_RE.findall(all_text)
    codes = CODE_RE.findall(all_text)
    al_diwan_ital = sum(1 for p in doc.paragraphs for r in p.runs if "Al-Diwan" in r.text and r.italic)
    terj_ital = sum(1 for p in doc.paragraphs for r in p.runs if "Terjemahan:" in r.text and r.italic)

    # Audit pemakaian bold acak/tidak terstruktur pada paragraf narasi isi (>140 karakter, bukan judul)
    unstructured_bold_paras = []
    sent_counts = []
    for idx, p in enumerate(doc.paragraphs):
        ptxt = full_text(p._p).strip()
        if not ptxt or idx == 0:
            continue
        style_name = p.style.name if p.style else ""
        if len(ptxt) > 140 and not style_name.startswith("Heading"):
            # Hitung jumlah kalimat per paragraf narasi (untuk mengukur variasi ritme alami)
            sc = len([s for s in re.split(r"[.!?]+(?:\s+|$)", ptxt) if len(s.strip()) > 15])
            if sc > 0:
                sent_counts.append(sc)
            bold_runs = [r.text.strip() for r in p.runs if r.bold and r.text.strip()]
            if bold_runs:
                unstructured_bold_paras.append((idx, bold_runs[:3]))

    sent_stats = (
        f"n={len(sent_counts)}, min={min(sent_counts)}, max={max(sent_counts)}, unique_lens={len(set(sent_counts))}"
        if sent_counts else "n=0"
    )

    checks = {
        "missing_author_before_year": len(re.findall(r"(?:teori|semantik|buku|model)\s+\((?:19|20)\d{2}\)", all_text, re.I)),
        "double_close_paren": len(re.findall(r"\(\d{4}[a-z]?\)\)", all_text)),
        "space_before_comma": len(re.findall(r"\(\d{4}[a-z]?\)\s+,", all_text)),
        "berdasarkan_dari": len(re.findall(r"\bBerdasarkan dari\b", all_text, re.I)),
        "otentik_nonbaku": len(re.findall(r"\botentik\b", all_text, re.I)),
        "artinya_literal": len(re.findall(r"Artinya \(literal\)", all_text)),
        "penyair_sengaja": len(re.findall(r"penyair sengaja|pengarang sengaja|ambiguitas terencana|ketaksaan berencana", all_text, re.I)),
        "url_pollution": len(re.findall(r"archive\.org|mandumah\.com|asjp\.cerist\.dz|journal\.unpas\.ac\.id", all_text, re.I)),
        "double_space": len(re.findall(r"(?<!\.\.)  (?!\.\.)", all_text)),
    }

    with zipfile.ZipFile(docx_path) as z:
        xml_str = z.read("word/document.xml").decode("utf-8", errors="replace")
    total_sdt = len(re.findall(r"<w:sdt[>\s]", xml_str))
    v3_count = len(re.findall(r'<w:tag w:val="MENDELEY_CITATION_v3_[^"]+"', xml_str))
    has_mb = 'w:val="MENDELEY_BIBLIOGRAPHY"' in xml_str

    paras = [full_text(p._p).strip() for p in doc.paragraphs]
    has_abs = any(t.upper() == "ABSTRAK" for t in paras)
    membuktikan_cnt = len(re.findall(r"\bmembuktikan\b", all_text, re.I))
    meta = read_docx_metadata(docx_path)

    print(f"=== AUDIT MANUSKRIP: {docx_path} ===")
    print(f"  Tables={len(doc.tables)} | Codes={len(codes)} | Diacritics={len(diacs)} | AISymbols={len(ai_syms)} | HiddenUnicode={len(hidden_uni)}")
    print(f"  UnstructuredBoldInBody={len(unstructured_bold_paras)} | SentPerPara=({sent_stats})")
    print(f"  AlDiwanItal={al_diwan_ital} | TerjemahanItal={terj_ital} | HasAbstrak={has_abs} | Membuktikan={membuktikan_cnt}")
    print(f"  Total <w:sdt>={total_sdt} | Mendeley v3={v3_count} | MENDELEY_BIBLIOGRAPHY={has_mb}")
    print(f"  ExternalMetaFlags={len(meta['suspect_flags'])} -> {meta['suspect_flags']}")
    print(f"  PatternChecks={json.dumps(checks)}")

    if check_pages and os.name == "nt":
        ps_cmd = (
            "$w = New-Object -ComObject Word.Application; $w.Visible = $false; "
            f"try {{ $d = $w.Documents.Open('{os.path.abspath(docx_path)}', $false, $true); "
            "Write-Output ('WordPages=' + $d.ComputeStatistics(2)); "
            "Write-Output ('WordContentControls=' + $d.ContentControls.Count); "
            "$d.Close($false) } finally { $w.Quit() }"
        )
        res = subprocess.run(["powershell", "-NoProfile", "-Command", ps_cmd], capture_output=True, text=True)
        print("  Word COM:", " | ".join(ln.strip() for ln in res.stdout.splitlines() if ln.strip()))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auditor higiene, metadata luar, & Word COM untuk manuskrip ilmiah")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("audit", help="Jalankan audit higiene, bold, variasi kalimat, SDT, & metadata pada .docx")
    pa.add_argument("docx_path", help="Path berkas .docx")
    pa.add_argument("--pages", action="store_true", help="Ukur halaman aktual via Microsoft Word COM (Windows)")

    pm = sub.add_parser("check-meta", help="Periksa metadata luar (core.xml, app.xml, custom.xml, hidden Unicode)")
    pm.add_argument("docx_path", help="Path berkas .docx")

    pc = sub.add_parser("clean-meta", help="Bersihkan jejak metadata luar ke berkas .docx baru (melindungi Mendeley)")
    pc.add_argument("docx_path", help="Path berkas .docx sumber")
    pc.add_argument("--output", required=True, help="Path berkas .docx keluaran baru")
    pc.add_argument("--author", default="", help="Nama penulis resmi untuk docProps/core.xml")
    pc.add_argument("--anonymous", action="store_true", help="Kosongkan identitas penulis untuk double-blind review")

    args = ap.parse_args()
    if args.cmd == "audit":
        audit_manuscript(args.docx_path, check_pages=args.pages)
    elif args.cmd == "check-meta":
        check_metadata_cli(args.docx_path)
    elif args.cmd == "clean-meta":
        clean_docx_metadata(args.docx_path, args.output, author=args.author, anonymous=args.anonymous)
