# Standar Pembuatan & Tata Letak Dokumen `.docx` Akademik Bawaan

Dokumen ini menjadi rujukan baku pembuatan berkas Microsoft Word (`.docx`) untuk artikel ilmiah, makalah, maupun draf skripsi/tesis.

> **HIERARKI PRIORITAS WAJIB:**  
> 1. **Prioritas Utama — Template Pengguna / Jurnal / Penerbit:** Apabila pengguna memberikan berkas template `.docx` atau panduan gaya selingkung (*author guidelines*) dari jurnal, kampus, atau penerbit, **ikuti 100% aturan template tersebut** tanpa menyimpang.  
> 2. **Prioritas Kedua — Standar Akademik Bawaan (Dokumen Ini):** Selama pengguna **belum** memberikan template khusus, gunakan standar `.docx` bersih dan profesional di bawah ini agar naskah langsung rapi, mudah dibaca, dan mudah diadaptasi ke template jurnal mana pun.

---

## 1. Ukuran Kertas & Margin

| Jenis Dokumen | Ukuran Kertas | Margin Atas / Bawah / Kiri / Kanan | Keterangan |
| :--- | :--- | :--- | :--- |
| **Artikel Jurnal (Default Utama)** | **A4** (`21,0 x 29,7 cm`) | `2,54 cm / 2,54 cm / 2,54 cm / 2,54 cm` (1 inci seragam) | Standar universal APA 7 & mayoritas jurnal OJS nasional/internasional |
| **Makalah / Skripsi / Tesis Indonesia** *(jika diminta ber-jilid)* | **A4** (`21,0 x 29,7 cm`) | `4 cm (Atas) / 3 cm (Bawah) / 4 cm (Kiri) / 3 cm (Kanan)` atau `3-3-3-3 cm` | Margin kiri `4 cm` memberi ruang jilid cetak |
| **Target Jurnal Amerika/US Letter** *(hanya jika diminta)* | **Letter** (`21,59 x 27,94 cm`) | `2,54 cm` seragam | Ikuti instruksi penerbit tujuan |

---

## 2. Aturan Pembuatan Halaman Sampul (*Cover*) yang Benar

1. **Artikel Jurnal (Default):** **TIDAK memakai halaman *cover* terpisah.** Halaman 1 langsung memuat: Judul Artikel -> Identitas Penulis (Nama, Afiliasi/Prodi/Institusi, Surel) -> `ABSTRAK` -> `Kata Kunci` -> mulai `A. PENDAHULUAN`.
2. **Makalah Akademik / Proposal / Skripsi (Bila Pengguna Meminta *Cover*):**
   * Gunakan 1 halaman khusus di awal dokumen diikuti *page break* sebelum isi/daftar isi.
   * Elemen berurutan rata tengah (*center*), proporsional, tanpa bingkai dekoratif berlebihan:
     1. Judul lengkap (kapital, **bold**, `14–16 pt`, spasi `1,15–1,5`, piramida terbalik rapi).
     2. Sub-keterangan tujuan penulisan (`12 pt`, tegak, mis. *"Diajukan untuk Memenuhi Tugas Mata Kuliah..."* atau *"Skripsi Diajukan kepada..."*).
     3. Logo institusi (jika berkas logo disediakan pengguna; jangan membuat logo palsu).
     4. Identitas penyusun (`Oleh:` -> Nama Lengkap & NIM/Nomor Induk, `12 pt`, spasi `1,5`).
     5. Nama Program Studi, Fakultas, Universitas/Institusi, Kota, dan Tahun (kapital, **bold**, `12–14 pt`).
   * **Nomor Halaman pada *Cover*:** Aktifkan `section.different_first_page_header_footer = True` sehingga halaman *cover* **tidak menampilkan nomor halaman**, sementara halaman isi dimulai dengan penomoran yang tepat.

---

## 3. Tipografi Font (Jenis, Ukuran, & Warna)

| Elemen Naskah | Jenis Font Bawaan | Ukuran | Gaya | Warna |
| :--- | :--- | :--- | :--- | :--- |
| **Judul Artikel** | Times New Roman | `14 pt` | **Bold**, Kapital, Tengah | `#000000` (Hitam) |
| **Nama Penulis** | Times New Roman | `12 pt` | **Bold**, Tengah | `#000000` |
| **Afiliasi & Surel** | Times New Roman | `11–12 pt` | Tegak, Tengah | `#000000` |
| **Label `ABSTRAK`** | Times New Roman | `11–12 pt` | **Bold**, Kapital, Tengah | `#000000` |
| **Isi Abstrak & Kata Kunci** | Times New Roman | `11 pt` | Tegak (*Justify*), 1 paragraf | `#000000` |
| **Heading 1 (Bab: `A. PENDAHULUAN`)** | Times New Roman | `12 pt` | **Bold**, Kapital, Kiri | `#000000` |
| **Heading 2 (Subbab: `1. ...`)** | Times New Roman | `12 pt` | **Bold**, *Title Case*, Kiri (tegak) | `#000000` |
| **Heading 3 (Anak Subbab: `a. ...` atau tanpa nomor)** | Times New Roman | `12 pt` | **Bold Italic** (pembeda visual tegas dari Heading 2), Kiri | `#000000` |
| **Paragraf Tubuh Narasi** | Times New Roman | `12 pt` | Tegak (*Justify*) | `#000000` |
| **Kutipan Blok Arab (Syair/Nas)** | Times New Roman (`13–14 pt`) atau Traditional Arabic (`16–18 pt`) / Amiri (`13–14 pt`) | `13–14 pt` (TNR/Amiri) / `16–18 pt` (Trad. Arabic) | Tegak, **RTL (`<w:bidi/>`)**, Tengah (syair) atau Kanan (prosa Arab) | `#000000` |
| **Label & Teks Terjemahan** | Times New Roman | `12 pt` | `Terjemahan:` tegak biasa (tanpa miring) | `#000000` |
| **Tabel (Kepala & Isi)** | Times New Roman | `10–11 pt` | Kepala **Bold**, isi tegak | `#000000` |
| **Catatan Kaki (*Footnote*)** | Times New Roman | `10 pt` | Tegak, spasi `1,0` | `#000000` |
| **Daftar Pustaka** | Times New Roman | `12 pt` | Tegak (*Justify* / Kiri), *hanging indent* `1,27 cm` | `#000000` |

> **Alternatif Font Bersih (Bila Diminta):** Calibri (`11 pt`), Cambria (`12 pt`), atau Garamond (`12 pt`) untuk Latin; Sakkal Majalla / Amiri / Scheherazade New untuk Arab. **DILARANG** memakai warna teks dekoratif (biru, abu pudar, merah, hijau) pada batang tubuh; pertahankan hitam murni `#000000` (termasuk pada tautan DOI/URL bila diminta cetak hitam-putih formal).

---

## 4. Tabel & Larangan Gradien Warna

1. **Hitam-Putih Polos Standar Akademik:**
   * Gunakan **gaya tabel APA 7 (*booktabs*)**: garis horizontal tebal/sedang di paling atas, garis horizontal tipis di bawah baris kepala tabel, dan garis horizontal di paling bawah tabel, **tanpa garis vertikal**. Atau gunakan garis grid tipis hitam (`#000000`, `4` eighths-of-a-point / `0,5 pt`) jika tabel memuat banyak kolom teks panjang.
   * **DILARANG KERAS:** gradien warna, blok warna cerah/gelap berlebih, atau *theme shading* warna-warni bawaan template pemasaran. Maksimal warna latar kepala tabel (jika sangat dibutuhkan) adalah putih polos atau abu sangat pucat (`#F2F2F2`) dengan teks hitam `#000000`.
2. **Kontrol Tata Letak Tabel di OOXML:**
   * Pasang `<w:tblHeader/>` pada baris pertama tabel agar baris kepala otomatis berulang jika tabel terpotong lintas halaman.
   * Pasang `<w:cantSplit/>` pada setiap `<w:tr>` agar satu baris data tidak terbelah di tengah halaman.
   * Beri padding sel wajar (`top/bottom 60–80 dxa`, `left/right 100–120 dxa`) dan spasi baris `1,0` atau `1,15` di dalam sel.

---

## 5. Aturan *Bold*, *Italic*, & *Underline* yang Konsisten dan Terstruktur

1. ***Bold* (Tebal):** Hanya untuk elemen hirarkis terstruktur (Judul, Nama Penulis, `ABSTRAK`, `Heading 1/2/3`, label sub-unit data sejajar, baris kepala tabel, dan judul nomor `Tabel 1`). **0 *bold* acak di tengah paragraf narasi.**
2. ***Italic* (Miring):** Hanya untuk istilah bahasa asing/daerah yang belum diserap baku dalam KBBI/EYD V, judul buku/jurnal/karya sastra mandiri (sesuai gaya sitasi), dan simbol variabel statistik (`M`, `SD`, `t`, `F`, `p`, `r`, `n`). Nama lembaga, nama orang, nama situs/platform web (mis. Al-Diwan), dan label `Terjemahan:` ditulis **tegak biasa**.
3. ***Underline* (Garis Bawah):** Hindari pemakaian garis bawah sebagai penekanan teks di karya ilmiah modern (garis bawah hanya muncul bila memang format tautan aktif).

---

## 6. *Headings* & Penomoran Otomatis Word

* **Wajib menggunakan *built-in Styles* Word (`Heading 1`, `Heading 2`, `Heading 3`)** yang terhubung ke definisi **`word/numbering.xml` (`<w:numPr>`)** dengan skema hirarkis konsisten:
  * Level 0 (`Heading 1`): `A.`, `B.`, `C.`, `D.` (kecuali `DAFTAR PUSTAKA` tanpa huruf bab)
  * Level 1 (`Heading 2`): `1.`, `2.`, `3.`, `4.`
  * Level 2 (`Heading 3`): `a.`, `b.`, `c.`
  * *(Alternatif penomoran desimal: `1.`, `1.1.`, `1.1.1.` apabila template jurnal memakai format angka desimal).*
* **DILARANG** mengetik huruf/angka bab secara manual sebagai teks biasa jika dokumen mendukung penomoran otomatis Word, serta aktifkan `keep_with_next = True` pada setiap heading agar judul bab tidak pernah tertinggal sendirian di dasar halaman (*orphan heading*).

---

## 7. Indentasi (*Menjorok*), Spasi Baris, & Spasi Paragraf

1. **Indentasi Paragraf Tubuh:**
   * *First-line indent* konsisten di seluruh paragraf tubuh: **`1,25 cm` (`0,5 in`)** (standar APA 7 / akademik umum) atau **`0,76 cm` (`0,3 in`)** (gaya ringkas jurnal Indonesia) — pilih satu dan terapkan seragam di seluruh naskah.
   * Paragraf kutipan blok panjang ($\ge 40$ kata) diberi *left indent* `1,27 cm` tanpa *first-line indent* tambahan.
   * Daftar Pustaka wajib memakai **indentasi menggantung (*hanging indent*) `1,27 cm` (`0,5 in`)**.
2. **Spasi Baris (*Line Spacing*) & Spasi Antarparagraf:**
   * **Artikel Jurnal / Naskah Kerja Standar:** spasi baris **`1,5`** (atau `1,15` jika padat/mengikuti OJS tertentu; `2,0` khusus naskah pengiriman APA 7 internasional murni).
   * **Abstrak, Tabel, Kutipan Blok, & Daftar Pustaka:** spasi `1,0` hingga `1,15` (atau `1,5` bila diselaraskan penuh dengan naskah).
   * **Spasi Antarparagraf (`Space Before / After`):** Atur secara konsisten (mis. `Before 0 pt, After 6 pt` untuk paragraf tubuh; `Before 12 pt, After 6–10 pt` untuk `Heading 1/2`). **DILARANG** menekan `Enter` kosong berkali-kali untuk membuat jarak antarparagraf!
   * Aktifkan kontrol `widow_control = True` pada paragraf isi.

---

## 8. Arah Teks (*Word Direction*: LTR vs. RTL untuk Bahasa Arab)

Kesalahan paling umum pada `.docx` yang dihasilkan skrip Python adalah teks Arab yang tanda bacanya meloncat ke ujung kiri karena arah paragraf/run masih LTR (*Left-to-Right*). Terapkan aturan OOXML wajib berikut:

1. **Paragraf Kutipan Arab Penuh (Bait Syair / Ayat / Nas):** Wajib memasang `<w:bidi/>` di dalam `<w:pPr>` (mengatur arah paragraf kanan-ke-kiri):
   ```python
   from docx.oxml import OxmlElement
   from docx.oxml.ns import qn

   def set_paragraph_rtl(paragraph):
       pPr = paragraph._p.get_or_add_pPr()
       if pPr.find(qn("w:bidi")) is None:
           pPr.append(OxmlElement("w:bidi"))
   ```
2. **Frasa / Kata Arab Inline di Dalam Paragraf Indonesia (LTR):** Paragraf induk tetap LTR (tanpa `<w:bidi/>`), sedangkan `<w:rPr>` pada run khusus teks Arab diberi `<w:rtl/>` dan font kompleks (`w:cs`) agar harakat dan susunan huruf Arab merender mulus tanpa merusak tanda kurung/koma Indonesia di sekitarnya:
   ```python
   def add_arabic_inline_run(paragraph, text, font_name="Times New Roman", size_pt=12):
       r = paragraph.add_run(text)
       rPr = r._r.get_or_add_rPr()
       rFonts = rPr.find(qn("w:rFonts"))
       if rFonts is None:
           rFonts = OxmlElement("w:rFonts")
           rPr.append(rFonts)
       rFonts.set(qn("w:cs"), font_name)
       szCs = OxmlElement("w:szCs")
       szCs.set(qn("w:val"), str(int(size_pt * 2)))
       rPr.append(szCs)
       rPr.append(OxmlElement("w:rtl"))
       return r
   ```
3. **Pemisahan Koma LTR di Dalam Deretan Kata Arab Inline:** Apabila satu paragraf Indonesia memuat beberapa frasa/kata Arab yang dipisahkan koma Latin (`, `), **jangan** memasukkan `, ` ke dalam run `<w:rtl/>` karena urutan daftar akan terbalik saat patah baris di Microsoft Word. Pisahkan setiap kata Arab ke run `<w:rtl/>` sendiri dan taruh `, ` pada run LTR biasa (lihat `split_ltr_comma_inside_arabic_runs` di `ooxml_template_merger.py`).
4. **Fallback Glif Font Non-Arab & Keseragaman *Paragraph Mark* (`<w:pPr><w:rPr>`):**
   * Apabila template jurnal memakai font Latin yang tidak memiliki glif aksara Arab maupun diakritik Latin lanjutan (mis. `Bell MT`), alihkan **hanya** run berkarakter Arab (`[\u0600-\u06FF]`) atau diakritik lanjutan (`[\u0100-\u024F\u1E00-\u1EFF]`) ke font fallback yang jelas (`Times New Roman` atau `Sakkal Majalla` sesuai artikel terbitan terbaru jurnal) dengan ukuran `w:sz` dan `w:szCs` yang identik.
   * Seragamkan selalu `<w:pPr><w:rPr>` (*paragraph mark*) agar kursor di akhir paragraf Word tidak melompat ke ukuran/jenis font bawaan template yang berbeda.
5. **Pola Aman Simpan Windows (`PermissionError` Fallback):** Saat membangun `.docx` lewat Python di Windows, berkas target kerap terkunci jika masih terbuka di Microsoft Word. Selalu bungkus `doc.save(out)` dalam blok `try/except PermissionError` menuju nama cadangan (`_v2.docx`) agar proses rakit tidak gagal dan tidak merusak berkas yang terbuka.

---

## 9. Tata Letak Kolom Teks (*Single Column vs. Two Columns*)

* **Default Bawaan:** **1 kolom penuh** (*single column*) dari awal hingga akhir — paling stabil untuk kutipan syair Arab 2 syatar, tabel, dan sitasi Mendeley Cite.
* **2 Kolom (*Two Columns*):** Hanya diterapkan apabila template jurnal target mewajibkannya. Gunakan *continuous section break* setelah Judul/Identitas/Abstrak (bagian kepala tetap 1 kolom), lalu atur `<w:cols w:num="2" w:space="720"/>` (`0,5 in` jarak antar-kolom) pada bagian isi.

---

## 10. Gaya Sitasi & Format Referensi (Sesuai Template atau Default APA 7)

| Gaya Sitasi | Format Sitasi Dalam Teks | Umum Dipakai Pada |
| :--- | :--- | :--- |
| **APA Edisi ke-7 (Default Bawaan)** | *Author-Date*: `Ullmann (1962)` / `(Ullmann, 1962)` | Linguistik, Pendidikan Bahasa Arab, Sastra Modern, Ilmu Sosial, mayoritas jurnal Sinta/Scopus BSA |
| **Chicago (*Notes & Bibliography*)** | Catatan kaki (*Footnote*) bernomor + Bibliografi | Sejarah Islam, Filologi Klasik, Studi Humaniora Tradisional |
| **Turabian** | Varian ringkas Chicago (*Notes-Bibliography* atau *Author-Date*) | Skripsi/Tesis PTKIN & Studi Keislaman |
| **MLA Edisi ke-9** | *Author-Page*: `(Ullmann 159)` + *Works Cited* | Kritik Sastra & Humaniora Barat |
| **IEEE** | Numerik siku `[1]`, `[2]` urut kemunculan | Linguistik Komputasional, NLP Arab, Teknik |

> **Aturan Konsistensi:** Jangan pernah mencampur dua gaya sitasi dalam satu naskah (mis. memakai *bodynote* APA sekaligus *footnote* referensi di tempat lain, kecuali *footnote* murni hanya untuk catatan penjelas substantif bila diizinkan jurnal).
