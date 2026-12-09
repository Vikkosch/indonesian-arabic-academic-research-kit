# Panduan Audit & Sanitasi Metadata Luar Berkas (`.docx` & `.pdf`)

Dokumen ini memandu prosedur pemeriksaan dan pembersihan **metadata eksternal** (*file properties*, jejak pembangkit skrip/alat pihak ketiga, komentar sisa, dan karakter Unicode tak kasatmata) pada naskah ilmiah `.docx` dan `.pdf` tanpa merusak struktur dokumen maupun integrasi **Mendeley Cite v3**.

---

## 1. Sumber Jejak Metadata Luar yang Sering Tertinggal

Saat naskah `.docx` dibuat, dikonversi, atau diolah melalui skrip Python (`python-docx`), Pandoc, LibreOffice, Google Docs, atau salin-tempel dari antarmuka web/AI, jejak teknis berikut kerap tertinggal meskipun dokumen sudah dibuka dan disimpan ulang di Microsoft Word:

| Lokasi di Dalam Berkas | Contoh Jejak yang Ditemukan | Status Pembersihan |
| :--- | :--- | :--- |
| **`docProps/core.xml`** | `<dc:creator>python-docx</dc:creator>`, `<cp:lastModifiedBy>`, `<dc:description>` berisi catatan skrip, `<cp:keywords>` otomatis | **AMAN & WAJIB DIBERSIHKAN** — ganti `<dc:creator>` dan `<cp:lastModifiedBy>` dengan nama penulis resmi (atau kosongkan bila untuk *double-blind peer review*), bersihkan `description`/`keywords`/`subject` sisa alat luar |
| **`docProps/app.xml`** | `<Application>python-docx</Application>`, `<Application>LibreOffice...</Application>`, `<Company>` instansi lama/asing | **AMAN DIBERSIHKAN** — normalkan `<Application>` menjadi `Microsoft Office Word` (atau kosongkan), bersihkan `<Company>` yang tidak relevan |
| **`docProps/custom.xml`** | Properti kustom dari converter/add-in pihak ketiga (`Generator`, `PandocVersion`, dsb.) | **AMAN DIHAPUS** *(cek dulu isinya via `check-meta`; jangan hapus bila merupakan properti wajib template jurnal tertentu)* |
| **`word/comments.xml`** (& relasinya) | Komentar draf/reviewer/skrip yang lupa dihapus sebelum kirim | **DISARANKAN DIHAPUS** sebelum submisi jurnal (atau tinjau terlebih dahulu via `check-meta`) |
| **Karakter Tak Kasatmata di `word/document.xml`** | *Zero-Width Space* (`U+200B`), *Word Joiner* (`U+2060`), *BOM* di tengah teks (`U+FEFF`), *Soft Hyphen* (`U+00AD`) | **AMAN DIBERSIHKAN** pada teks Latin/Indonesia; **HATI-HATI** dengan `U+200C` (ZWNJ) & `U+200D` (ZWJ) yang kadang dipakai sah pada penulisan huruf Arab/Persia |
| **Artefak URL & Markup AI di Teks/Tautan** | Parameter pelacak `utm_source=chatgpt.com`, `referrer=grok.com`, kebocoran tag sitasi chatbot (`citeturn...`, `:contentReference`), placeholder `[isi di sini]` | **WAJIB DIBERSIHKAN** sebelum submisi jurnal (dideteksi otomatis oleh `docx_prose_metrics.py` & `audit`) |
| **Metadata `.pdf` (`Info` & `XMP`)** | `Producer: ReportLab / PyMuPDF / LibreOffice`, `Creator: python-docx`, riwayat `XMP` | **AMAN DIBERSIHKAN** via `pymupdf` (`doc.set_metadata({...})` + `doc.del_xml_metadata()`) |

---

## 2. Bagian OOXML yang WAJIB DILINDUNGI (Haram Dihapus)

Saat membersihkan berkas `.docx` yang terhubung dengan **Mendeley Cite v3** atau **Zotero**:
1. **`customXml/item*.xml` & `customXml/itemProps*.xml`:** Menyimpan *binding* data add-in Office.js (termasuk Mendeley Cite). Menghapus folder `customXml/` secara membabi buta dapat memutus tautan add-in!
2. **`word/webextensions/taskpanes.xml` & `word/webextensions/webextension*.xml`:** Menyimpan aktivasi panel add-in Mendeley Cite di Microsoft Word (wajib ikut dilindungi dan disalin bersama `[Content_Types].xml` dan `_rels/.rels` saat adaptasi lintas-template).
3. **Seluruh elemen `<w:sdt>` bertag `MENDELEY_CITATION_v3_...` dan `MENDELEY_BIBLIOGRAPHY`:** Di dalam `word/document.xml`, pembersihan karakter tak kasatmata hanya menyentuh isi teks terlarang dan **tidak boleh** mengubah struktur `<w:sdtPr>`, `<w:tag>`, atau payload Base64 JSON Mendeley.
4. **`word/styles.xml`, `word/numbering.xml`, `word/fontTable.xml`, `[Content_Types].xml`, `_rels/`:** Bagian struktural inti OOXML; tetap dipertahankan utuh.

---

## 3. Prosedur Langkah demi Langkah (CLI)

### Langkah 1: Audit *Read-Only* Metadata Berkas (`check-meta`)
```bash
python references/docx-builder-and-word-audit.py check-meta "path/to/manuscript.docx"
```
Periksa seluruh temuan: nilai `creator`, `lastModifiedBy`, `Application`, keberadaan `docProps/custom.xml` / `word/comments.xml`, jumlah karakter tak kasatmata, serta status Mendeley (`customXml` & `<w:sdt>`).

### Langkah 2: Sanitasi Aman ke Salinan Berkas Baru (`clean-meta`)
Selalu simpan ke berkas keluaran baru (`--output`) agar berkas asli tetap aman sebagai cadangan:
```bash
# Mode normal (mengisi nama penulis resmi)
python references/docx-builder-and-word-audit.py clean-meta "path/to/manuscript.docx" --output "path/to/manuscript_clean.docx" --author "Nama Penulis Resmi"

# Mode anonim (untuk double-blind peer review jurnal — mengosongkan seluruh identitas penulis)
python references/docx-builder-and-word-audit.py clean-meta "path/to/manuscript.docx" --output "path/to/manuscript_blind.docx" --anonymous
```

### Langkah 3: Verifikasi Ulang & Uji Buka Microsoft Word COM
```bash
python references/docx-builder-and-word-audit.py check-meta "path/to/manuscript_clean.docx"
python references/docx-builder-and-word-audit.py audit "path/to/manuscript_clean.docx" --pages
```
Pastikan `creator` tidak lagi memuat `python-docx`/alat luar, `HiddenUnicode = 0`, jumlah `<w:sdt>` Mendeley identik 100% dengan berkas asal, dan Word COM membuka dokumen tanpa galat.

---

## 4. Limitasi Teknis Wajib (Harus Disampaikan Jujur)

1. **Batas Teknis vs. Gaya Penulisan:** Sanitasi metadata hanya menghapus **jejak teknis properti berkas** (`python-docx`, converter, karakter tak kasatmata). Kealamian tulisan akademik terhadap evaluasi manusia maupun detektor gaya tetap bergantung pada variasi jumlah kalimat per paragraf, variasi pola sintaksis, ketepatan EYD V, dan penyuntingan substantif oleh penulis.
2. **Perilaku *Save* Ulang di Microsoft Word:** Begitu pengguna membuka berkas hasil sanitasi di Microsoft Word lalu menekan *Save*, Microsoft Word akan otomatis menulis ulang `<Application>Microsoft Office Word</Application>`, `<cp:lastModifiedBy>` (sesuai nama akun Office lokal), serta memperbarui stempel waktu `<dcterms:modified>`. Bila mengirimkan naskah untuk *double-blind peer review*, jalankan `clean-meta --anonymous` (atau *Inspect Document* bawaan Word) tepat sebelum unggah final.
3. **Ketergantungan PDF:** Pembersihan metadata PDF (`clean-pdf-meta`) membutuhkan pustaka `pymupdf` (`pip install pymupdf`).
