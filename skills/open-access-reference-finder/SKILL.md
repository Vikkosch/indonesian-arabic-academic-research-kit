---
name: open-access-reference-finder
description: >-
  Search online, fetch, and verify free open-access downloadable academic
  references, primary theories, corpus data, and literature (PDF, TXT, EPUB,
  DOCX, HTML) when existing sources are incomplete/ambiguous or when the user
  asks to find additional references ("carikan referensi lain"). Enforces 5-year
  recency (10-year fallback), Indonesian -> English -> Arabic language priority,
  5-dimension relevance evaluation, verified original abstracts (zero
  hallucination), and single or multi-links.
---

# Open-Access Reference Finder & Online Source Fetcher

Skill ini memandu agen AI mencari, membaca, memverifikasi, dan merekomendasikan sumber rujukan daring (teori, konsep, data objek, maupun artikel pembanding) secara legal, terbuka (*open-access*), dan akurat—baik secara proaktif saat rujukan/data pengguna masih kurang memadai atau ambigu, maupun saat pengguna meminta secara eksplisit (*"carikan referensi lain"*).

---

## 1. Kriteria Wajib Sumber yang Boleh Direkomendasikan

Setiap sumber yang disarankan **WAJIB** lolos seluruh 5 gerbang kriteria berikut:

1. **Terbuka, Legal, & Gratis Diunduh Pengguna (*Open-Source / Open-Access*):**
   * Hanya sumber yang dapat diakses dan diunduh **gratis** oleh pengguna tanpa langganan berbayar (*non-paywalled*).
   * **Tipe berkas yang diizinkan:** **`PDF`**, **`TXT`**, **`EPUB`**, **`DOCX`**, atau **`HTML`** (terbuka penuh, bukan sekadar cuplikan abstrak berbayar).
   * **DILARANG** membobol *paywall*, melewati kontrol akses, atau menyelesaikan CAPTCHA; jika suatu tautan terkunci/berbayar, lewati dan cari sumber *open-access* sah lainnya.
2. **Batas Usia Publikasi (5 Tahun -> Fallback Maks. 10 Tahun):**
   * **Prioritas utama:** publikasi **maksimal 5 tahun terakhir** dari tahun berjalan.
   * **Fallback terukur:** apabila literatur dalam rentang 5 tahun belum memadai atau kurang mumpuni secara teoretis/empiris, perluas pencarian hingga **maksimal 10 tahun terakhir** dan sampaikan catatan batas usia tersebut secara transparan.
   * *(Catatan khusus: apabila pengguna secara eksplisit mencari **buku teori primer fondasional**, **kitab klasik/kamus otoritatif**, atau **karya sastra historis**, pisahkan labelnya secara jelas sebagai **Sumber Primer / Klasik** agar tidak tercampur dengan syarat kebaruan artikel jurnal).*
3. **Prioritas Bahasa Berjenjang Ketat:**
   * **Urutan 1:** Bahasa **Indonesia**
   * **Urutan 2:** Bahasa **Inggris**
   * **Urutan 3:** Bahasa **Arab**
   * **Bahasa lainnya** (mis. Prancis, Jerman, Turki, Persia): **HANYA** dicari apabila hasil pada ketiga bahasa prioritas tidak memadai **DAN** telah memperoleh **persetujuan eksplisit dari pengguna**.
4. **Penilaian Relevansi 5 Dimensi:**
   * Hanya tampilkan sumber yang benar-benar relevan, dinilai berdasarkan kedekatan:
     1. **Fokus** masalah penelitian,
     2. **Fenomena** yang dikaji,
     3. **Teori** atau kerangka konseptual,
     4. **Jenis objek** (korpus teks, puisi, wacana digital, partisipan/eksperimen, dsb.), dan
     5. **Bidang penelitian**.
5. **Kejujuran Abstrak/Ringkasan (Anti-Halusinasi Mutlak):**
   * Ringkasan atau abstrak yang disajikan **WAJIB merupakan abstrak asli** (atau ringkasan terjemahan setia yang diambil langsung dari halaman artikel, API resmi OpenAlex/Crossref/DOAJ, atau berkas PDF/HTML yang benar-benar dibaca).
   * **DILARANG KERAS** mengarang isi abstrak dari judul saja! Jika halaman terbuka tidak menyediakan abstrak lengkap, nyatakan jujur *"Abstrak asli tidak tersedia secara terbuka pada metadata/laman sumber."*

---

## 2. Alur Kerja 4 Langkah (Cari -> Baca/Fetch -> Saring -> Sajikan)

1. **Identifikasi Celah & Kata Kunci Multi-Bahasa:**
   * Rumuskan kueri pencarian presisi dalam 3 bahasa sesuai urutan prioritas (Indonesia -> Inggris -> Arab) berdasarkan fokus, fenomena, teori, objek, dan bidang penelitian pengguna.
2. **Pencarian Daring & Fetch Metadata Terbuka:**
   * Gunakan `search_web` pada portal terbuka tepercaya (lihat daftar portal di [oa-search-protocol-and-template.md](references/oa-search-protocol-and-template.md)) **dan/atau** jalankan skrip [oa_reference_fetcher.py](references/oa_reference_fetcher.py):
     ```bash
     # Cari artikel Open-Access di OpenAlex (gratis, maks 5 tahun, filter bahasa id/en/ar)
     python references/oa_reference_fetcher.py search "semantic shift Arabic poetry" --lang id --max-age 5 --limit 8
     python references/oa_reference_fetcher.py search "semantic shift Arabic poetry" --lang en --max-age 5 --limit 8

     # Ambil metadata & abstrak/tautan PDF asli dari laman jurnal OJS/HTML terbuka
     python references/oa_reference_fetcher.py fetch-meta "https://jurnal.contoh.ac.id/article/view/123"

     # Verifikasi DOI resmi langsung ke Crossref REST API (menangkap DOI salah cetak / HTTP 404)
     python references/oa_reference_fetcher.py verify-doi "10.59689/incare.v6i5.1318"
     ```
3. **Verifikasi Ketersediaan Unduh, Teks Penuh Anti-*Ghost Corpus*, & Saring Relevansi:**
   * Pastikan setiap kandidat benar-benar *open-access* (`PDF`/`HTML`/`EPUB`/`DOCX`/`TXT`), berada dalam batas 5 tahun (atau fallback maks. 10 tahun), dan lolos penilaian relevansi 5 dimensi.
   * **Saringan Kualitas Teks Penuh (*Anti-Ghost Corpus*):** Sebelum memasukkan artikel hasil unduhan ke kerangka inti/*research gap*, periksa teks penuh PDF-nya (jangan hanya abstrak!) untuk menyaring artikel cacat seperti *ghost corpus* (`0` data/teks objek nyata di dalam badan artikel), korpus tercemar sumber lain, sitasi bidang acak nyasar, atau berkas resume kuliah pihak ketiga. Buang sumber yang bermasalah dan catat alasannya secara transparan.
4. **Sajikan Kartu Rekomendasi Lengkap:**
   Setiap referensi yang disarankan **WAJIB** memuat 6 komponen lengkap (lihat format baku pada [oa-search-protocol-and-template.md](references/oa-search-protocol-and-template.md)):
   1. **Judul Asli (*Verbatim*)**
   2. **Nama Penulis (*Verbatim*)**
   3. **Info Publikasi & Berkas** (Tahun, Jurnal/Penerbit, Bahasa, Tipe Berkas `PDF`/`HTML`/`EPUB`/`DOCX`/`TXT`, Status `Open Access / Gratis`)
   4. **Ringkasan Asli / Abstrak Asli** (verbatim atau terjemahan langsung dari abstrak sumber, tanpa karangan)
   5. **Alasan Relevansi** (menyebut kecocokan fokus, fenomena, teori, jenis objek, dan bidang + kontribusinya terhadap naskah pengguna)
   6. **Tautan (*Links*)**: *single link* bila hanya ada 1 tautan resmi, atau *multi-links* (mis. Laman Artikel + Unduh PDF Langsung + DOI/Repositori) bila tersedia lebih dari satu tautan resmi.
