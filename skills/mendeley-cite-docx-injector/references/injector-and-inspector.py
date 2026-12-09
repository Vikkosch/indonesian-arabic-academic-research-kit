#!/usr/bin/env python3
"""
injector-and-inspector.py - Utilitas Inspeksi, Ekstraksi Katalog, Perbaikan Lembaga,
Injeksi Content Control Mendeley Cite v3 (<w:sdt>), Transplantasi word/webextensions/*
Lintas-Template, dan Pembersihan Selektif MENDELEY_BIBLIOGRAPHY pada berkas .docx (v2.0.0).

Dependensi:
  pip install python-docx lxml

Penggunaan CLI:
  python injector-and-inspector.py inspect "dokumen.docx"
  python injector-and-inspector.py migrate-webext "sumber_mendeley.docx" "target_template.docx" --output "hasil_terhubung.docx"
  python injector-and-inspector.py prune-bib "dokumen.docx" --remove "Halliday" --output "dokumen_pruned.docx"
"""

import argparse
import base64
import copy
import json
import os
import random
import re
import sys
import unicodedata
import uuid
import zipfile

from lxml import etree
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

REL_NS = "http://schemas.openxmlformats.org/package/2006/relationships"
CT_NS = "http://schemas.openxmlformats.org/package/2006/content-types"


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
    mengecek keberadaan customXml & word/webextensions, mendeteksi author lembaga terpecah,
    dan mengecek bug suppress-author tanpa nama penulis.
    """
    with zipfile.ZipFile(docx_path) as z:
        names = z.namelist()
        xml_bytes = z.read("word/document.xml")

    custom_xml = [n for n in names if n.startswith("customXml/") and n.endswith(".xml")]
    webext = [n for n in names if n.startswith("word/webextensions/")]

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
    print(f"Office.js bindings: customXml={custom_xml} | webextensions={webext}")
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
    """Mengekstrak kamus referensi {(key, year): {'id': uuid, 'itemData': dict}} dari .docx sumber."""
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


def make_mendeley_sdt(catalog, cite_keys, display_text, mode="parenthetical", rpr_template=None):
    """Membangun elemen OxmlElement <w:sdt> yang kompatibel dengan Mendeley Cite v3."""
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


def migrate_webextensions(source_docx, target_docx, output_docx):
    """
    Menyalin seluruh `word/webextensions/*` (taskpanes.xml, webextension*.xml, _rels)
    dari dokumen sumber ber-Mendeley Cite v3 ke dokumen target (hasil adaptasi template),
    serta mendaftarkan Override di `[Content_Types].xml` dan Relationship di `_rels/.rels`.
    """
    if os.path.abspath(target_docx) == os.path.abspath(output_docx):
        raise ValueError("output_docx harus berbeda dari target_docx.")

    with zipfile.ZipFile(source_docx, "r") as zsrc:
        src_names = zsrc.namelist()
        webext_parts = {n: zsrc.read(n) for n in src_names if n.startswith("word/webextensions/")}
        src_ct_root = etree.fromstring(zsrc.read("[Content_Types].xml"))
        src_rels_root = etree.fromstring(zsrc.read("_rels/.rels"))

    if not webext_parts:
        print("PERINGATAN: Tidak ditemukan word/webextensions/ pada dokumen sumber.")

    webext_overrides = []
    for ov in src_ct_root.findall(f"{{{CT_NS}}}Override"):
        pn = ov.get("PartName", "")
        if pn.startswith("/word/webextensions/"):
            webext_overrides.append((pn, ov.get("ContentType", "")))

    webext_rels = []
    for rel in src_rels_root.findall(f"{{{REL_NS}}}Relationship"):
        tgt = rel.get("Target", "")
        if "webextensions" in tgt:
            webext_rels.append((rel.get("Type", ""), tgt))

    with zipfile.ZipFile(target_docx, "r") as ztgt, zipfile.ZipFile(output_docx, "w", zipfile.ZIP_DEFLATED) as zout:
        tgt_names = set(ztgt.namelist())
        for item in ztgt.infolist():
            name = item.filename
            if name in webext_parts:
                continue
            data = ztgt.read(name)

            if name == "[Content_Types].xml" and webext_overrides:
                ct_root = etree.fromstring(data)
                existing_pn = {ov.get("PartName") for ov in ct_root.findall(f"{{{CT_NS}}}Override")}
                for pn, ctype in webext_overrides:
                    if pn not in existing_pn:
                        el = etree.SubElement(ct_root, f"{{{CT_NS}}}Override")
                        el.set("PartName", pn)
                        el.set("ContentType", ctype)
                data = etree.tostring(ct_root, xml_declaration=True, encoding="UTF-8", standalone="yes")

            elif name == "_rels/.rels" and webext_rels:
                rels_root = etree.fromstring(data)
                existing_tgts = {r.get("Target") for r in rels_root.findall(f"{{{REL_NS}}}Relationship")}
                existing_ids = {r.get("Id") for r in rels_root.findall(f"{{{REL_NS}}}Relationship")}
                next_num = 1
                for rtype, tgt in webext_rels:
                    if tgt not in existing_tgts:
                        while f"rId{next_num}" in existing_ids:
                            next_num += 1
                        rid = f"rId{next_num}"
                        existing_ids.add(rid)
                        el = etree.SubElement(rels_root, f"{{{REL_NS}}}Relationship")
                        el.set("Id", rid)
                        el.set("Type", rtype)
                        el.set("Target", tgt)
                data = etree.tostring(rels_root, xml_declaration=True, encoding="UTF-8", standalone="yes")

            zout.writestr(item, data)

        for wname, wbytes in webext_parts.items():
            zout.writestr(wname, wbytes)

    print("=== TRANSPLANTASI MENDELEY WEBEXTENSIONS SELESAI ===")
    print(f"  Sumber       : {source_docx}")
    print(f"  Target       : {target_docx}")
    print(f"  Output       : {output_docx}")
    print(f"  Parts disalin: {sorted(webext_parts.keys())}")


def prune_bibliography_entries(docx_path, remove_substrings, output_docx):
    """Menghapus entri tertentu secara selektif dari dalam <w:sdt> MENDELEY_BIBLIOGRAPHY."""
    if os.path.abspath(docx_path) == os.path.abspath(output_docx):
        raise ValueError("output_docx harus berbeda dari docx_path.")

    subs = [s.strip().lower() for s in remove_substrings if s.strip()]
    removed = []

    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(output_docx, "w", zipfile.ZIP_DEFLATED) as zout:
        for item in zin.infolist():
            data = zin.read(item.filename)
            if item.filename == "word/document.xml":
                root = etree.fromstring(data)
                for sdt in root.findall(f".//{qn('w:sdt')}"):
                    tag = sdt.find(f"./{qn('w:sdtPr')}/{qn('w:tag')}")
                    if tag is not None and tag.get(qn("w:val")) == "MENDELEY_BIBLIOGRAPHY":
                        content = sdt.find(qn("w:sdtContent"))
                        if content is not None:
                            for p in list(content.findall(qn("w:p"))):
                                txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                                if txt and any(sub in txt.lower() for sub in subs):
                                    removed.append(txt[:90])
                                    content.remove(p)
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
            zout.writestr(item, data)

    print("=== PEMBERSIHAN SELEKTIF MENDELEY_BIBLIOGRAPHY ===")
    print(f"  Output  : {output_docx}")
    print(f"  Dihapus : {len(removed)} entri")
    for r in removed:
        print(f"    - {r}...")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Inspektor, Injektor, & Transplantasi Mendeley Cite v3 (.docx)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pi = sub.add_parser("inspect", help="Inspeksi <w:sdt>, UUID, MENDELEY_BIBLIOGRAPHY, & webextensions")
    pi.add_argument("docx_path")

    pm = sub.add_parser("migrate-webext", help="Salin word/webextensions/* dari sumber Mendeley ke target template")
    pm.add_argument("source_docx")
    pm.add_argument("target_docx")
    pm.add_argument("--output", required=True)

    pp = sub.add_parser("prune-bib", help="Hapus entri tak terpakai secara selektif dari MENDELEY_BIBLIOGRAPHY")
    pp.add_argument("docx_path")
    pp.add_argument("--remove", required=True, help="Substring penanda entri yang dihapus, dipisah koma")
    pp.add_argument("--output", required=True)

    args = ap.parse_args()
    if args.cmd == "inspect":
        inspect_mendeley_sdts(args.docx_path)
    elif args.cmd == "migrate-webext":
        migrate_webextensions(args.source_docx, args.target_docx, args.output)
    elif args.cmd == "prune-bib":
        prune_bibliography_entries(args.docx_path, args.remove.split(","), args.output)
