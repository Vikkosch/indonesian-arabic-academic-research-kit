---
name: mendeley-cite-docx-injector
description: >-
  Inspect, extract, repair, and programmatically inject active Mendeley Cite v3
  inline citations (<w:sdt> Content Controls with MENDELEY_CITATION_v3 tags)
  inside Microsoft Word (.docx) files using Python. Use when the user asks to
  preserve, clone, repair (e.g., institution authors), or automate Mendeley Cite
  citations in .docx manuscripts, or diagnose why Mendeley Cite citations do or
  do not appear correctly in Word and python-docx audits.
---

# Mendeley Cite v3 `.docx` Injector & Inspector

Skill ini memandu agen AI untuk mengenali, mengaudit, memperbaiki, dan menyuntikkan sitasi inline **Mendeley Cite v3** ke dalam dokumen Microsoft Word (`.docx`) tanpa merusak keterbacaan plugin Mendeley Cite di Microsoft Word.

## 1. Gambaran Arsitektur & Fenomena Tampilan ("Tak Terlihat oleh Mata Biasa")

1. Di dalam OOXML (`word/document.xml`), setiap sitasi yang dimasukkan oleh plugin modern **Mendeley Cite** (Mendeley Reference Manager) bukanlah teks biasa dan bukan pula field Word lama (`ADDIN CSL_CITATION`), melainkan sebuah **Structured Document Tag (`<w:sdt>`)**:
   * Bagian metadata `<w:sdtPr>` menyimpan `<w:tag w:val="MENDELEY_CITATION_v3_<BASE64_JSON>"/>` beserta `<w:id>` dan `<w:placeholder>`.
   * Bagian tampilan visual `<w:sdtContent>` menyimpan run teks biasa `<w:r>...<w:t>(Author, Year)</w:t></w:r>`.
2. **Perilaku UI & Deteksi Mata:**
   * Jika dokumen dibuka pada Word yang **belum terpasang** add-in Mendeley Cite (atau ketika kita hanya memodifikasi tampilan di `<w:sdtContent>`), mata pembaca hanya melihat teks sitasi normal yang menyatu mulus dengan paragraf.
   * Sebaliknya, ketika add-in **Mendeley Cite aktif** di Word, plugin hanya memindai tag `MENDELEY_CITATION_v3_...` di dalam `<w:sdtPr>`. Oleh karena itu, apabila sitasi hanya ditulis sebagai teks biasa di luar `<w:sdt>`, Mendeley Cite tidak akan mendeteksinya sebagai rujukan terhubung dan tidak akan memasukkannya ke Daftar Pustaka otomatis.
3. **Jebakan Teknis `python-docx` (`p.text` & `doc.paragraphs`):**
   * Properti `paragraph.text` bawaan `python-docx` **mengabaikan teks di dalam `<w:sdtContent>`** karena hanya membaca `<w:r>` yang menjadi anak langsung `<w:p>`.
   * Properti `doc.paragraphs` bawaan `python-docx` juga **mengabaikan seluruh paragraf di dalam body-level `<w:sdt>`**, termasuk seluruh blok Daftar Pustaka otomatis `MENDELEY_BIBLIOGRAPHY` yang berada langsung di bawah `<w:body>`.
   * Seluruh audit teks, penghitungan kata, atau pencocokan sitasi dua arah pada `.docx` yang memakai Mendeley Cite **WAJIB** menggunakan iterator XML `p._p.iter(qn("w:t"))` untuk paragraf isi serta traversal `doc.element.body.findall(qn("w:sdt"))` untuk membaca isi `MENDELEY_BIBLIOGRAPHY`.

Lihat rincian lengkap struktur XML, JSON payload, dan 4 mode sitasi di [schema-and-modes.md](references/schema-and-modes.md).

---

## 2. Alur Kerja Standar

### Tahap 1: Inspeksi Dokumen Sumber & Ekstraksi Katalog UUID
1. Jalankan skrip inspektor [injector-and-inspector.py](references/injector-and-inspector.py) mode `inspect` pada berkas `.docx` sumber yang sudah pernah disisipi sitasi lewat add-in Mendeley Cite pengguna:
   ```bash
   python references/injector-and-inspector.py inspect "path/to/document.docx"
   ```
2. Catat seluruh `citationItems[].id` (UUID item di pustaka cloud Mendeley pengguna), `itemData` (CSL-JSON), `properties` (`noteIndex`, `mode`), dan temuan anomali penulis (misalnya nama lembaga yang terpecah menjadi `given` dan `family`).

### Tahap 2: Menentukan Mode Sitasi Saat Membangun `<w:sdt>`
Gunakan fungsi `make_mendeley_sdt()` dari [injector-and-inspector.py](references/injector-and-inspector.py) sesuai tiga pola penulisan sitasi APA/akademik:
1. **Parenthetical `(Author, Year)` atau multi-sitasi `(A, 2025; B, 2026)`:**
   * `properties`: `{"noteIndex": 0}`
   * Item flags: `"suppress-author": false, "composite": false, "author-only": false`
2. **Naratif / Composite `Author (Year)`:**
   * `properties`: `{"noteIndex": 0, "mode": "composite"}`
   * Item flags: `"suppress-author": false, "composite": true, "author-only": false`
3. **Suppress Author `(Year)` — Aturan Anti-Bug Wajib (mis. `Stephen Ullmann (1962)`):**
   * `properties`: `{"noteIndex": 0, "mode": "suppress-author"}`
   * Item flags: `"suppress-author": true, "composite": false, "author-only": false`
   * **ATURAN ANTI-BUG KRITIS:** Nama penulis (misalnya `Stephen Ullmann` atau `Sugiyono`) **WAJIB ditulis pada run teks biasa `<w:r>` tepat sebelum `<w:sdt>`**, sedangkan `citeprocText` dan `<w:sdtContent>` hanya memuat `"(1962)"`. Jangan pernah menaruh `suppress-author: true` tanpa menulis nama penulis di run luar sebelum `<w:sdt>`, karena setelah *Refresh* di Word kalimat akan rusak menjadi frase buntung seperti `"teori (1962)"` tanpa nama pengarang!
4. **Author-Only `Author` (mis. `Sugiyono` tanpa tahun):**
   * `properties`: `{"noteIndex": 0, "mode": "author-only"}`
   * Item flags: `"suppress-author": false, "composite": false, "author-only": true`
5. **Daftar Pustaka Otomatis (`MENDELEY_BIBLIOGRAPHY`) & Pembersihan Polusi Cloud:**
   * Ketika pengguna menekan *Insert Bibliography* di Mendeley Cite, plugin membungkus seluruh blok Daftar Pustaka dalam satu `<w:sdt>` tingkat `<w:body>` ber-tag `<w:tag w:val="MENDELEY_BIBLIOGRAPHY"/>`. Skrip inspeksi harus membedakannya dari sitasi inline `MENDELEY_CITATION_v3_...` serta membaca daftar entrinya langsung dari `<w:sdtContent>` di dalam body-level `<w:sdt>` tersebut.
   * **Audit Polusi Cloud pada `MENDELEY_BIBLIOGRAPHY`:** Setelah pengguna menekan *Insert Bibliography* atau *Refresh*, selalu audit isi `<w:sdtContent>` terhadap PDF fisik karena database cloud Mendeley sering menarik metadata usang (salah volume/isu/halaman), URL polusi (`archive.org`, `search.mandumah.com`, `asjp.cerist.dz`, OJS kampus), atau entri duplikat tak terpakai (misalnya `Altohami 2023a`/`2023b`). Bersihkan secara konsisten di XML bila diminta dan laporkan daftar entri yang perlu ikut dibetulkan di aplikasi Mendeley Reference Manager pengguna.

### Tahap 3: Perbaikan Penulis Lembaga (*Institutional Author*)
* Jika Mendeley memecah nama organisasi (contoh di CSL-JSON: `{"family": "al-Lughah al-‘Arabiyyah", "given": "Majma‘"}`), ubah array `author` di `itemData` menjadi format CSL-JSON lembaga tunggal:
  ```json
  "author": [{"literal": "Majma' al-Lughah al-'Arabiyyah"}]
  ```
  lalu perbarui `manualOverride.citeprocText` serta teks di `<w:sdtContent>`.

### Tahap 4: Preservasi Font, Transplantasi Lintas-Template (`migrate-webext`), & Pembersihan Selektif (`prune-bib`)
1. Salin `<w:rPr>` dari paragraf templat dokumen asli (misal *Times New Roman 12 pt* atau *Bell MT 12 pt*) ke dalam `<w:r>` di `<w:sdtContent>` agar ukuran/jenis huruf sitasi tidak belang di Word.
2. **Transplantasi Lintas-Template Jurnal (`migrate-webext`):** Apabila naskah ber-Mendeley Cite v3 diadaptasi ke shell `.docx` template jurnal baru, memindahkan `<w:sdt>` dan `MENDELEY_BIBLIOGRAPHY` saja belum cukup untuk menghidupkan panel add-in Mendeley di Word. Jalankan:
   ```bash
   python references/injector-and-inspector.py migrate-webext "sumber_mendeley.docx" "target_template.docx" --output "hasil_terhubung.docx"
   ```
   untuk menyalin `word/webextensions/*` (`taskpanes.xml`, `webextension*.xml`) beserta pendaftaran `[Content_Types].xml` dan `_rels/.rels`.
3. **Pembersihan Selektif `MENDELEY_BIBLIOGRAPHY` (`prune-bib`):** Jika suatu teori pendukung dihapus dari naskah tetapi entrinya masih tertinggal di dalam blok `MENDELEY_BIBLIOGRAPHY`, jalankan:
   ```bash
   python references/injector-and-inspector.py prune-bib "dokumen.docx" --remove "NamaPengarang" --output "dokumen_pruned.docx"
   ```
4. Setelah injeksi/transplantasi, verifikasi kembali dengan `inspect` untuk memastikan jumlah tag `MENDELEY_CITATION_v3_`, `MENDELEY_BIBLIOGRAPHY`, `customXml`, dan `word/webextensions/` utuh 100%.

---

## 3. Disclaimer & Limitasi Teknis Wajib (Harus Disampaikan Secara Jujur ke Pengguna)

Agen AI **DILARANG** menyembunyikan batasan berikut saat menawarkan, menjalankan, atau melaporkan hasil injeksi Mendeley Cite:

1. **Prasyarat Mutlak UUID / Hash Asli Akun Mendeley Pengguna:**  
   Setiap item di `citationItems[].id` adalah UUID/hash unik dari database cloud **Mendeley Reference Manager** milik akun pengguna. Skrip **TIDAK DAPAT** menciptakan atau menebak UUID baru dari nol; skrip **hanya** dapat meniru, menggandakan, memperbaiki, atau menyusun ulang kombinasi untuk referensi yang **UUID aslinya sudah terekam** di dalam berkas `.docx` sumber (pernah disisipkan minimal satu kali lewat add-in Mendeley Cite pada akun pengguna).
2. **Referensi Baru yang Belum Memiliki UUID:**  
   Jika pengguna menambahkan referensi baru yang belum pernah disisipkan lewat Mendeley Cite di dokumen itu, **HARAM mengarang UUID acak** lalu mengklaim sitasi tersebut sudah terhubung ke akun Mendeley pengguna. Prosedur yang benar: minta pengguna menyisipkan referensi baru tersebut satu kali di Word lewat add-in Mendeley Cite (untuk memanen UUID aslinya), atau biarkan sementara sebagai teks biasa yang ditandai secara transparan agar ditautkan pada tahap akhir.
3. **Risiko Tertimpa (*Overwrite*) oleh Cloud Mendeley saat Klik *Update / Refresh* di Word:**  
   Perbaikan metadata lokal pada XML `.docx` (seperti mengganti penulis lembaga terpecah menjadi `{"literal": "Nama Lembaga"}`, mengoreksi volume/halaman jurnal, menghapus URL `archive.org`/OJS di `MENDELEY_BIBLIOGRAPHY`, atau menghapus diakritik agar sesuai profil Latin polos) membuat dokumen tampil rapi seketika dan valid sebagai objek `<w:sdt>`. Namun, jika pengguna menekan tombol **Update from library / Refresh** pada add-in Mendeley Cite di Microsoft Word, plugin akan menarik ulang metadata dari **database cloud Mendeley pengguna** dan berpotensi menimpa perbaikan lokal tersebut. Oleh karena itu, selalu ingatkan pengguna untuk ikut memperbaiki entri bermasalah di aplikasi Mendeley Reference Manager (cloud) mereka, atau tidak menekan *Refresh* setelah finalisasi.
4. **Titik Buta `python-docx` (`p.text` & `doc.paragraphs`):**  
   `p.text` melewatkan seluruh teks sitasi inline di dalam `<w:sdt>`, sedangkan `doc.paragraphs` melewatkan seluruh entri Daftar Pustaka di dalam body-level `<w:sdt>` bertag `MENDELEY_BIBLIOGRAPHY`. Audit kata, audit diakritik, dan audit silang sitasi-pustaka WAJIB membaca pohon XML langsung (`iter(qn("w:t"))` dan traversal body-level `<w:sdt>`).
5. **Batas Cakupan Uji Lokal (XML / Word COM) vs. Uji Live Cloud Mendeley:**  
   Validasi skrip Python maupun pembukaan dokumen lewat Microsoft Word COM lokal hanya memverifikasi validitas struktur OOXML, jumlah tag `MENDELEY_CITATION_v3_`, integritas `MENDELEY_BIBLIOGRAPHY`, font, dan tata letak halaman. Pengujian lokal **tidak** menjalankan login akun cloud Mendeley maupun tombol *Refresh* add-in secara langsung; konfirmasi akhir sinkronisasi cloud tetap wajib dilakukan pengguna saat membuka add-in Mendeley Cite di Word.
6. **Penyelarasan Profil Diakritik (Default: Non-Diakritik + Pengecualian Berbasis PDF Asli):**  
   Secara bawaan, naskah memakai **Latin polos tanpa diakritik** (`Al-Firuzabadi`, `Ibn Faris`, `Saldana`, `Majma' al-Lughah al-'Arabiyyah`). **Pengecualian resmi:** Diakritik diperbolehkan pada Daftar Pustaka, `.ris`/`.bib`, referensi Mendeley, dan sitasi **hanya jika berkas PDF/sumber aslinya benar-benar bertuliskan diakritik secara eksplisit**. Apabila ragu atau ejaan sumber asli tidak konsisten, **kembali ke Non-Diakritik** dan selaraskan tampilan `citeprocText`, `<w:t>`, dan `MENDELEY_BIBLIOGRAPHY` (dengan catatan risiko *Refresh* cloud pada poin 3).
