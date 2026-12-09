# Ekosistem Alat Pihak Ketiga untuk Identifikasi, Validasi, & Pengelolaan `.bib` / `.ris`

Dokumen ini merangkum pustaka Python, API resmi terbuka, serta aplikasi desktop/CLI pihak ketiga yang paling andal untuk membangun alur kerja bibliografi bebas galat.

---

## 1. Pustaka Python (Untuk Otomasi Lokal & Audit Skrip)

| Nama Pustaka | Instalasi (`pip`) | Fungsi Spesifik | Keunggulan Utama |
| :--- | :--- | :--- | :--- |
| **PyMuPDF** (`pymupdf`) | `pip install pymupdf` | Membaca halaman muka, halaman hak cipta, dan metadata PDF secara cepat | Sangat akurat mengekstrak teks Arab maupun Latin pindaian teks & PDF modern |
| **python-docx** | `pip install python-docx` | Audit isi naskah `.docx`, tabel, paragraf, dan XML `<w:sdt>` | Dipadu `lxml` untuk membaca sitasi Mendeley Cite dan mencocokkan Daftar Pustaka |
| **bibtexparser** | `pip install bibtexparser` | Mem-parsing dan menulis ulang AST file `.bib` | Mencegah kerusakan kurung `{}` atau duplikasi field saat normalisasi massal |
| **rispy** | `pip install rispy` | Mem-parsing dan mengekspor berkas `.ris` menjadi struktur list Python | Menjaga tag khusus seperti `L1`, `N1`, dan multi-`AU` tetap utuh |
| **habanero** / **requests** | `pip install habanero requests` | Menanyakan metadata resmi via **CrossRef REST API** berdasarkan DOI/judul | Mengambil halaman, volume, nomor isu, dan pengejaan nama penulis langsung dari penerbit |

---

## 2. API Publik & Content Negotiation (Validasi DOI Langsung)

### 2.1. Crossref REST API
Ambil JSON lengkap suatu artikel berdasarkan DOI:
```text
https://api.crossref.org/works/10.59689/incare.v6i5.1318
```
Data yang diperoleh: `author`, `title`, `container-title`, `volume`, `issue`, `page`, `issued`, dan `ISSN` resmi penerbit.

### 2.2. DOI Content Negotiation (`doi.org` ke BibTeX / CSL-JSON)
Mengambil BibTeX atau CSL-JSON resmi langsung dari penyedia DOI memakai `curl` atau `requests`:
```bash
curl -LH "Accept: application/x-bibtex" https://doi.org/10.59689/incare.v6i5.1318
curl -LH "Accept: application/vnd.citationstyles.csl+json" https://doi.org/10.59689/incare.v6i5.1318
```
*(Perhatian: hasil BibTeX otomatis dari `doi.org` tetap WAJIB diaudit manual karena sering menyertakan field `url = {...}` dan kadang huruf kapital judul yang belum dibungkus `{...}`).*

---

## 3. Aplikasi Manajer Referensi & CLI Pihak Ketiga

1. **JabRef** (*Open-Source Desktop Reference Manager*, natif `.bib`):
   * Menyimpan langsung dalam format `.bib` murni tanpa database cloud tertutup.
   * Memiliki fitur **Quality -> Check integrity**, pencarian metadata otomatis dari **DOI / ISBN / Crossref / Google Scholar**, serta **Cleanup Entries** (menghapus `url` massal, menyeragamkan format penulis, dan menautkan file PDF lokal).
   * Sangat disarankan sebagai *"bengkel pembersih `.bib`"* sebelum berkas diimpor ke Mendeley atau Zotero.
2. **Zotero + Plugin Better BibTeX (BBT)**:
   * Mengatasi banyak kelemahan importer Mendeley: mendukung impor `.ris` dan `.bib` lebih patuh, mempertahankan author lembaga (ikon *single-field* di Zotero), serta mengekspor ulang `.bib` bersih dengan *citation key* konsisten (`AuthorYear`).
   * Jika kelak pengguna lelah menghadapi perubahan metadata cloud atau pemecahan nama lembaga di Mendeley Cite, Zotero + BBT adalah alternatif paling stabil.
3. **Pandoc (`pandoc --citeproc`)**:
   * Alat CLI untuk menguji bagaimana `.bib` atau CSL-JSON dirender ke dalam format **APA 7** (`apa.csl`) ke `.docx`/Markdown secara otomatis tanpa harus membuka Word.
4. **Anystyle.io** / **GROBID**:
   * Alat ekstraksi bibliografi berbasis *machine learning* untuk mengonversi daftar pustaka teks polos (dari PDF lama atau makalah) menjadi `.bib` / `.ris` terstruktur secara massal sebelum diaudit ulang.
5. **Mendeley Reference Manager (Catatan Batasan Impor):**
   * Impor via `.bib` ke Mendeley kadang lebih ketat terhadap kurung ganda `{{...}}` dibanding `.ris` yang sering memecah nama lembaga menjadi *first/last name*.
   * **Batas `edition <= 20` karakter:** Entri dengan nilai `edition`/`ET` lebih dari 20 karakter ditolak diam-diam saat impor; ringkas ke `<= 20` karakter dan taruh rincian cetakan pada `note`/`N1`.
   * Jalur file lokal `L1` (`.ris`) / `file` (`.bib`) sering diabaikan oleh Mendeley versi Cloud web-importer baru (sehingga file PDF tetap perlu di-drag atau disinkronkan lewat Mendeley Desktop/Reference Manager lokal).
6. **Windows WinRT Native OCR (`winrt_ocr_helper.ps1`):** Untuk buku metodologi atau teori pindaian gambar tanpa lapisan teks OCR di Windows, pakai utilitas OCR bawaan Windows 10/11 tanpa instalasi Tesseract eksternal.
