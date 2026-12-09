# Rubrik Fact-Checking, Matriks Konsolidasi Multi-Sumber, & Ilustrasi Kasus Anonim

Dokumen ini menjadi panduan operasional bagi agen AI untuk menguji kritik, saran, atau review dari **satu, dua, atau lebih penelaah** (dosen pembimbing, penguji, reviewer jurnal, editor, maupun audit AI) terhadap bukti fisik, sambil menjaga penuh **privasi pengguna dan privasi naskah yang dirujuk**.

---

## 1. Rubrik Putusan Verifikasi

| Putusan | Kriteria Bukti Fisik | Tindakan Agen AI |
| :--- | :--- | :--- |
| **`SALAH / MISLEADING`** | Bertentangan langsung dengan teks verbatim PDF buku teori/metode, kitab tata bahasa standar, dataset asli, atau XML dokumen fisik | **Tolak** dengan kutipan nomor bab/halaman cetak & alasan ringkas; jangan ubah naskah mengikuti klaim salah; siapkan catatan sanggahan sopan bila diperlukan untuk *rebuttal* |
| **`SEBAGIAN BENAR`** | Akar persoalannya nyata, tetapi diagnosis teknis atau usulan perbaikannya berlebihan/keliru sebagian | **Ambil inti yang tepat** (mis. tambah glosa ringkas atau perhalus diksi), tolak bagian yang menyalahi fakta fisik |
| **`BENAR`** | Terbukti 100% di lokasi paragraf, dataset, XML, atau perbandingan langsung dengan PDF fisik | **Masukkan ke rencana perbaikan prioritas** |
| **`KONFLIK ANTAR-PENELAAH`** | Sumber A meminta perubahan X sementara Sumber B meminta Y pada bagian yang sama | **Uji keduanya ke bukti fisik & template jurnal**; sajikan rekomendasi berbasis bukti + minta konfirmasi penulis |

---

## 2. Template Matriks Konsolidasi Kritik Multi-Sumber (2+ Penelaah)

Ketika pengguna memberikan masukan dari dua atau lebih pihak (mis. `Reviewer 1`, `Reviewer 2`, dan `Audit AI`), susun matriks konsolidasi berikut sebelum bertindak:

| No. | Isu / Lokasi Naskah | Sumber A (mis. Reviewer 1) | Sumber B (mis. Reviewer 2 / Pembimbing) | Sumber C (mis. Audit AI) | Hubungan | Bukti Fisik Terverifikasi | Putusan & Tindak Lanjut |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | Atribusi konsep di Bab Metode | Minta cek ulang bab rujukan teori | — | Menuduh konsep tidak ada di buku utama | Saling melengkapi | PDF buku primer Bab 8 hlm. 213 memuat konsep secara eksplisit (diadopsi dari tokoh lain) | **SEBAGIAN BENAR:** Pertahankan rujukan bab, tambahkan keterangan adopsi tokoh asal |
| 2 | Mode tabel vs. narasi | Minta tambah tabel ringkasan | Minta naskah tetap narasi murni ringkas | — | **KONFLIK** | Template jurnal mengizinkan keduanya | **KONFLIK:** Sajikan opsi ke penulis untuk memilih Mode A (narasi) atau Mode B (tabel hitam-putih) |
| 3 | Metadata & URL Daftar Pustaka | Menyoroti beberapa halaman/DOI janggal | — | Menyoroti URL `archive.org` | **SEPAKAT** | Audit PDF fisik membuktikan selisih halaman & 10+ URL polusi | **BENAR (Prioritas Tinggi):** Sinkronkan seluruh entri dengan PDF fisik & hapus polusi URL |

---

## 3. Ilustrasi Kasus Anonim untuk Arahan Agen AI (Menjaga Privasi Pengguna & Naskah)

Seluruh contoh di bawah ini merupakan **pola jebakan faktual anonim** (tanpa menyebutkan identitas pengguna, institusi, berkas pribadi, maupun judul naskah khusus) yang sering muncul saat memverifikasi ulasan pihak ketiga pada artikel ilmiah Bahasa dan Sastra Arab:

### 3.1. Pola Klaim Pihak Ketiga yang Sering Terbukti `SALAH / MISLEADING` (Karena Tidak Membuka PDF/Kitab Fisik)
1. **Menuduh konsep teori "salah bab" hanya karena membaca judul bab Daftar Isi:**
   * *Pola klaim:* Penelaah/AI menuduh konsep *shifts in application* tidak mungkin ada di Bab VII *Ambiguity* pada buku `Ullmann (1962)` hanya dari judul babnya.
   * *Cara membantah berbasis PDF:* Buka PDF fisik `Ullmann (1962)`, verifikasi bahwa *shifts in application* memang dibahas sebagai sumber polisemi pertama di **Bab 7 (hlm. 159–161 & 167)** (dengan pengantar di Bab 5 hlm. 124–125).
2. **Menuduh istilah lintas tokoh "tidak ada di buku utama" alih-alih mengecek adopsi eksplisit:**
   * *Pola klaim:* Penelaah menuduh istilah *tenor–vehicle–ground* salah jika dikaitkan dengan Bab VIII `Ullmann (1962)`.
   * *Cara membantah berbasis PDF:* Di **Bab 8 (hlm. 213)** dan *Subject Index* (hlm. 275), Ullmann memang membahas ketiganya secara langsung dengan menulis *"In Dr. Richards's terminology..."*. Solusi akuratnya adalah **menyebut atribusi adopsi dari I. A. Richards**, bukan menghapus rujukan Bab 8 Ullmann.
3. **Menuduh istilah gaya bahasa tidak disebut buku primer:**
   * *Pola klaim:* Penelaah meragukan keberadaan *double entendre* dalam `Ullmann (1962)`.
   * *Bukti PDF:* Disebut eksplisit di **Bab 7 (hlm. 189)** (*Ambiguity as a Device of Style*) dan **Bab 4 (hlm. 100)**.
4. **Salah mengoreksi *ta' marbutah* pada susunan *idafah* tunggal non-diakritik:**
   * *Pola klaim:* Penelaah mengira bentuk transliterasi `-at` (mis. `Qasidat al-'Asr` atau `Mu'allaqat al-Sya'ir`) adalah bentuk jamak lalu menyuruh mengubahnya menjadi `-ah`.
   * *Bukti kitab gramatika:* `Ryding (2005, hlm. 24, 212)` dan `Wright & Caspari (1896, Vol. 1 hlm. 7)` mewajibkan pelafalan `-at` pada *ta' marbutah* tunggal di posisi *mudaf*.
5. **Salah mengoreksi *ya' al-mutakallim al-maftuhah* (`ـِيَ`) menjadi bentuk tanpa *fathah* atau menuduhnya bentuk feminin:**
   * *Bukti kitab gramatika:* `Wright & Caspari (1896, Vol. 1 §185 Rem. d hlm. 101 & §317 Rem. a hlm. 252)` menegaskan bahwa `ـِيَ` (mis. `كِتَابِيَ` / `بَيْتِيَ`) adalah varian klasik/puitis sahih untuk 1sg posesif; cukup beri glosa 1 frasa agar pembaca awam tidak keliru.
6. **Terkecoh artefak tampilan RTL Arab saat memeriksa rentang halaman Daftar Pustaka:**
   * *Pola klaim:* Penelaah menuduh rentang halaman artikel Arab terbalik (mis. terbaca `488–433` di layar chat) padahal di XML `.docx` dan PDF fisik tercetak normal `433–488`. Selalu cek string mentah di XML/PDF sebelum percaya keluhan tampilan arah teks!

### 3.2. Pola Temuan yang Sering Terbukti `BENAR` (+ Temuan Bonus Auditor)
1. **Bug sitasi `suppress-author` hilang nama pengarang** (mis. `"merujuk teori (1962)"` pasca-*Refresh* Mendeley Cite karena nama tokoh tidak ditulis di run luar sebelum `<w:sdt>`).
2. **Temuan Bonus Khas Subagen Auditor (sering luput dari penelaah eksternal):** Melabeli nomina bersufiks pronomina posesif (mis. `بِقَوْلِي`) sebagai *"indefinit"* hanya karena tidak ber-`al-`, padahal menurut `Ryding (2005, hlm. 301–302)` nomina bersufiks pronomina berstatus **definit (`ma'rifah`)**.
3. **Selisih aritmetika hitungan data isi vs. unsur paratekstual** (mis. menghitung 6 peran sintaksis data isi lalu mencampurnya dengan 1 peran judul tanpa memisahkannya).
4. **Kontradiksi argumen internal** (mis. memakai klaim metrum *arudh* sebagai bukti di Pembahasan sambil menyatakan *"tanpa audit arudh"* di Keterbatasan Kesimpulan).
5. ***Intentional fallacy*, *overclaim*, *bold* acak, dan typo mekanis** (`pengarang sengaja...`, pengulangan berlebih kata `membuktikan`, `))`, spasi sebelum koma, `Berdasarkan dari`, `otentik`, spasi ganda).
6. **Kerusakan metadata cloud Mendeley di `MENDELEY_BIBLIOGRAPHY` & jejak metadata luar `.docx`:** Halaman/isu/DOI meleset dari PDF fisik, polusi tautan `archive.org`/OJS, penulis lembaga terpecah, serta `<dc:creator>python-docx</dc:creator>` di `docProps/core.xml`.

---

## 4. Template Surat Tanggapan Reviewer (*Rebuttal Letter* — Anti-*Wrong-Reader Recap*)

Saat membalas mitra bestari jurnal atau penguji, hindari paragraf pengantar kronologis panjang yang mengulang isi artikel. Langsung sajikan matriks tanggapan padat dan sopan berbasis bukti fisik:

| No. | Poin Penelaah (Ringkas) | Putusan & Tanggapan Berbasis Bukti Fisik | Lokasi Perubahan di Naskah |
| :--- | :--- | :--- | :--- |
| 1 | `[Komentar valid tentang kejelasan metode/data]` | **Diterima & Diperbaiki:** Menambahkan rincian kriteria batas kategori dan verifikasi data pendukung. | Bab B, Paragraf 3; Bab C.2, Tabel 1 |
| 2 | `[Komentar keliru tentang atribusi bab buku teori / kaidah gramatika]` | **Dijelaskan dengan Bukti Primer:** Terima kasih atas ketelitian penelaah. Pada buku primer (Bab X, hlm. Y), konsep tersebut memang dibahas secara eksplisit dengan pengakuan adopsi dari tokoh asal; kami menambahkan satu frasa klarifikasi atribusi agar lebih transparan bagi pembaca. | Bab C.1, Paragraf 2 |

---

## 5. Pedoman Privasi Saat Menyusun Laporan Verifikasi
* Saat menyimpan catatan audit ke dokumentasi bersama atau plugin, **anonimkan** nama penulis, NIM, surel, jalur direktori komputer lokal pribadi, dan nama berkas pribadi.
* Di dalam sesi kerja aktif bersama pengguna sendiri, laporkan lokasi paragraf dan bukti halaman secara presisi pada berkas kerja yang sedang ditangani tanpa mempublikasikan informasi sensitif ke luar ruang kerja.
