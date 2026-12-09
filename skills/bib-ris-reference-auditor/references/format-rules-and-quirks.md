# Aturan Format, Pemetaan Tag `.ris` <-> `.bib`, & Teknik Penyesuaian

Dokumen ini merinci spesifikasi teknis penulisan dan konversi `.ris` serta `.bib` yang teruji menghadapi keanehan (*quirks*) parser Mendeley Reference Manager, Zotero, JabRef, dan BibTeX/BibLaTeX.

---

## 1. Tabel Pemetaan Tag Standar (RIS <-> BibTeX <-> CSL-JSON)

| Unsur Metadata | Tag RIS | Field BibTeX | Field CSL-JSON (Mendeley Cite) | Keterangan Kritis |
| :--- | :--- | :--- | :--- | :--- |
| Tipe Karya | `TY` (`JOUR`, `BOOK`, `CHAP`, `ELEC`, `THES`) | `@article`, `@book`, `@incollection`, `@misc`, `@phdthesis` | `"type": "article-journal" / "book"` | Harus baris pertama blok RIS (`TY  - ...`) |
| Citation Key | `ID` | Key pembuka `@article{Key,...}` | `citation-key` | Gunakan `PenulisTahun` unik tanpa spasi (`Ullmann1962`) |
| Judul | `TI` (atau `T1`) | `title = {...}` | `"title"` | Di BibTeX, lindungi huruf kapital wajib dengan `{APA}` atau `{Al-Munawwir}` |
| Penulis | `AU` (satu baris per orang) | `author = {A and B}` | `"author": [{"family":..., "given":...}]` | Lembaga di BibTeX wajib `{{Nama Lembaga}}` |
| Editor / Muhaqqiq | `ED` | `editor = {...}` | `"editor"` | Wajib diisi untuk kitab klasik bertahqiq (`Tahqiq Harun`) |
| Tahun Terbit | `PY` (`YYYY`) | `year = {YYYY}` | `"issued": {"date-parts": [[YYYY]]}` | Tahun cetak/edisi terbitan yang dipegang di file lokal |
| Nama Jurnal | `JO` (atau `T2`, `JF`) | `journal = {...}` | `"container-title"` | Gunakan `JO` agar Mendeley & Zotero membacanya seragam |
| Volume & Isu | `VL`, `IS` | `volume`, `number` | `"volume"`, `"issue"` | Hindari menggabung vol dan no dalam satu field |
| Halaman | `SP` dan `EP` | `pages = {sp-ep}` | `"page": "sp-ep"` | RIS wajib memisah `SP` (awal) dan `EP` (akhir) |
| Penerbit & Kota | `PB`, `CY` | `publisher`, `address` | `"publisher"`, `"publisher-place"` | Wajib untuk `@book` |
| Pengidentifikasi | `DO` / `SN` | `doi` / `isbn` / `issn` | `"DOI"` / `"ISBN"` / `"ISSN"` | Simpan nilai DOI murni `10.xxxx/...` (tanpa prefix `https://doi.org/`) atau konsisten satu bentuk |
| Lampiran Fisik | `L1` | `file = {D:/.../file.pdf}` | *(disimpan Mendeley Desktop/Local)* | Gunakan path absolut kanonikal; `/` pada BibTeX mencegah error escape `\` |
| Catatan Audit | `N1` | `note = {...}` | `"note"` | Catat edisi spesifik, jilid parsial, atau selisih tahun cetak |
| Akhir Entri | `ER  -` | `}` penutup | — | Baris penutup wajib pada RIS; harus berakhir spasi `ER  -` |

---

## 2. Teknik Penyesuaian Kasus Sulit (*Edge Cases & Quirks*)

### 2.1. Nama Lembaga / Institusi (Mencegah Pemecahan di Mendeley)
* **Masalah Umum:** Menulis `author = {Majma‘ al-Lughah al-‘Arabiyyah}` (tanpa kurung ganda) di `.bib` atau `AU  - Majma‘ al-Lughah al-‘Arabiyyah` di `.ris` membuat parser mengira kata terakhir adalah *surname* (`family: al-Lughah al-‘Arabiyyah`, `given: Majma‘`), sehingga sitasi APA berubah rusak menjadi `(al-Lughah al-‘Arabiyyah, 2004)`.
* **Penyesuaian `.bib`:** Wajib bungkus kurung kurawal ganda:
  `author = {{Majma‘ al-Lughah al-‘Arabiyyah}}`
* **Penyesuaian `.ris`:** RIS tidak memiliki sintaks kurung ganda universal. Sebagian parser (Zotero/EndNote) mengenali tanda koma di ujung (`AU  - Majma‘ al-Lughah al-‘Arabiyyah,`) sebagai nama tunggal, namun parser Mendeley Reference Manager sering tetap perlu dikonfirmasi ulang di UI Mendeley dengan mengklik field Author dan memilih opsi **Institution/Organization**.

### 2.2. Penulis Indonesia Bermarga Tunggal (*Mononym*)
* **Masalah Umum:** Penulis Indonesia seperti `Sugiyono` atau `Mahsun` hanya memiliki satu kata nama. Jika ditulis `AU  - Sugiyono, Sugiyono`, sebagian gaya sitasi akan mencetak `Sugiyono, S. (2013)`.
* **Penyesuaian `.bib`:** `author = {{Sugiyono}}` (melindungi agar tetap dibaca sebagai satu kesatuan nama tanpa dipecah).
* **Penyesuaian `.ris`:** `AU  - Sugiyono,` (atau uji impor ke manajer referensi target lalu cek hasil preview Daftar Pustaka).

### 2.3. Nama Arab dengan Partikel `Al-`, `Ibn`, dan Diakritik
* **Partikel `Al-` dan `Ibn`:** Tulis konsisten sepanjang `.ris`, `.bib`, dan naskah (`Al-Fairūzābādī, Majd al-Dīn Muḥammad ibn Ya‘qūb` atau `Ibn Fāris, Aḥmad`), sehingga pengurutan alfabetis APA menempatkan `Al-Fairūzābādī` di huruf `A` dan `Ibn Fāris` di huruf `I`.
* **Escaping LaTeX vs Unicode UTF-8:** Untuk Mendeley, Zotero, dan Word modern, **selalu gunakan UTF-8 murni** (`Mu‘jam Maqāyīs al-Lughah`), **jangan** memakai kode aksen LaTeX lama (`{\`a}` atau `\={u}`), karena Mendeley Reference Manager sering mencetak kurung kurawal atau backslash secara literal di Word.
* **Judul Mengandung Teks Arab RTL:** Dapat dimasukkan langsung dalam UTF-8 (misal `Semantic Change in Ancient Arabic Poetry (التغير الدلالي في الشعر العربي القديم)`), atau gunakan transliterasi resmi + terjemahan Inggris dalam tanda kurung siku `[...]` di `TI`/`title` sesuai standar APA 7.

### 2.4. Larangan Polusi URL & Cara Membersihkannya
* Banyak database jurnal mengekspor `.ris`/`.bib` dengan membawa `UR  - https://ejournal.kampus.ac.id/index.php/jurnal/article/view/123` meskipun `DO  - 10.xxx` sudah ada, atau `L1` lokal sudah terpasang.
* Saat mengaudit `.ris`: hapus seluruh baris `^UR\s+-` kecuali pada entri bertipe web murni (`TY  - ELEC` / sumber puisi daring).
* Saat mengaudit `.bib`: hapus seluruh baris `^\s*url\s*=` kecuali pada `@misc` sumber web murni.

### 2.5. Karakter `&` dalam BibTeX & RIS
* Dalam file `.bib`, karakter `&` pada nama jurnal atau judul (misal `Studia Islamica & Arabica`) aman di dalam `{...}` untuk sebagian besar importer (Mendeley/Zotero), kecuali jika dikompilasi langsung dengan mesin LaTeX (`pdflatex`), di mana harus ditulis `\&`. Untuk target Mendeley/Word, hindari `\&` agar tidak ikut tercetak backslash-nya.

### 2.6. Batas Panjang `edition <= 20` Karakter di Mendeley Reference Manager (Temuan Lapangan Kritis)
* **Gejala Bug:** Ketika mengimpor `.bib` atau `.ris` buku ke Mendeley Reference Manager, satu entri buku gagal masuk secara diam-diam (*silent reject*) meskipun sintaks BibTeX-nya tampak normal.
* **Akar Masalah:** Skema kolom `edition` (`ET` pada RIS / `edition` pada BibTeX) di Mendeley memiliki batas panjang keras **maksimal 20 karakter** (contoh gagal: `edition = {Edisi yang Diperbarui, Cet. 16}` = 30 karakter).
* **Solusi Wajib:** Ringkas nilai `edition`/`ET` menjadi `<= 20` karakter (mis. `edition = {Ed. Diperbarui}` atau `edition = {Cet. 16}`), lalu pindahkan rincian lengkap cetakan ke field `note` / `N1`.

### 2.7. Keseimbangan Kurung Kurawal BibTeX & Validasi DOI Salah Cetak via Crossref
* Hindari sistem transliterasi ASCII lama yang menyisipkan tanda `}` di tengah judul (mis. `Tad}a>dd`), karena menutup field `title` secara prematur dan merusak field `file = {...}` di bawahnya.
* Sebagian artikel jurnal memiliki **DOI salah cetak pada PDF** (mengembalikan HTTP 404 saat diakses, sementara DOI aktifnya memakai prefix/nomor lain di Crossref). Selalu uji via `bib_ris_auditor.py check-doi`.

---

## 3. Pengenalan Header, Laman Awal (`SP`), & Pengecualian Halaman Akhir (`EP`)

| Skenario PDF Artikel | Ciri Pengenalan di Header / Laman | Aturan Penetapan `SP` / `EP` yang Benar | Contoh Kasus Nyata |
| :--- | :--- | :--- | :--- |
| **1. Halaman Kosong Penyeimbang Genap (*Blank Padding Page*)** | Halaman paling akhir PDF bertuliskan *"This page is intentionally left blank"*, *"Halaman ini sengaja dikosongkan"*, atau nyaris kosong hanya memuat running header + nomor halaman. | **KECUALIKAN** halaman terakhir tersebut; tetapkan `EP` pada halaman terakhir yang memuat isi/daftar pustaka artikel. | PDF 16 hlm (hlm. 16 bertanda *intentionally left blank*) -> `SP = 1`, `EP = 15`. |
| **2. Lampiran Redaksi / Penerbit (*Trailing Editorial Matter*)** | Ekor PDF memuat *List of Reviewers*, *Editorial Board*, *Author Guidelines*, *Call for Papers*, indeks terbitan, atau iklan penerbit. | **KECUALIKAN** seluruh halaman editorial/iklan yang bukan bagian dari artikel. | Artikel selesai di hlm. 112, diikuti panduan penulis di hlm. 113–114 -> `EP = 112`. |
| **3. Sampul Unduhan / Front-Matter (*Cover Sheet*)** | Halaman 1 PDF berisi lembar repositori (*Downloaded from ResearchGate/JSTOR/Universitas...*) tanpa isi artikel, dan artikel baru dimulai di hlm. 2 PDF. | Gunakan halaman cetak artikel pertama di **header/sudut halaman 2 PDF** sebagai `SP`, bukan nomor PDF `1`. | Lembar cover di PDF hlm. 1, artikel bernomor cetak `43` dimulai di PDF hlm. 2 -> `SP = 43`. |
| **4. *Article Number* (*eLocator*) tanpa Rentang Halaman Terbitan** | Running header berpola `<Nama Jurnal> <Vol> (<Tahun>) <ID_Artikel>` (mis. `Ampersand 11 (2023) 100143`), sementara sudut halaman PDF hanya mencetak urutan internal `1..8`. | Gunakan **article number** (`100143`) di `pages`/`article-number` BibTeX dan sitasi APA 7; hindari menulis rentang `1-8` jika penerbit & Crossref memakai `100143`. | Artikel Elsevier *Ampersand* `100143` sepanjang 8 hlm PDF -> catat `pages = {100143}` / catatan `N1`. |
| **5. Konflik Metadata Header/Footer vs Cloud Mendeley/Crossref** | Running header/footer PDF menunjukkan DOI atau `EP` berbeda dari metadata otomatis yang tertarik saat impor Mendeley/DOI. | Verifikasi langsung halaman pertama, footer penerbit, dan halaman isi terakhir PDF fisik sebagai pemutus sengketa. | Header & footer PDF menunjukkan hlm. `1200–1206` dan DOI `.../28593`, sedangkan metadata cloud keliru mencatat `1200–1215`. |
| **6. Pindaian tanpa Lapisan Teks OCR (*Image-Only PDF*)** | Ekstraksi teks di halaman awal/akhir bernilai kosong (`len == 0`). | Wajib verifikasi visual (render gambar / baca manual sampul & kolofon akhir) sebelum menetapkan tahun dan `EP`. | Kitab/jurnal pindaian lama tanpa OCR. |
| **7. PDF Arab / Multibahasa Ber-CMap Rusak** | Ekstraksi teks menghasilkan huruf Arab acak, tanda baca meleset, atau angka volume/halaman berbeda dari tampilan mata. | **WAJIB render PNG visual** (`page.get_pixmap(dpi=150)`) halaman 1 dan halaman terakhir lalu verifikasi mata langsung. | `Miliani & Laouidji (2021)`: ekstraksi teks terbaca `4(4), 202-222`, tetapi render PNG halaman 1 membuktikan `4(3), 228-245`. |

---

## 4. Pencegahan Halusinasi Zona Daftar Pustaka & Kemiripan Ortografi

### 4.1. Jebakan Zona Daftar Pustaka (*References Metadata Blacklist Zone*)
* **Gejala Kesalahan Umum:** Ketika skrip atau AI memeriksa halaman terakhir PDF (`P8`, `P10`, `P15`), baris paling bawah sering bukan identitas artikel, melainkan entri Daftar Pustaka terakhir yang berisi DOI jurnal lain (`https://doi.org/10.15642/alfazuna...`), tahun buku lama (`2019`), atau angka halaman sitiran (`pp. 171-196`).
* **Aturan Tegas:**
  1. Halaman Dapus tetap menjadi bagian dari rentang `SP–EP` dokumen.
  2. Seluruh isi sesudah heading `References` / `Daftar Pustaka` / `Bibliography` / `المصادر والمراجع` dilarang dijadikan sumber nilai `DOI`, `PY`, `VL`, `IS`, `AU`, atau `EP` berbasis pola `pp.`.
  3. Setiap nilai `DO`/`doi` artikel wajib terkonfirmasi muncul di **halaman 1–2 artikel** atau pada **kotak *running header/footer* resmi penerbit** (bukan hanya di dalam paragraf Dapus).

### 4.2. Disambiguasi Kemiripan Nama, Judul, Penerbit, & Tahun
1. **Kemiripan Ejaan Nama (*Orthographic Drift*):**
   * Jangan pernah memaksa menukar atau menebak ejaan nama berpola mirip seperti `Mohammed` / `Mohammad` / `Muhammad` / `Muhamad` / `Moh.`, `Sugiyono` / `Sugiono` / `Sugino`, `Abdelgadir` / `Abd Elgadir`, atau `Susiawati` / `Susiwati`.
   * Selalu cek ejaan langsung pada **baris pengarang di halaman 1 artikel** (atau halaman hak cipta buku) serta nama folder/file agar tidak tertukar antara dua orang berbeda (contoh nyata: `Sugiyono` penulis buku metode penelitian vs. `Sugino` penulis artikel semantik Bahasa Arab).
2. **Kemiripan Judul & Edisi Berbeda:**
   * Jika dua entri memiliki kemiripan judul tinggi (mis. `Mu‘jam Maqāyīs al-Lughah` edisi cetak 1979 vs. berkas teks daring 2008, atau artikel bertopik mirip *Makna Leksikal dan Gramatikal* vs. *Makna Leksikal dan Kontekstual* di tahun 2025 yang sama), periksa secara terpisah penulis, jurnal, volume, tahun, penerbit, dan jalur `L1`/`file` agar tidak terjadi peleburan metadata.
3. **Kemiripan Penerbit & Konflik Tahun:**
   * Nama penerbit Indonesia/Arab kerap hanya berbeda satu frasa (`Pustaka Pelajar` vs. `Pustaka Progressif`; `Dar al-Fikr` vs. `Dar al-Fikr al-'Arabi`). Catat persis sesuai halaman balik judul/kolofon.
   * Bila ditemukan selisih tahun pada header/DOI/kolofon (misal terbitan jurnal tertulis `Vol. 9 No. 1 Tahun 2025`, sementara DOI mengandung kode `v8i2`, atau buku lokal pindaian memakai kata pengantar tahun berbeda dari nama file), pertahankan bukti resmi terverifikasi dan tuliskan keterangan silangnya di `N1` / `note`.
4. **Tabrakan Penulis Pertama + Tahun Sama (`Author + Year`):**
   * Bila ditemukan dua karya dengan **penulis pertama dan tahun yang identik** dalam satu korpus, auditor wajib memastikan apakah keduanya entri duplikat yang harus digabung atau dua karya terpisah yang butuh penanda `a`/`b` (`2025a`, `2025b`) saat sitasi APA.

### 4.3. Kebijakan Profil Diakritik vs. Non-Diakritik (Default: Non-Diakritik + Pengecualian Berbasis PDF Asli)
* **Profil Non-Diakritik (Default Bawaan):** Menggunakan huruf Latin standar tanpa makron atau titik bawah (`Al-Firuzabadi`, `Ibn Faris`, `Saldana`, `Al-Qamus al-Muhit`). Menjamin keterbacaan lintas font Word/web dan mencegah ketidaksinkronan huruf saat audit regex.
* **Pengecualian Resmi Berbasis PDF Asli:** Diperbolehkan memakai diakritik pada **Daftar Pustaka, pembuatan `.ris`/`.bib`, referensi Mendeley, dan sitasi** apabila **berkas PDF/sumber aslinya benar-benar bertuliskan diakritik secara eksplisit**. **Namun apabila ragu atau ejaan sumber asli tidak konsisten, kembali ke Non-Diakritik.**
* **Profil Diakritik Ilmiah Penuh (Opsional bila Diminta — IJMES/ALA-LC):** Menggunakan diakritik penuh (`Al-Fairūzābādī`, `Ibn Fāris`, `Saldaña`, `Al-Qāmūs al-Muḥīṭ`) secara seragam di seluruh naskah.
* **Aturan Penyelarasan:** Saat memakai **Mendeley Cite**, pastikan metadata mengikuti profil aktif naskah (dan pengecualian PDF asli yang jelas) agar tidak terjadi pencampuran ejaan secara acak.

### 4.4. Audit Sinkronisasi Cloud Mendeley (`MENDELEY_BIBLIOGRAPHY`) vs. PDF Lokal
* **Masalah Nyata di Lapangan:** Metadata di akun cloud Mendeley Reference Manager sering kali berasal dari impor otomatis lama (PDF scraper Mendeley) yang tidak akurat—misalnya menempelkan tautan `archive.org`, `search.mandumah.com`, `asjp.cerist.dz`, atau URL OJS kampus, salah mencatat nomor isu/halaman, atau menyimpan dua salinan referensi yang memicu akhiran `a`/`b` palsu (`Altohami, 2023a; 2023b`).
* **Aturan Audit & Peringatan Sinkronisasi:**
  1. Selalu baca Daftar Pustaka Word dari body-level `<w:sdt>` bertag `MENDELEY_BIBLIOGRAPHY` (bukan sekadar `doc.paragraphs`), lalu cocokkan setiap entri terhadap bukti cetak PDF fisik di folder `references/`.
  2. Ingatkan peneliti secara jujur bahwa perbaikan `.ris`/`.bib` lokal maupun penyuntingan langsung XML `MENDELEY_BIBLIOGRAPHY` **tidak** otomatis mengubah database cloud Mendeley; pengguna perlu memperbarui entri terkait di Mendeley Reference Manager agar tombol *Refresh* tidak menimpa hasil bersih tersebut.
