---
name: journal-template-adapter
description: >-
  Forensically inspect target journal .docx templates against 2-3 recently
  published PDF articles from the same journal to resolve web-vs-template
  conflicts (citation style, paper size like B5/A4, non-Arabic Latin fonts like
  Bell MT, Arabic fallback fonts, affiliation format, subheading hierarchy),
  perform shell-based OOXML adaptation preserving Mendeley Cite v3 <w:sdt> and
  word/webextensions/*, enforce strict run-by-run font-size gating, verify via
  Word COM page mapping, and audit OJS pre-submission forms before clicking Submit.
---

# Journal Template Adapter & OJS Pre-Submission Pipeline

Skill ini membakukan proses mengadaptasi naskah ilmiah `.docx` ke **template resmi jurnal target** tanpa merusak integrasi **Mendeley Cite v3**, tanpa kebocoran ukuran/jenis font, tanpa konflik aturan web vs. template lama, dan ditutup dengan audit form OJS sebelum penulis menekan tombol *Submit*.

---

## 1. Alur Kerja 4 Tahap (Forensik -> Shell Merge -> Strict Gate -> OJS Check)

### Tahap 1 (WAJIB): Forensik Template `.docx` vs. 2–3 PDF Artikel Terbitan Terbaru Jurnal
Jangan pernah percaya 100% hanya pada teks instruksi di dalam berkas `.docx` template! Banyak jurnal memperbarui pedoman web OJS (mis. beralih dari *Chicago Footnote* ke *APA 7 In-Text*) sementara file template `.docx`-nya masih edisi 1–2 tahun sebelumnya.
```bash
# Inspeksi template .docx jurnal target
python references/journal_template_inspector.py inspect-docx "template_jurnal.docx"

# Inspeksi 2-3 PDF edisi terbaru jurnal target (font Latin vs Arab, APA vs Footnote, ukuran kertas cm, afiliasi)
python references/journal_template_inspector.py inspect-pdfs "folder_pdf_terbitan_terbaru/"
```
Selesaikan secara eksplisit seluruh konflik sebelum merakit: ukuran kertas (`A4` vs `JIS B5`), margin, batas kata judul & abstrak (monolingual vs bilingual), gaya sitasi aktual (`APA 7` vs `Chicago Footnote`), format afiliasi (`Institusi, Kota` vs prodi/fakultas), hierarki subjudul (Tingkat-2 `Bold` vs Tingkat-3 `Bold Italic`), serta font Arab pada artikel berbahasa Indonesia vs Arab penuh.

### Tahap 2: *Shell-Based OOXML Merge* & Transplantasi Mendeley Cite v3
Bangun berkas keluaran **terpisah** langsung di atas *shell* template `.docx` resmi jurnal agar ukuran kertas, header/footer, logo banner, dan kotak tabel abstrak 100% asli, lalu gunakan helper pada [ooxml_template_merger.py](references/ooxml_template_merger.py):
1. **Transplantasi Mendeley Cite v3:** Salin `<w:sdt>` sitasi, `MENDELEY_BIBLIOGRAPHY`, `customXml/`, serta **`word/webextensions/*`** (`taskpanes.xml`, `webextension*.xml`) + daftarkan di `[Content_Types].xml` dan `_rels/.rels`.
2. **Patch Tahun Header Terpecah:** Perbarui tahun pada `word/header*.xml` termasuk teks tahun yang terpecah lintas `<w:r>` (mis. `202` + `4` -> `2026`).
3. **Fallback Glif Font Non-Arab & Pemisahan Koma LTR:** Jika template memakai font Latin tanpa glif Arab/diakritik lanjutan (seperti `Bell MT`), alihkan hanya run Arab & diakritik lanjutan ke font fallback (`Times New Roman`) pada ukuran `pt` identik, lalu pisahkan `, ` LTR dari dalam run Arab `<w:rtl/>` (`split_ltr_comma_inside_arabic_runs`).
4. **Penyeragaman *Paragraph Mark* (`<w:pPr><w:rPr>`):** Pastikan kursor akhir paragraf tidak melompat ke ukuran font default lama.

### Tahap 3: *Strict Font-Size Gate*, Sanitasi Metadata, & Verifikasi Word COM Visual
```bash
# 1. Gerbang ketat w:sz, w:szCs, dan rFonts pada setiap run & paragraph mark
python references/strict_font_gate.py "naskah_teradaptasi.docx" --profile "../../examples/house-style/jurnal-b5-bellmt.example.json"

# 2. Sanitasi metadata luar (hapus python-docx & docProps/custom.xml, lindungi Mendeley & webextensions)
python ../arabic-academic-article-pipeline/references/docx-builder-and-word-audit.py clean-meta "naskah_teradaptasi.docx" --output "naskah_siap_unggah.docx" --author "Nama Penulis"

# 3. Verifikasi Word COM: jumlah halaman aktual, peta halaman per bab, & ekspor PNG Halaman 1-3
python ../arabic-academic-article-pipeline/references/docx-builder-and-word-audit.py audit "naskah_siap_unggah.docx" --pages --export-png "scratch/preview_png"
```
Pastikan `strict_font_gate.py` mengembalikan **`0` pelanggaran**, Halaman 1 memuat judul + afiliasi + kotak abstrak secara utuh tanpa terpotong ke halaman 2, serta proporsi halaman tiap bab mematuhi pedoman jurnal.

### Tahap 4: Checklist & Audit Form Submisi OJS (Sebelum Klik *Submit*)
Rujuk checklist lengkap pada [template-adaptation-and-ojs-checklist.md](references/template-adaptation-and-ojs-checklist.md):
1. Pastikan hanya **1 berkas utama** yang tepat diunggah sebagai `Article Text` (cek apakah jurnal meminta *blind copy* `--anonymous` atau identitas penuh).
2. Periksa kesesuaian format afiliasi dan ejaan alamat surel korespondensi.
3. Siapkan *Comments for the Editor* ringkas (3–4 kalimat padat: kecocokan *scope*, orisinalitas, kepatuhan template, dan kesiapan revisi).
4. **Audit Form *Review and Submit*:** Pindai seluruh teks yang ditempel penulis dari layar akhir OJS (`Title`, `Abstract`, `Keywords`, `Contributors`, `References`, `Comments for the Editor`) untuk menangkap typo terakhir sebelum tombol *Submit* ditekan.
