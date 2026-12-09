#!/usr/bin/env python3
"""
run_all_tests.py - Suite Uji Otomatis Deterministik untuk Seluruh Skrip Plugin v2.0.0.

Membangun berkas .docx, .ris, .bib, dan .txt sintetis di dalam TemporaryDirectory (otomatis
dibersihkan setelah selesai) untuk menguji seluruh 10 skenario pada tests/SCENARIOS.md
tanpa menyentuh data pribadi dan tanpa ketergantungan jaringan internet.

Penggunaan:
  python tests/run_all_tests.py
"""

import base64
import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
import zipfile

from docx import Document
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt
from lxml import etree

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PIPE_DIR = os.path.join(ROOT, "skills", "arabic-academic-article-pipeline", "references")
BIB_DIR = os.path.join(ROOT, "skills", "bib-ris-reference-auditor", "references")
MEND_DIR = os.path.join(ROOT, "skills", "mendeley-cite-docx-injector", "references")
SINTA_DIR = os.path.join(ROOT, "skills", "ojs-sinta-journal-finder", "references")
TPL_DIR = os.path.join(ROOT, "skills", "journal-template-adapter", "references")
SCRIPTS_DIR = os.path.join(ROOT, "scripts")

for d in (PIPE_DIR, BIB_DIR, MEND_DIR, SINTA_DIR, TPL_DIR, SCRIPTS_DIR):
    if d not in sys.path:
        sys.path.insert(0, d)

import manuscript_sections as ms  # noqa: E402
import docx_prose_metrics as dpm  # noqa: E402
import docx_preservation_validator as dpv  # noqa: E402
import arabic_corpus_scanner as acs  # noqa: E402
import bib_ris_auditor as bra  # noqa: E402
import ojs_sinta_verifier as osv  # noqa: E402
import ooxml_template_merger as otm  # noqa: E402
import strict_font_gate as sfg  # noqa: E402
import house_style_checker as hsc  # noqa: E402


def _add_mendeley_sdt(paragraph, uuid_str, fam, yr, disp):
    payload = {
        "citationID": f"MENDELEY_CITATION_{uuid_str}",
        "properties": {"noteIndex": 0},
        "isEdited": False,
        "manualOverride": {"isManuallyOverridden": False, "citeprocText": disp, "manualOverrideText": ""},
        "citationItems": [{
            "id": uuid_str,
            "itemData": {
                "type": "book",
                "id": uuid_str,
                "title": "Sample Reference",
                "author": [{"family": fam, "given": "A."}],
                "issued": {"date-parts": [[yr]]},
            },
            "isTemporary": False,
            "suppress-author": False,
            "composite": False,
            "author-only": False,
        }],
    }
    raw = json.dumps(payload, separators=(",", ":")).encode("utf-8")
    tag_val = "MENDELEY_CITATION_v3_" + base64.b64encode(raw).decode("ascii")
    sdt = OxmlElement("w:sdt")
    sdtPr = OxmlElement("w:sdtPr")
    tag = OxmlElement("w:tag")
    tag.set(qn("w:val"), tag_val)
    sdtPr.append(tag)
    sdt.append(sdtPr)
    content = OxmlElement("w:sdtContent")
    r = OxmlElement("w:r")
    t = OxmlElement("w:t")
    t.text = disp
    r.append(t)
    content.append(r)
    sdt.append(content)
    paragraph._p.append(sdt)


def _add_mendeley_bib(doc, entries):
    sdt = OxmlElement("w:sdt")
    sdtPr = OxmlElement("w:sdtPr")
    tag = OxmlElement("w:tag")
    tag.set(qn("w:val"), "MENDELEY_BIBLIOGRAPHY")
    sdtPr.append(tag)
    sdt.append(sdtPr)
    content = OxmlElement("w:sdtContent")
    for text in entries:
        p = OxmlElement("w:p")
        r = OxmlElement("w:r")
        t = OxmlElement("w:t")
        t.text = text
        r.append(t)
        p.append(r)
        content.append(p)
    sdt.append(content)
    doc.element.body.append(sdt)


def _inject_fake_webextensions(docx_path):
    tmp = docx_path + ".tmp"
    with zipfile.ZipFile(docx_path, "r") as zin, zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED) as zout:
        existing = set(zin.namelist())
        for item in zin.infolist():
            if item.filename in ("word/webextensions/taskpanes.xml", "customXml/item1.xml"):
                continue
            data = zin.read(item.filename)
            if item.filename == "[Content_Types].xml":
                root = etree.fromstring(data)
                ns = "http://schemas.openxmlformats.org/package/2006/content-types"
                if not any(el.get("PartName") == "/word/webextensions/taskpanes.xml" for el in root.findall(f"{{{ns}}}Override")):
                    ov = etree.SubElement(root, f"{{{ns}}}Override")
                    ov.set("PartName", "/word/webextensions/taskpanes.xml")
                    ov.set("ContentType", "application/vnd.ms-office.webextensiontaskpanes+xml")
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
            elif item.filename == "_rels/.rels":
                root = etree.fromstring(data)
                ns = "http://schemas.openxmlformats.org/package/2006/relationships"
                if not any(el.get("Target") == "word/webextensions/taskpanes.xml" for el in root.findall(f"{{{ns}}}Relationship")):
                    rel = etree.SubElement(root, f"{{{ns}}}Relationship")
                    rel.set("Id", "rId99")
                    rel.set("Type", "http://schemas.microsoft.com/office/2011/relationships/webextensiontaskpanes")
                    rel.set("Target", "word/webextensions/taskpanes.xml")
                data = etree.tostring(root, xml_declaration=True, encoding="UTF-8", standalone="yes")
            zout.writestr(item, data)
        zout.writestr("word/webextensions/taskpanes.xml", b"<wetp:taskpanes xmlns:wetp='http://schemas.microsoft.com/office/webextensions/taskpanes/2010/11'/>")
        zout.writestr("customXml/item1.xml", b"<mendeley/>")
    os.replace(tmp, docx_path)


def _build_sample_article(path, include_flaws=False):
    doc = Document()
    doc.add_paragraph("Analisis Pola Repetisi Leksikal dalam Pidato Resmi Berbahasa Arab")
    doc.add_paragraph("Peneliti Satu")
    doc.add_paragraph("Universitas Contoh, Kota Contoh")
    doc.add_heading("ABSTRAK", level=1)
    if include_flaws:
        doc.add_paragraph(
            "Penelitian ini mengkaji 99% pola repetisi pada korpus pidato Arab modern menggunakan kerangka teori stilistika. "
            "Hasil temuan mengindikasikan distribusi terstruktur pada pembukaan segmen pidato resmi."
        )
        doc.add_paragraph("Kata Kunci: repetisi leksikal, stilistika fiktif")
    else:
        doc.add_paragraph(
            "Penelitian ini mengkaji 36 kemunculan pola repetisi leksikal pada enam pidato resmi berbahasa Arab. "
            "Analisis deskriptif memperlihatkan bahwa pengulangan terpusat pada pembukaan segmen dan seruan kebijakan."
        )
        doc.add_paragraph("Kata Kunci: repetisi leksikal, pidato resmi")

    doc.add_heading("A. PENDAHULUAN", level=1)
    if include_flaws:
        doc.add_paragraph(
            "Mengapa pengulangan kata muncul berulang kali? Dalam penelitian ini menunjukkan bahwa "
            "analisa korpus sangat penting — termasuk otentik dan resiko — serta «kutipan» (Das Sein). "
            "Meskipun akurasinya tinggi, tetapi data ini bukan berarti tanpa celah. Menurut Ahmad et al. metode ini bagus."
        )
        doc.add_paragraph(
            "Pengulangan kata kunci mengikat wacana pidato publik secara konsisten di seluruh segmen utama korpus."
        )
    else:
        p1 = doc.add_paragraph(
            "Dalam wacana politik modern, pengulangan kata kerap dipandang sekadar hiasan retorika belaka. "
            "Data pidato resmi justru menunjukkan fungsi struktural yang terukur, sebab pembicara memakai seruan "
            "berulang untuk menandai peralihan topik sekaligus menjaga perhatian khalayak luas "
        )
        _add_mendeley_sdt(p1, "11111111-1111-1111-1111-111111111111", "Keraf", 2006, "(Keraf, 2006)")
        p1.add_run(". Kajian sebelumnya telah memetakan majas umum, tetapi belum merinci pola sebaran 36 kemunculan seruan tersebut.")

    doc.add_heading("B. METODE PENELITIAN", level=1)
    doc.add_paragraph(
        "Penelitian ini menerapkan rancangan kualitatif deskriptif berbasis studi teks tertulis atas enam naskah pidato resmi. "
        "Data dikumpulkan melalui metode simak dengan teknik simak bebas libat cakap, lalu dipilah menurut batas sintaksis klausa. "
        "Rentang angka 190–250 kata dipakai untuk menjaga kepadatan abstrak, sedangkan kata ulang seperti rata-rata tetap baku."
    )

    doc.add_heading("C. HASIL DAN PEMBAHASAN", level=1)
    doc.add_paragraph(
        "Keseluruhan korpus memuat 36 kemunculan seruan pembuka dan sekitar 40% di antaranya berada pada awal segmen kebijakan. "
        "Sebaran tersebut tidak menunjukkan pola acak dan mengindikasikan kendali struktur wacana yang terencana secara tekstual."
    )
    doc.add_paragraph("شعبي العزيز، إن الحفاظ على الماء واجب وطني.")
    doc.add_paragraph("Terjemahan: Wahai rakyatku yang terkasih, sesungguhnya menjaga air adalah kewajiban nasional.")

    doc.add_heading("Pembahasan", level=2)
    if include_flaws:
        doc.add_paragraph(
            "Menurut Ahmad (2024), repetisi memperkuat persuasi pidato politik. "
            "Pengulangan kata kunci mengikat wacana pidato publik secara konsisten di seluruh segmen utama korpus. "
            "Sebarannya tampak pada tabel di bawah ini."
        )
    else:
        doc.add_paragraph(
            "Temuan analisis memperlihatkan pembagian peran antara pengulangan pembuka segmen dan penegasan seruan akhir. "
            "Pola tersebut sejalan dengan pengamatan studi stilistika sebelumnya bahwa repetisi leksikal memperkuat kohesi pidato resmi."
        )

    doc.add_heading("D. KESIMPULAN", level=1)
    if include_flaws:
        doc.add_paragraph("Simpulan ini merangkum seluruh temuan serta merujuk studi baru (Baru, 2026) tanpa data tambahan.")
    else:
        doc.add_paragraph(
            "Analisis terhadap 36 kemunculan seruan pada korpus pidato resmi memperlihatkan pola pengulangan yang konsisten. "
            "Keterbatasan kajian ini terletak pada cakupan enam naskah, sehingga riset lanjutan dapat memperluas perbandingan lintas dekade."
        )

    doc.add_heading("DAFTAR PUSTAKA", level=1)
    _add_mendeley_bib(doc, [
        "Keraf, G. (2006). Diksi dan gaya bahasa. Gramedia Pustaka Utama.",
        "Halliday, M. A. K., & Hasan, R. (1976). Cohesion in English. Longman.",
    ])
    doc.save(path)
    _inject_fake_webextensions(path)


class TestPluginKitV2(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="kit_test_")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_01_wordcount_and_sections(self):
        p = os.path.join(self.tmp, "clean.docx")
        _build_sample_article(p, include_flaws=False)
        doc = Document(p)
        secs, heads = ms.split_sections(doc)
        head_keys = [k for k, _ in heads]
        for req in ("abstrak", "pendahuluan", "metode", "hasil_pembahasan", "kesimpulan", "daftar_pustaka"):
            self.assertIn(req, head_keys)
        # Cek token Arab terhitung terpisah
        ar_total, ar_cnt = ms.count_words("شعبي العزيز، إن الحفاظ على الماء واجب وطني.")
        self.assertGreaterEqual(ar_cnt, 7)
        # Cek subperintah CLI wordcount berjalan tanpa error
        cmd = [sys.executable, os.path.join(PIPE_DIR, "docx-builder-and-word-audit.py"), "wordcount", p, "--target", "5000", "--scope", "body", "--min", "3000", "--max", "8000"]
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("TOTAL LINGKUP", res.stdout)

    def test_02_prose_metrics_catches_flaws_and_protects_clean_features(self):
        p_flaw = os.path.join(self.tmp, "flaw.docx")
        _build_sample_article(p_flaw, include_flaws=True)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = dpm.run(p_flaw, preset="akademik", per_section=True, as_json=True)
        self.assertEqual(rc, 0)
        data = json.loads(buf.getvalue())["overall"]
        self.assertGreaterEqual(data["dash"], 1)
        self.assertGreaterEqual(data["guillemet"], 2)
        self.assertGreaterEqual(data["sangkal"], 1)
        self.assertGreaterEqual(len(data["kaidah"]["subjek_hilang"]), 1)
        self.assertGreaterEqual(len(data["kaidah"]["konjungsi_ganda"]), 1)
        self.assertGreaterEqual(len(data["kaidah"]["tidak_baku"]), 3)
        self.assertGreaterEqual(len(data["kaidah"]["et_al_non_sitasi"]), 1)
        self.assertGreaterEqual(len(data["kaidah"]["label_das_mentah"]), 1)
        self.assertGreaterEqual(len(data["kaidah"]["tanya_pembuka_pendahuluan"]), 1)
        self.assertGreaterEqual(len(data["kaidah"]["rujukan_spasial"]), 1)

        # File bersih: rentang angka 190–250 dan kata ulang rata-rata TIDAK dihitung pelanggaran dash
        p_clean = os.path.join(self.tmp, "clean.docx")
        _build_sample_article(p_clean, include_flaws=False)
        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            dpm.run(p_clean, preset="akademik", as_json=True)
        d2 = json.loads(buf2.getvalue())["overall"]
        self.assertEqual(d2["dash"], 0)
        self.assertEqual(d2["en_rentang"], 1)
        self.assertEqual(d2["guillemet"], 0)
        self.assertEqual(len(d2["kaidah"]["tidak_baku"]), 0)

    def test_03_consistency_catches_all_five_issues(self):
        p = os.path.join(self.tmp, "flaw.docx")
        _build_sample_article(p, include_flaws=True)
        cmd = [sys.executable, os.path.join(PIPE_DIR, "docx-builder-and-word-audit.py"), "consistency", p]
        res = subprocess.run(cmd, capture_output=True, text=True)
        self.assertEqual(res.returncode, 0, res.stderr)
        out = res.stdout
        self.assertIn("99%", out)
        self.assertIn("stilistika fiktif", out)
        self.assertIn("Baru 2026", out)
        self.assertIn("Pasangan kalimat sangat mirip", out)
        self.assertIn("kalimat pertama langsung bersitasi", out)

    def test_04_preservation_validator_blocks_sdt_arabic_and_warns_claim_shifts(self):
        before = os.path.join(self.tmp, "before.docx")
        after = os.path.join(self.tmp, "after.docx")
        diff_out = os.path.join(self.tmp, "diff.json")
        _build_sample_article(before, include_flaws=False)

        # Buat versi after yang merusak <w:sdt>, mengubah Arab, membalik negasi, menaikkan kepastian, hapus 'sekitar'
        doc = Document(before)
        for p in doc.paragraphs:
            if "sekitar 40%" in p.text:
                p.text = (
                    "Keseluruhan korpus memuat 36 kemunculan seruan pembuka dan 40% di antaranya berada pada awal segmen kebijakan. "
                    "Sebaran tersebut menunjukkan pola acak dan membuktikan secara mutlak kendali struktur wacana yang terencana secara tekstual."
                )
            elif "شعبي العزيز" in p.text:
                p.text = "شعبي الكريم، إن الحفاظ على الماء واجب وطني."
            elif "wacana politik modern" in p.text:
                # Hapus anak <w:sdt>
                for sdt in list(p._p.findall(qn("w:sdt"))):
                    p._p.remove(sdt)
        doc.save(after)

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = dpv.validate_preservation(before, after, residual_policy="warn", diff_json=diff_out)
        self.assertEqual(rc, 1)
        report = json.loads(open(diff_out, encoding="utf-8").read())
        hard_joined = " ".join(report["hard_errors"])
        adv_codes = [a["code"] for a in report["advisories"]]
        self.assertIn("mendeley-sdt-lost", hard_joined)
        self.assertIn("arabic-verbatim-changed", hard_joined)
        self.assertTrue(any("negation-" in c for c in adv_codes), adv_codes)
        self.assertTrue(any("certainty-shifted-up" in c or "absolute-claim-added" in c for c in adv_codes), adv_codes)
        self.assertIn("approximation-dropped", adv_codes)

    def test_05_arabic_corpus_scanner_u060c_and_rawi(self):
        corpus = os.path.join(self.tmp, "korpus.txt")
        with open(corpus, "w", encoding="utf-8") as fh:
            fh.write("إن الماء، والماء، للماء أساس الحياة المائية.\n")
        toks = acs.tokenize_arabic("إن الماء، والماء، للماء أساس الحياة المائية.")
        self.assertIn("الماء", toks)
        self.assertEqual(sum(1 for t in toks if t == "الماء"), 1)
        self.assertEqual(sum(1 for t in toks if "الماء" in acs.strip_single_proclitic(t)), 3)
        # المائية (afiks nisbah) tidak boleh terhitung sebagai الماء
        self.assertNotIn("الماء", acs.strip_single_proclitic("المائية"))

        poem = os.path.join(self.tmp, "puisi.txt")
        with open(poem, "w", encoding="utf-8") as fh:
            fh.write("قفا نبك من ذكرى حبيب ومنزل\nسقط اللوى بين الدخول فحومل\nألا عم صباحا أيها الطلل البالي\n")
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            acs.cmd_rawi(poem)
        self.assertIn("Pengecualian non-dominan=1", buf.getvalue())

    def test_06_bib_ris_edition_20_brace_balance_dedup_and_subset(self):
        ref_dir = os.path.join(self.tmp, "refs")
        os.makedirs(ref_dir)
        f1 = os.path.join(ref_dir, "2006 - Keraf.pdf")
        f2 = os.path.join(ref_dir, "2006 - Keraf copy.pdf")
        f3 = os.path.join(ref_dir, "2006 - Keraf.txt")
        with open(f1, "wb") as fh:
            fh.write(b"%PDF-1.4 duplicate content")
        shutil.copy2(f1, f2)
        with open(f3, "w", encoding="utf-8") as fh:
            fh.write("full text archive")

        bib_path = os.path.join(ref_dir, "test.bib")
        with open(bib_path, "w", encoding="utf-8") as fh:
            fh.write(
                "@book{Keraf2006,\n"
                "  author = {Keraf, Gorys},\n"
                "  title = {Diksi dan Gaya Bahasa},\n"
                "  edition = {Edisi yang Diperbarui, Cet. 16},\n"
                "  year = {2006},\n"
                f"  file = {{{f1.replace(os.sep, '/')}}},\n"
                "}\n\n"
                "@article{Broken2025,\n"
                "  author = {Penulis, Uji},\n"
                "  title = {Relasi Semantik Tad}a>dd},\n"
                "  year = {2025},\n"
                "}\n"
            )
        ris_path = os.path.join(ref_dir, "test.ris")
        with open(ris_path, "w", encoding="utf-8") as fh:
            fh.write(
                "TY  - BOOK\nID  - Keraf2006\nTI  - Diksi dan Gaya Bahasa\nAU  - Keraf, Gorys\n"
                "ET  - Edisi yang Diperbarui, Cet. 16\nPY  - 2006\n"
                f"L1  - {f1}\nER  -\n"
            )

        entries, syn_errs = bra.parse_bib(bib_path)
        self.assertEqual(len(entries), 2)
        self.assertGreaterEqual(len(syn_errs), 1)

        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            bra.audit_all(ref_dir, ris_path=ris_path, bib_path=bib_path)
        out = buf.getvalue()
        self.assertIn("ET > 20 char (bug Mendeley): 1", out)
        self.assertIn("edition > 20 char (Mendeley): 1", out)
        self.assertIn("Galat sintaks kurung BibTeX : 1", out)

        buf_d = io.StringIO()
        with contextlib.redirect_stdout(buf_d):
            bra.cmd_dedup(ref_dir)
        self.assertIn("Duplikat biner identik (SHA-256)   : 1", buf_d.getvalue())
        self.assertIn("[DIFF-EXT OK]", buf_d.getvalue())

        out_pref = os.path.join(self.tmp, "subset_out")
        buf_s = io.StringIO()
        with contextlib.redirect_stdout(buf_s):
            bra.cmd_subset(ris_path, bib_path, "Keraf2006", out_pref)
        self.assertTrue(os.path.isfile(out_pref + ".ris"))
        self.assertTrue(os.path.isfile(out_pref + ".bib"))
        self.assertEqual(len(bra.parse_ris(out_pref + ".ris")), 1)

    def test_07_mendeley_migrate_webext_and_prune_bib(self):
        src = os.path.join(self.tmp, "src.docx")
        tgt = os.path.join(self.tmp, "tgt.docx")
        merged = os.path.join(self.tmp, "merged.docx")
        pruned = os.path.join(self.tmp, "pruned.docx")
        _build_sample_article(src, include_flaws=False)
        Document().save(tgt)

        cmd_m = [sys.executable, os.path.join(MEND_DIR, "injector-and-inspector.py"), "migrate-webext", src, tgt, "--output", merged]
        self.assertEqual(subprocess.run(cmd_m, capture_output=True).returncode, 0)
        with zipfile.ZipFile(merged) as z:
            self.assertIn("word/webextensions/taskpanes.xml", z.namelist())
            self.assertIn("webextensions/taskpanes.xml", z.read("[Content_Types].xml").decode("utf-8"))
            self.assertIn("webextensions/taskpanes.xml", z.read("_rels/.rels").decode("utf-8"))

        cmd_p = [sys.executable, os.path.join(MEND_DIR, "injector-and-inspector.py"), "prune-bib", src, "--remove", "Halliday", "--output", pruned]
        self.assertEqual(subprocess.run(cmd_p, capture_output=True).returncode, 0)
        res_i = subprocess.run([sys.executable, os.path.join(MEND_DIR, "injector-and-inspector.py"), "inspect", pruned], capture_output=True, text=True)
        self.assertIn("MENDELEY_BIBLIOGRAPHY: True (1 entries)", res_i.stdout)

    def test_08_sinta_strict_match_prevents_substring_bug(self):
        ok_bad, _, _ = osv.match_sinta_candidate("Quality", [], "Gender Equality: International Journal of Child and Gender Studies", "S2 Accredited 2461-1468")
        self.assertFalse(ok_bad, "Bug substring Quality -> Gender Equality HARUS ditolak!")

        ok_issn, reason_issn, _ = osv.match_sinta_candidate("Nama Berbeda", ["2798-1234"], "Kalimatuna: Journal of Arabic Research", "E-ISSN: 2798-1234 S4 Accredited")
        self.assertTrue(ok_issn)
        self.assertIn("EXACT_ISSN", reason_issn)

        ok_title, reason_t, _ = osv.match_sinta_candidate("Kalimatuna", [], "Kalimatuna: Journal of Arabic Research", "S4 Accredited")
        self.assertTrue(ok_title)
        self.assertIn("EXACT_MAIN_TITLE", reason_t)

    def test_09_template_merger_strict_font_gate_and_clean_meta(self):
        p = os.path.join(self.tmp, "tpl_bad.docx")
        p_fix = os.path.join(self.tmp, "tpl_fix.docx")
        p_yr = os.path.join(self.tmp, "tpl_yr.docx")
        p_clean = os.path.join(self.tmp, "tpl_clean.docx")
        profile = os.path.join(ROOT, "examples", "house-style", "jurnal-b5-bellmt.example.json")

        doc = Document()
        sec = doc.sections[0]
        sec.page_width = Cm(18.2)
        sec.page_height = Cm(25.7)
        # Header dengan tahun terpecah lintas run ('202' + '4')
        hp = sec.header.paragraphs[0]
        hp.add_run("Jurnal Contoh Vol. 3 No. 1, 202")
        hp.add_run("4")

        def _add(txt, font, pt, bold=False):
            par = doc.add_paragraph()
            r = par.add_run(txt)
            r.font.name = font
            r.font.size = Pt(pt)
            r.bold = bold
            return par

        _add("Judul Artikel Contoh Maksimal Dua Belas Kata", "Bell MT", 14, bold=True)
        _add("Penulis Satu", "Bell MT", 12, bold=True)
        _add("Universitas Contoh, Kota Contoh", "Bell MT", 11)
        # Run Arab dengan koma Latin di dalam & ukuran salah (15 pt, Bell MT) + karakter tersembunyi U+200B
        par_ar = doc.add_paragraph()
        r_lat = par_ar.add_run("Contoh kata kunci\u200B meliputi ")
        r_lat.font.name = "Bell MT"
        r_lat.font.size = Pt(12)
        r_ar = par_ar.add_run("الماء, الوطن")
        r_ar.font.name = "Bell MT"
        r_ar.font.size = Pt(15)

        doc.save(p)
        _inject_fake_webextensions(p)

        # Sebelum perbaikan: strict_font_gate harus FAIL (exit 1)
        buf1 = io.StringIO()
        with contextlib.redirect_stdout(buf1):
            rc_bad = sfg.run_strict_font_gate(p, profile)
        self.assertEqual(rc_bad, 1)

        # Perbaiki ukuran 15->12 lalu jalankan fix-runs & patch-year & clean-meta
        d2 = Document(p)
        for r in d2.paragraphs[-1].runs:
            r.font.size = Pt(12)
        st = otm.apply_glyph_fallback(d2, latin_font="Bell MT", fallback_font="Times New Roman", body_pt=12)
        self.assertGreaterEqual(st["comma_splits"], 1)
        self.assertGreaterEqual(st["fallback_runs"], 2)
        d2.save(p_fix)
        _inject_fake_webextensions(p_fix)

        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            rc_ok = sfg.run_strict_font_gate(p_fix, profile)
        self.assertEqual(rc_ok, 0, buf2.getvalue())

        otm.patch_header_year_zip(p_fix, 2024, 2026, p_yr)
        with zipfile.ZipFile(p_yr) as z:
            self.assertIn("2026", z.read("word/header1.xml").decode("utf-8"))

        cmd_cm = [sys.executable, os.path.join(PIPE_DIR, "docx-builder-and-word-audit.py"), "clean-meta", p_yr, "--output", p_clean, "--author", "Peneliti Uji"]
        self.assertEqual(subprocess.run(cmd_cm, capture_output=True).returncode, 0)
        cmd_chk = [sys.executable, os.path.join(PIPE_DIR, "docx-builder-and-word-audit.py"), "check-meta", p_clean]
        chk_res = subprocess.run(cmd_chk, capture_output=True, text=True)
        self.assertIn("Temuan Jejak Luar : 0 -> []", chk_res.stdout)
        with zipfile.ZipFile(p_clean) as z:
            self.assertIn("customXml/item1.xml", z.namelist())
            self.assertIn("word/webextensions/taskpanes.xml", z.namelist())

    def test_10_house_style_checker(self):
        p_clean = os.path.join(self.tmp, "hs_clean.docx")
        p_flaw = os.path.join(self.tmp, "hs_flaw.docx")
        _build_sample_article(p_clean, include_flaws=False)
        _build_sample_article(p_flaw, include_flaws=True)
        style_id = os.path.join(ROOT, "examples", "house-style", "jurnal-sinta-id.json")

        buf1 = io.StringIO()
        with contextlib.redirect_stdout(buf1):
            rc_clean = hsc.check_house_style(p_clean, style_id)
        self.assertEqual(rc_clean, 0, buf1.getvalue())

        buf2 = io.StringIO()
        with contextlib.redirect_stdout(buf2):
            rc_flaw = hsc.check_house_style(p_flaw, style_id)
        self.assertEqual(rc_flaw, 1, buf2.getvalue())


if __name__ == "__main__":
    loader = unittest.TestLoader()
    suite = loader.loadTestsFromTestCase(TestPluginKitV2)
    runner = unittest.TextTestRunner(verbosity=2)
    result = runner.run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
