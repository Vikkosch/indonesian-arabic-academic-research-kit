"""
Utilitas Inspeksi, Ekstraksi Katalog, Perbaikan Lembaga, dan Injeksi
Content Control Mendeley Cite v3 (<w:sdt>) pada berkas .docx.

Dependensi:
  pip install python-docx

Penggunaan CLI:
  python injector-and-inspector.py inspect "dokumen.docx"
"""

import base64
import copy
import json
import random
import re
import sys
import unicodedata
import uuid
import zipfile
from lxml import etree
from docx.oxml import OxmlElement
from docx.oxml.ns import qn


def full_paragraph_text(paragraph):
    """Mengembalikan teks utuh paragraf termasuk teks di dalam <w:sdtContent>."""
    return "".join(t.text or "" for t in paragraph._p.iter(qn("w:t")))


def iter_bibliography_paragraphs(doc):
    """Membaca seluruh entri teks non-kosong di dalam body-level MENDELEY_BIBLIOGRAPHY <w:sdt>."""
    entries = []
    for sdt in doc.element.body.findall(qn("w:sdt")):
        tag = sdt.find(f".//{qn('w:tag')}")
        if tag is not None and tag.get(qn("w:val")) == "MENDELEY_BIBLIOGRAPHY":
            content = sdt.find(qn("w:sdtContent"))
            if content is not None:
                for p in content.findall(qn("w:p")):
                    txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                    if txt:
                        entries.append(txt)
    return entries


def _fold_ascii(text):
    nfkd = unicodedata.normalize("NFKD", text or "")
    s = "".join(ch for ch in nfkd if not unicodedata.combining(ch))
    return re.sub(r"[‘’'ʻʼ`ʿʾ]", "", s).lower()


def decode_mendeley_tag(tag_val):
    """Mendekode nilai <w:tag w:val='MENDELEY_CITATION_v3_...'/> menjadi dict Python."""
    prefix = "MENDELEY_CITATION_v3_"
    if not tag_val.startswith(prefix):
        return None
    b64 = tag_val[len(prefix):]
    b64 += "=" * (-len(b64) % 4)
    return json.loads(base64.b64decode(b64).decode("utf-8"))


def encode_mendeley_tag(payload_dict):
    """Mengenkode dict payload menjadi nilai atribut MENDELEY_CITATION_v3_<base64>."""
    raw = json.dumps(payload_dict, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "MENDELEY_CITATION_v3_" + base64.b64encode(raw).decode("ascii")


def inspect_mendeley_sdts(docx_path):
    """
    Memeriksa seluruh tag Mendeley Cite v3, menghitung entri MENDELEY_BIBLIOGRAPHY,
    mendeteksi author lembaga terpecah, dan mengecek bug suppress-author tanpa nama penulis.
    """
    with zipfile.ZipFile(docx_path) as z:
        xml_bytes = z.read("word/document.xml")

    root = etree.fromstring(xml_bytes)
    all_sdts = root.findall(f".//{qn('w:sdt')}")
    total_sdt = len(all_sdts)

    has_mendeley_bib = False
    mb_entries = []
    v3_count = 0
    items = {}
    broken_authors = []
    missing_author_before_suppress = []

    for sdt in all_sdts:
        tag_el = sdt.find(f"./{qn('w:sdtPr')}/{qn('w:tag')}")
        if tag_el is None:
            continue
        tv = tag_el.get(qn("w:val"), "")
        if tv == "MENDELEY_BIBLIOGRAPHY":
            has_mendeley_bib = True
            content = sdt.find(qn("w:sdtContent"))
            if content is not None:
                for p in content.findall(qn("w:p")):
                    txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                    if txt:
                        mb_entries.append(txt)
            continue

        if not tv.startswith("MENDELEY_CITATION_v3_"):
            continue

        v3_count += 1
        data = decode_mendeley_tag(tv)
        if not data:
            continue

        disp = data.get("manualOverride", {}).get("citeprocText", "")
        mode = data.get("properties", {}).get("mode", "default")
        citems = data.get("citationItems", [])
        is_suppress = (mode == "suppress-author") or any(ci.get("suppress-author") for ci in citems)

        # Cek bug suppress-author: pastikan nama penulis hadir pada teks tepat sebelum <w:sdt>
        if is_suppress:
            parent = sdt.getparent()
            prev_parts = []
            if parent is not None:
                for child in parent:
                    if child is sdt:
                        break
                    prev_parts.append("".join(t.text or "" for t in child.iter(qn("w:t"))))
            prev_text = "".join(prev_parts).strip()
            tail_window = _fold_ascii(prev_text[-80:]) if prev_text else ""
            expected_tokens = []
            for ci in citems:
                for a in ci.get("itemData", {}).get("author", []):
                    fam = a.get("literal") or a.get("family") or ""
                    for tok in re.split(r"[\s\-]+", _fold_ascii(fam)):
                        if len(tok) >= 3 and tok not in ("al", "el", "ibn", "bin", "abu", "van", "der"):
                            expected_tokens.append(tok)
            if expected_tokens and not any(tok in tail_window for tok in expected_tokens):
                missing_author_before_suppress.append((prev_text[-50:], disp, expected_tokens[:4]))

        for ci in citems:
            iid = ci.get("id", "?")
            it = ci.get("itemData", {})
            authors = it.get("author", [])
            yr = str(it.get("issued", {}).get("date-parts", [[""]])[0][0])
            items[iid] = (authors, yr, it.get("title", ""), disp, mode)
            # Deteksi indikasi nama lembaga yang terpecah menjadi given + family
            for a in authors:
                fam = a.get("family", "")
                giv = a.get("given", "")
                if giv and any(tok in (fam + " " + giv).lower() for tok in ["majma", "lughah", "kementerian", "ministry", "institute", "universitas"]):
                    broken_authors.append((iid, giv, fam, it.get("title", "")))

    print(f"File: {docx_path}")
    print(
        f"Total <w:sdt>: {total_sdt} | Mendeley v3 tags: {v3_count} | "
        f"MENDELEY_BIBLIOGRAPHY: {has_mendeley_bib} ({len(mb_entries)} entries) | "
        f"Unique UUIDs: {len(items)} | missing_author_before_suppress: {len(missing_author_before_suppress)}"
    )
    for iid, (authors, yr, title, disp, mode) in items.items():
        auth_disp = [a.get("literal") or f"{a.get('family', '')}, {a.get('given', '')}".strip(", ") for a in authors]
        print(f"  - {auth_disp} ({yr}) | uuid={iid} | mode={mode} | cite='{disp}'")
    if broken_authors:
        print("\nPERINGATAN - Dugaan Author Lembaga Terpecah:")
        for b in broken_authors:
            print(f"  * uuid={b[0]} | given='{b[1]}' | family='{b[2]}' | title={b[3][:50]}")
    if missing_author_before_suppress:
        print("\nPERINGATAN - Bug suppress-author Tanpa Nama Penulis di Teks Sebelum <w:sdt>:")
        for prev_tail, disp, toks in missing_author_before_suppress:
            print(f"  * prev='...{prev_tail}' | sdt='{disp}' | expected_any={toks}")


def extract_mendeley_catalog(docx_path, institution_fixes=None):
    """
    Mengekstrak kamus referensi {(key, year): {'id': uuid, 'itemData': dict}}
    dari tag MENDELEY_CITATION_v3 yang sudah ada di dokumen sumber.
    institution_fixes: dict opsional {title_substring: 'Nama Lembaga Resmi'}
    """
    catalog = {}
    institution_fixes = institution_fixes or {}

    with zipfile.ZipFile(docx_path) as z:
        xml_str = z.read("word/document.xml").decode("utf-8", errors="replace")

    for tv in re.findall(r'<w:tag w:val="(MENDELEY_CITATION_v3_[^"]+)"', xml_str):
        data = decode_mendeley_tag(tv)
        if not data:
            continue
        for ci in data.get("citationItems", []):
            iid = ci.get("id")
            it = copy.deepcopy(ci.get("itemData", {}))
            if not iid or not it:
                continue
            title = it.get("title", "")
            yr = str(it.get("issued", {}).get("date-parts", [[""]])[0][0])

            # Terapkan perbaikan author lembaga jika cocok dengan substring judul
            fixed_inst = None
            for sub, inst_name in institution_fixes.items():
                if sub.lower() in title.lower():
                    fixed_inst = inst_name
                    break
            if fixed_inst:
                it["author"] = [{"literal": fixed_inst}]
                key = (fixed_inst, yr)
            else:
                authors = it.get("author", [])
                fam = (authors[0].get("literal") or authors[0].get("family", "")) if authors else ""
                key = (fam, yr)

            catalog[key] = {"id": iid, "itemData": it}
    return catalog


def make_mendeley_sdt(
    catalog,
    cite_keys,
    display_text,
    mode="parenthetical",
    rpr_template=None,
):
    """
    Membangun elemen OxmlElement <w:sdt> yang kompatibel dengan Mendeley Cite v3.
    Parameter:
      - catalog      : hasil extract_mendeley_catalog()
      - cite_keys    : list tuple [(key, year), ...] yang tersedia di catalog
      - display_text : teks sitasi yang tampak di Word, misal '(Ullmann, 1962)'
      - mode         : 'parenthetical' | 'composite' | 'suppress-author' | 'author-only'
      - rpr_template : elemen <w:rPr> yang disalin dari paragraf dokumen asli
    """
    citation_items = []
    for k in cite_keys:
        if k not in catalog:
            raise KeyError(
                f"Referensi {k} belum memiliki UUID di dokumen sumber. "
                "Sisipkan sekali lewat add-in Mendeley Cite atau biarkan sebagai teks biasa."
            )
        entry = catalog[k]
        citation_items.append({
            "id": entry["id"],
            "itemData": entry["itemData"],
            "isTemporary": False,
            "suppress-author": (mode == "suppress-author"),
            "composite": (mode == "composite"),
            "author-only": (mode == "author-only"),
        })

    props = {"noteIndex": 0}
    if mode in ("composite", "suppress-author", "author-only"):
        props["mode"] = mode

    citeproc_text = display_text.replace("&", "&#38;")
    payload = {
        "citationID": f"MENDELEY_CITATION_{uuid.uuid4()}",
        "properties": props,
        "isEdited": False,
        "manualOverride": {
            "isManuallyOverridden": False,
            "citeprocText": citeproc_text,
            "manualOverrideText": "",
        },
        "citationItems": citation_items,
    }

    sdt = OxmlElement("w:sdt")
    sdtPr = OxmlElement("w:sdtPr")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "000000")
    rPr.append(color)
    sdtPr.append(rPr)

    tag = OxmlElement("w:tag")
    tag.set(qn("w:val"), encode_mendeley_tag(payload))
    sdtPr.append(tag)

    wid = OxmlElement("w:id")
    wid.set(qn("w:val"), str(random.randint(100000000, 1999999999)))
    sdtPr.append(wid)

    ph = OxmlElement("w:placeholder")
    dp = OxmlElement("w:docPart")
    dp.set(qn("w:val"), f"DefaultPlaceholder_-{random.randint(100000000, 1999999999)}")
    ph.append(dp)
    sdtPr.append(ph)
    sdt.append(sdtPr)

    sdtContent = OxmlElement("w:sdtContent")
    r = OxmlElement("w:r")
    rrpr = OxmlElement("w:rPr")
    if rpr_template is not None:
        for child in rpr_template:
            rrpr.append(copy.deepcopy(child))
    else:
        rFonts = OxmlElement("w:rFonts")
        rFonts.set(qn("w:ascii"), "Times New Roman")
        rFonts.set(qn("w:hAnsi"), "Times New Roman")
        rFonts.set(qn("w:cs"), "Times New Roman")
        sz = OxmlElement("w:sz")
        sz.set(qn("w:val"), "24")
        szCs = OxmlElement("w:szCs")
        szCs.set(qn("w:val"), "24")
        rrpr.extend([rFonts, sz, szCs])
    r.append(rrpr)

    t = OxmlElement("w:t")
    if display_text.startswith(" ") or display_text.endswith(" "):
        t.set(qn("xml:space"), "preserve")
    t.text = display_text
    r.append(t)
    sdtContent.append(r)
    sdt.append(sdtContent)
    return sdt


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "inspect":
        inspect_mendeley_sdts(sys.argv[2])
    else:
        print("Penggunaan: python injector-and-inspector.py inspect <path_docx>")
