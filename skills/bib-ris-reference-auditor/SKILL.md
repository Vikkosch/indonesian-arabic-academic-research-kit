---
name: bib-ris-reference-auditor
description: >-
  Identify, verify, normalize, and audit complete bibliographic metadata in .bib
  (BibTeX) and .ris (Research Information Systems) files against physical source
  files (PDF, DOCX, TXT, web/DOI) for clean Mendeley, Zotero, JabRef, and
  LaTeX/Word workflows. Use when building, auditing, fixing, or synchronizing
  .ris/.bib reference databases, fixing institutional or mononym authors,
  eliminating generic journal URL pollution, or verifying 1-to-1 file parity.
---

# `.bib` & `.ris` Reference Identification, Audit & Normalization

Skill ini membakukan prosedur identifikasi metadata bibliografi dari berkas fisik (PDF/DOCX/TXT/DOI) dan teknik penyesuaian berkas `.ris` serta `.bib` agar akurat 100%, bebas polusi URL, selaras dua arah dengan naskah, serta aman diimpor ke **Mendeley Reference Manager**, **Zotero**, **JabRef**, dan **BibTeX/BibLaTeX**.

---

## 1. Prinsip Wajib Akurasi Bibliografi

1. **Verifikasi Halaman Muka, Header, & Halaman Akhir (*First/Last-Page Ground Truth*):**  
   Dilarang menebak metadata hanya dari nama berkas, properti PDF bawaan, atau jumlah halaman total file PDF (`len(doc)`). Selalu inspeksi **halaman awal (`1–3`)** untuk judul, penulis, afiliasi, running header/footer, serta **2 halaman terakhir PDF** untuk memastikan halaman akhir artikel (`EP`) tanpa terjebak halaman kosong penutup atau lampiran redaksi jurnal.
2. **Aturan Pengenalan Header & Penentuan Halaman Awal (`SP`):**
   * **Pisahkan *Cover Sheet* dari Laman Awal Sejati:** Repositori kampus, ResearchGate, Academia, maupun bundel majalah kerap menyisipkan halaman sampul unduhan/daftar isi di PDF halaman 1. Halaman artikel sejati (`SP`) ditandai hadirnya judul lengkap, daftar penulis, abstrak, dan penanda halaman cetak pertama pada sudut/header.
   * **Baca *Running Header* & *Footer*:** Periksa baris atas dan bawah halaman 1–2 untuk mengonfirmasi nama jurnal resmi, volume, nomor isu, tahun terbit aktual (*Published Date* vs *Received/Accepted*), ISSN, DOI, dan nomor halaman cetak. Jangan langsung percaya jika header halaman 1 masih membawa metadata template isu sebelumnya yang lupa diganti editor jurnal.
3. **Aturan Pengecualian Halaman Akhir Tiap Artikel (`EP` Exclusions):**
   * **DILARANG** menetapkan `EP` hanya dengan rumus `SP + jumlah_halaman_PDF - 1`.
   * Periksa dua halaman paling akhir pada berkas PDF dan **KECUALIKAN** halaman berikut dari perhitungan `EP` (`pages`):
     1. **Halaman sengaja dikosongkan (*blank padding page*):** halaman penyeimbang genap bertanda *"This page is intentionally left blank"*, *"Halaman ini sengaja dikosongkan"*, atau halaman nyaris kosong yang hanya memuat running header dan nomor halaman. (Contoh nyata: jika PDF berhalaman 1–16 dan halaman 16 bertuliskan blank, maka `EP` sah = **15**, bukan 16).
     2. **Halaman belakang redaksi / penerbit (*trailing editorial back-matter*):** halaman ucapan terima kasih mitra bestari (*list of reviewers*), dewan redaksi (*editorial board*), *author guidelines*, *call for papers*, daftar isi isu, iklan buku, atau lembar hak cipta repositori di ekor PDF.
     3. **Halaman kosong akhiran buku/pindaian:** lembar kosong akhir pindaian atau halaman sampul belakang (*back cover*).
   * **Kasus Khusus *Article Number* (*eLocator*):** Jurnal modern (seperti seri *Elsevier/Ampersand*, *Frontiers*, *MDPI*) memakai nomor artikel alfanumerik/6 digit pada header (contoh: `Ampersand 11 (2023) 100143`), sementara sudut halaman PDF hanya menampilkan nomor internal `1..8`. Untuk skema ini, gunakan **article number** (`100143`) sesuai ketentuan APA 7 / Crossref, bukan menuliskan `1-8` secara keliru.
   * **Definisi `EP` Sah:** Halaman paling akhir yang masih memuat **paragraf penutup, catatan akhir, atau baris terakhir Daftar Pustaka/Referensi artikel tersebut**.
4. **Aturan Pemblokiran Zona Daftar Pustaka (*References Metadata Blacklist*):**
   * **Bedakan Penghitungan Halaman vs. Pengambilan Metadata:** Halaman Daftar Pustaka (*References / Bibliography / Daftar Pustaka / المصادر والمراجع*) **tetap dihitung** dalam rentang `EP`, **TETAPI seluruh badan teks Daftar Pustaka dilarang keras dipakai sebagai sumber ekstraksi metadata** (`DOI`, `Author`, `Title`, `Year`, `Volume`, `pp.`).
   * **Cegah *False DOI Hijacking* & Angka Dapus:** Jangan pernah mengambil `doi.org/...`, tahun terbit `(2019)`, atau angka halaman (`pp. 171-196`) dari baris bawah halaman akhir artikel (yang sering kali adalah DOI/halaman rujukan orang lain di akhir Dapus). DOI artikel induk hanya sah diambil dari halaman awal (`1–2`), kotak *Article Info*, atau *running header* resmi penerbit.
5. **Aturan Presisi Verbatim & Anti-Halusinasi Kemiripan (Nama, Judul, Penerbit, Tahun):**
   * **Varian Ejaan Nama (`Mohammed` vs. `Muhammad` / `Sugiyono` vs. `Sugiono`):** Pertahankan ejaan **persis huruf demi huruf** sesuai dokumen fisik/halaman artikel asli. Dilarang mengoreksi atau menebak varian ortografi seperti `Mohammed / Mohammad / Muhammad / Muhamad / Moh.`, `Sugiyono / Sugiono / Sugino`, `Susiawati / Suswandi`, atau `Al-Fairuzabadi / Al-Firuzabadi` dari ingatan.
   * **Disambiguasi Judul & Edisi Mirip:** Bila dua berkas memiliki judul hampir sama (misalnya dua cetakan kitab klasik atau buku metode edisi revisi), wajib pisahkan lewat subjudul, nama editor/*muhaqqiq*, penerbit, ISBN, tahun edisi, dan jalur `L1`/`file` masing-masing tanpa mencampur metadata antaredisi.
   * **Ketelitian Nama Penerbit Mirip & Konflik Tahun:** Verifikasi halaman hak cipta/kolofon untuk membedakan penerbit bernama dekat (mis. `Dar al-Fikr` vs. `Dar Ihya' al-Turats`). Jika muncul konflik antara tahun header jurnal, DOI, *published online*, dan cetakan ulang PDF, catat kejelasan faktanya di `N1`/`note`. Apabila satu penulis menerbitkan dua karya di tahun yang sama, tandai kemungkinan tabrakan APA (`2025a`, `2025b`).
6. **Paritas 1-to-1 Berkas Fisik (`L1` / `file`):**  
   Pertahankan korespondensi 1-to-1 antara berkas fisik di direktori referensi lokal dan entri pada `.ris` dan `.bib`:
   * RIS: `L1  - D:\path\ke\references\Nama File.pdf` (satu entri, satu `L1` yang valid).
   * BibTeX: `file = {D:/path/ke/references/Nama File.pdf}` (gunakan `/` agar aman lintas parser BibTeX/Mendeley/JabRef).
7. **Anti-Polusi URL (*No Generic URL Pollution*):**  
   * **DILARANG** menyertakan tag beranda jurnal atau halaman unduhan umum (`UR  - https://...` pada `.ris` atau `url = {...}` pada `.bib`) pada artikel jurnal atau buku yang sudah punya DOI/ISBN, karena memicu teks *"Retrieved from..."* yang kotor dalam gaya APA dan mengacaukan tautan file lokal di Mendeley.
   * Satu-satunya pengidentifikasi daring standar untuk jurnal adalah **DOI** (`DO  - 10.xxxx/...` pada RIS, `doi = {10.xxxx/...}` pada BibTeX).
   * Pengecualian sah hanya untuk sumber primer berbasis web non-jurnal (misal arsip puisi web seperti Al-Diwan) memakai `TY  - ELEC` (RIS) / `@misc` (BibTeX).
8. **Kesesuaian Cakupan Jilid Fisik (Untuk Karya Klasik / Multi-Jilid):**  
   Jika pindaian fisik lokal hanya memuat jilid tertentu (misalnya *Tāj al-'Arūs* Jilid 7 atau *Lisān al-'Arab* Jilid 1–2), catat nomor jilid (`VL`/`volume`) dan jelaskan cakupan babnya secara jujur di tag `N1` (RIS) / `note` (BibTeX) agar peneliti tidak mengutip entri kata dari jilid yang tidak dimiliki.
9. **Batas `edition <= 20` Karakter Mendeley & Keseimbangan Kurung Kurawal BibTeX:**
   * **Mendeley Reference Manager menolak diam-diam entri dengan panjang kolom `edition` (`ET` di RIS / `edition` di BibTeX) lebih dari 20 karakter** (misalnya `"Edisi yang Diperbarui, Cet. 16"` = 30 karakter gagal masuk; ringkas menjadi `"Ed. Diperbarui"` <= 20 karakter dan pindahkan rincian cetakan ke `note`/`N1`).
   * Selalu jalankan *strict brace-balance parser* di `bib_ris_auditor.py` untuk menangkap kesalahan kurung kurawal tutup di dalam transliterasi ASCII (mis. `Tad}a>dd`) yang memotong field `title` dan merusak field `file = {...}` di bawahnya.
10. **Deduplikasi (`No Duplicates Except Different File Extension Types`), Subset Tersitir, & Paket <= 20 Berkas AI:**
    * Bersihkan duplikat biner (SHA-256) maupun duplikat ekstensi sejenis (`dedup`), pilih kualitas OCR/resolusi tertinggi, dan pertahankan pengecualian sah hanya bila format ekstensinya berbeda (mis. `.pdf` cetak + `.txt` korpus pencarian cepat).
    * Gunakan `subset` untuk mengekspor tepat N entri yang disitir di artikel (agar koleksi Mendeley tidak tercemar berkas yang gugur kurasi), serta gunakan [ai_context_bundler.py](references/ai_context_bundler.py) bila jumlah berkas melebihi kuota unggah 20 file asisten AI.

---

## 2. Alur Kerja 5 Tahap Identifikasi & Penyesuaian

### Tahap 1: Ekstraksi Bukti Primer (Halaman Awal, Header, Halaman Akhir), Verifikasi Visual PNG (CMap Rusak), & Cek Silang DOI
1. Jalankan pemindaian otomatis folder referensi menggunakan [bib_ris_auditor.py](references/bib_ris_auditor.py) mode `peek` untuk memeriksa halaman awal (`1–2`), running header/footer, serta **2 halaman terakhir PDF** guna mendeteksi halaman kosong penutup atau *article number*.
2. **Protokol Verifikasi Visual PNG untuk PDF Arab / Multibahasa Ber-CMap Rusak:**  
   Jika ekstraksi teks PDF menghasilkan karakter Arab acak, angka terbalik, atau selisih volume/isu/halaman yang mencurigakan dibandingkan metadata jurnal, **JANGAN percaya teks hasil ekstraksi saja**. Render halaman 1 dan halaman terakhir PDF ke gambar PNG (`pymupdf` `page.get_pixmap(dpi=150)`) lalu baca secara visual.  
   *Studi kasus nyata:* Pada artikel `Miliani & Laouidji (2021)`, lapisan teks PDF yang ber-CMap rusak mengekstrak `4(4), 202-222`, sedangkan verifikasi visual PNG halaman 1 membuktikan terbitan resminya adalah `4(3), 228-245`.
3. Jika berkas memiliki DOI, cocokkan metadata lokal dengan Crossref REST API atau alat pihak ketiga pada [third-party-tools.md](references/third-party-tools.md) (ingat: apabila metadata online/Mendeley berbeda dengan bukti cetak di header/footer artikel PDF yang dipegang—misal selisih `EP` atau salah tautan DOI—prioritaskan audit visual halaman artikel asli dan konfirmasi langsung ke DOI tersebut).

### Tahap 2: Standardisasi Penulis, Lembaga, Mononim, & Aksara Arab
Terapkan aturan penulisan penulis agar tidak pecah saat diimpor Mendeley/Zotero/BibTeX (rincian lengkap di [format-rules-and-quirks.md](references/format-rules-and-quirks.md)):
* **Penulis Perseorangan:** `Family, Given` (RIS: satu baris `AU  -` per penulis; BibTeX: pisahkan antar penulis dengan ` and `).
* **Penulis Lembaga / Organisasi (KRITIS):**
  * Di `.bib`: wajib kurung kurawal ganda `author = {{Majma‘ al-Lughah al-‘Arabiyyah}}` agar parser BibTeX tidak memecahnya menjadi nama depan dan belakang.
  * Di `.ris`: banyak parser termasuk Mendeley salah memotong `AU  - Nama Lembaga` tanpa koma menjadi `given=Nama`, `family=Lembaga`. Gunakan koma trailing bila didukung target parser (`AU  - Majma‘ al-Lughah al-‘Arabiyyah,`) dan **WAJIB periksa ulang** setelah impor di Mendeley Reference Manager (ubah tipe author menjadi *Institution/Organization*).
* **Penulis Satu Kata (Mononim Indonesia, mis. `Sugiyono`, `Mahsun`, `Azwardi`):**
  * Di `.bib`: tulis `author = {Sugiyono}` (atau `author = {{Sugiyono}}`) tanpa pengulangan ganda `Azwardi, Azwardi` kecuali memang disyaratkan sistem pengindeks.
  * Di `.ris`: tulis `AU  - Sugiyono,` atau `AU  - Sugiyono` (uji di manajer referensi tujuan agar tidak memunculkan inisial kosong).

### Tahap 3: Pemetaan Tipe & Field `.ris` <-> `.bib`
Pastikan setiap entri di `.ris` memiliki kembaran persis di `.bib` dengan tipe yang sepadan (`TY  - JOUR` <-> `@article`, `TY  - BOOK` <-> `@book`, `TY  - ELEC`/`GEN` <-> `@misc`, `TY  - CHAP` <-> `@incollection`). Lihat template terverifikasi pada [examples.ris-bib.md](references/examples.ris-bib.md).

### Tahap 4: Kebijakan Profil Diakritik vs. Non-Diakritik (Default: Non-Diakritik + Pengecualian Berbasis PDF Asli), Encoding, & Sintaks Ketat
* **Default Wajib — Profil Non-Diakritik (Latin Polos / Plain ASCII):** Kecuali pengguna secara eksplisit meminta transliterasi diakritik ilmiah penuh (IJMES/ALA-LC), jadikan **Profil Non-Diakritik** sebagai standar bawaan:
  * **Profil Non-Diakritik (Default):** Transliterasi nama dan judul Arab/asing ditulis tanpa makron atau titik bawah (`Al-Firuzabadi`, `Ibn Faris`, `Saldana`, `Mu'jam Maqayis al-Lughah`).
  * **Pengecualian Resmi Berbasis PDF Asli:** Diperbolehkan memakai diakritik pada **Daftar Pustaka, pembuatan `.ris`/`.bib`, referensi Mendeley, dan sitasi** apabila **berkas PDF/sumber aslinya benar-benar bertuliskan diakritik secara eksplisit** pada halaman muka/judul/nama penulisnya. **Namun apabila ragu atau ejaan sumber asli tidak konsisten, kembali ke Non-Diakritik.**
  * **Profil Diakritik Ilmiah Penuh (Opsional bila Diminta — IJMES / ALA-LC):** Memakai diakritik lengkap secara seragam di seluruh batang tubuh, sitasi SDT Mendeley, maupun Daftar Pustaka.
  * Di luar pengecualian terverifikasi PDF asli di atas, dilarang mencampur kedua profil secara acak (*hybrid mixing*).
* Simpan `.ris` dan `.bib` selalu dalam **UTF-8 tanpa BOM** agar judul/nama Arab maupun diakritik terbaca mulus lintas platform (hindari kode aksen LaTeX seperti `{\`a}` untuk target Mendeley/Zotero).
* Pastikan setiap blok `.ris` diakhiri baris persis `ER  -` dan setiap blok `.bib` memiliki kurung kurawal `{}` seimbang tanpa koma hilang di akhir field.
* Jika judul `.bib` memuat akronim huruf besar atau nama kitab/puisi khusus yang tidak boleh diturunkan menjadi *lowercase* oleh gaya APA/BibTeX, bungkus kata tersebut dengan `{...}`, contoh: `{Kamus Al-Munawwir Arab-Indonesia Terlengkap}`.

### Tahap 5: Audit Otomatis Menyeluruh & Audit Cloud Mendeley (`MENDELEY_BIBLIOGRAPHY`) vs. PDF Lokal
Jalankan [bib_ris_auditor.py](references/bib_ris_auditor.py) untuk memastikan 0 galat pada lima gerbang:
```bash
python references/bib_ris_auditor.py audit "path/to/references" --ris "path/to/import.ris" --bib "path/to/import.bib" --docx "path/to/manuscript.docx" --allowed-domains "doi.org"
python references/bib_ris_auditor.py dedup "path/to/references"
python references/bib_ris_auditor.py check-doi --ris "path/to/import.ris"
python references/bib_ris_auditor.py subset --ris "master.ris" --bib "master.bib" --keys "Key1,Key2" --out-prefix "cited_only"
python references/ai_context_bundler.py plan "path/to/references" --max-slots 16 --max-mb 22
```
1. Pastikan seluruh cek berikut bernilai nol: `missing_files=0`, `url_pollution=0`, `bib_syntax_errors=0`, `edition_too_long=0`, `backup_residuals=0`, `institution_brace_warnings=0`, `ris_bib_mismatch=0`, dan (jika opsi `--docx` diberikan) `uncited_in_docx=0`, `docx_url_pollution=0`, serta `docx_diacritics=0` (pada profil default Non-Diakritik).
2. **Audit Sinkronisasi `MENDELEY_BIBLIOGRAPHY` (Cloud) vs. PDF/RIS Lokal:**  
   Skrip `bib_ris_auditor.py --docx` otomatis mendeteksi apakah Daftar Pustaka naskah tersimpan di dalam body-level `<w:sdt>` (`MENDELEY_BIBLIOGRAPHY`) atau paragraf manual. Jangan berasumsi Daftar Pustaka hasil *Insert Bibliography* Mendeley Cite sudah akurat 100%: metadata cloud Mendeley kerap menarik volume/isu/halaman usang, menyelipkan URL `archive.org`/Mandumah/ASJP/OJS kampus, atau memunculkan entri duplikat tak terpakai (`2023a`/`2023b`). Audit setiap entri terhadap bukti PDF fisik lokal!

---

## 3. Limitasi Teknis & Batasan Otomasi Wajib

Agen AI wajib menyampaikan batasan berikut secara jujur dan transparan:

1. **PDF Pindaian Tanpa Lapisan OCR (*Image-Only PDF*):**  
   Ekstraksi teks otomatis (`pymupdf`) akan mengembalikan string kosong (`len=0`). Verifikasi metadata (penulis, tahun, penerbit, kolofon, halaman akhir) WAJIB dilakukan melalui inspeksi visual PNG atau pembacaan manual oleh peneliti.
2. **PDF Arab / Multibahasa dengan Font CMap Rusak:**  
   Meskipun PDF memiliki lapisan teks, font lama/non-standar pada jurnal berbahasa Arab kerap menukar angka atau membalik urutan kata saat diekstrak. Untuk setiap anomali volume/isu/halaman, wajib lakukan konfirmasi visual PNG halaman muka & halaman akhir.
3. **Jurnal yang Tidak Mencantumkan DOI di Halaman 1–2:**  
   Beberapa jurnal hanya mencantumkan DOI di laman web OJS/Crossref, bukan di PDF cetaknya. Jika auditor menampilkan bendera `DOI_NOT_IN_P1_P2_CHECK_CROSSREF`, verifikasi langsung melalui Crossref REST API atau laman resmi jurnal — bukan menyalin DOI acak dari zona Daftar Pustaka.
4. **Perbaikan `.ris`/`.bib` Lokal Tidak Otomatis Memperbarui Cloud Mendeley:**  
   Menyunting `.ris`/`.bib` lokal maupun memperbaiki teks XML `MENDELEY_BIBLIOGRAPHY` di `.docx` **tidak** mengubah entri lama yang sudah telanjur tersimpan di database cloud Mendeley Reference Manager pengguna. Pengguna tetap perlu mengimpor ulang `.ris` bersih (dan menghapus entri lama duplikat) atau mengedit entri bermasalah di aplikasi Mendeley agar tombol *Refresh* di Word tidak menimpa perbaikan lokal.
5. **Karya Klasik & Buku Multi-Jilid:**  
   Penghitungan `SP–EP` otomatis berbasis jumlah halaman PDF hanya berlaku untuk artikel jurnal (`TY  - JOUR`). Untuk buku cetak, kitab klasik bertahqiq, dan kamus multi-jilid, validasi edisi, tahun cetak, muhaqqiq, dan jilid fisik tetap harus diperiksa dari halaman hak cipta/kolofon.
