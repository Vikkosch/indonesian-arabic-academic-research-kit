---
name: third-party-critique-fact-checker
description: >-
  Systematic read-only fact-checking and conflict-resolution workflow for
  evaluating external feedback, reviews, suggestions, or critiques from ONE,
  TWO, or MULTIPLE sources (peer reviewers, thesis advisors, examiners, journal
  editors, or AI audits) against primary PDF monographs, Arabic grammar books,
  and manuscript XML before making any edits. Preserves user and manuscript
  privacy while producing evidence-backed revision plans.
---

# Multi-Source Third-Party Critique Fact-Checker (Anti-Panik, Anti-Tertipu, & Resolusi Konflik)

Tanggapan, saran, review, atau kritik terhadap naskah ilmiah jarang berasal dari satu arah saja—sering kali datang serentak dari **satu, dua, atau lebih sumber berbeda** (misalnya Reviewer 1 dan Reviewer 2 jurnal, Dosen Pembimbing dan Dosen Penguji, Editor dan Mitra Bestari, atau gabungan review manusia dan audit AI lain). Selain sering mencampur temuan akurat dengan kekeliruan faktual, dua penelaah pun bisa memberikan arahan yang saling bertolak belakang. Skill ini membakukan cara memverifikasi dan mengonsolidasikan seluruh masukan secara dingin, empiris, *read-only*, dan tetap menjaga privasi penulis maupun naskah.

---

## 1. Prinsip Dasar

1. **Bekukan Berkas (*Read-Only First*):** Dilarang langsung mengedit naskah hanya karena ada kritik keras, skor rendah, atau desakan dari pihak ketiga.
2. **Jangan Defensif, Jangan Pula Menelan Mentah:** Terima kritik yang terbukti di berkas fisik; tolak secara objektif dengan bukti bab/halaman cetak, kitab tata bahasa, atau XML bila kritik tersebut keliru.
3. **Tangani Sumber Jamak (*Multi-Source*) Secara Terpadu:** Ketika ada 2 sumber atau lebih, jangan mengedit naskah berulang kali secara terpisah mengikuti satu per satu sumber; **konsolidasikan semua sumber ke dalam satu matriks terlebih dahulu** untuk memetakan kesepakatan dan konflik.
4. **Pertahankan Arsitektur & Privasi:** Jangan mengorbankan keputusan desain yang sudah disepakati pengguna (mis. narasi murni vs. tabel/lampiran) tanpa persetujuan pengguna, serta jaga kerahasiaan identitas penulis dan naskah yang dirujuk.

---

## 2. Alur Kerja 6 Langkah

### Langkah 1: Inventarisasi Sumber & Pemetaan Klaster Klaim
1. Beri label sumber anonim/jelas untuk tiap penelaah (`Sumber A / Reviewer 1`, `Sumber B / Reviewer 2`, `Sumber C / Audit AI`, dst.).
2. Pecah seluruh poin tanggapan/saran dari semua sumber ke dalam 4 klaster:
   * **Klaster 1 — Teori, Konsep, & Atribusi Buku Primer** (bab, definisi, asal konsep, kesesuaian metode).
   * **Klaster 2 — Korpus, Bahasa/Gramatika Arab, Data, & Konsistensi Internal** (teks sumber, harakat, *nahwu/sarf*, angka statistik, hitungan, kontradiksi).
   * **Klaster 3 — Referensi, Metadata, Sitasi, & Typo Mekanis** (DOI, halaman PDF, nama jurnal, URL polusi, bug Mendeley Cite, metadata berkas).
   * **Klaster 4 — Struktur, Gaya Prosa, *Bold*, & Kelengkapan Publikasi** (abstrak, awalan Pembahasan, *overclaim*, *intentional fallacy*, pola mekanis AI).

### Langkah 2: Konsolidasi Lintas Sumber (Deteksi Kesepakatan vs. Konflik)
Apabila masukan berasal dari **2 sumber atau lebih**, tandai hubungan antarsumber untuk setiap isu:
* **`SEPAKAT`:** Dua atau lebih penelaah menyoroti kelemahan yang sama -> prioritas tinggi untuk dicek fisik.
* **`SALING MELENGKAPI`:** Penelaah A fokus pada teori/metode, Penelaah B fokus pada referensi/bahasa -> gabungkan dalam satu peta audit terpadu.
* **`BERTENTANGAN / KONFLIK`:** Penelaah A meminta perubahan X, sedangkan Penelaah B meminta sebaliknya (Y) -> **JANGAN menebak**; putuskan melalui bukti fisik (Langkah 3) + kesesuaian template jurnal + konfirmasi pengguna.

### Langkah 3: Verifikasi Paralel via 4 Subagen *Read-Only*
Luncurkan subagen spesialis secara paralel terhadap berkas fisik (bukan ingatan!):
* `primary-theory-verifier` -> verifikasi PDF buku teori/metode primer (Daftar Isi + pencarian teks penuh + halaman cetak).
* `arabic-corpus-grammar-auditor` -> verifikasi korpus sumber, Unicode harakat, `Ryding (2005)`, `Wright & Caspari (1896)`, dan konsistensi logika/hitungan.
* `reference-mendeley-auditor` -> verifikasi Daftar Pustaka / `MENDELEY_BIBLIOGRAPHY` terhadap PDF fisik, bug `<w:sdt>`, dan metadata luar.
* `academic-prose-validator` -> audit struktur, EYD V, *bold* terstruktur, variasi kalimat, dan frekuensi diksi *overclaim* secara objektif.

### Langkah 4: Klasifikasi 4 Laci Putusan + Temuan Bonus
Petakan setiap poin (beserta label sumbernya) ke dalam putusan tegas dengan bukti halaman/paragraf:
1. **`SALAH / MISLEADING` (Tolak — Jangan Diikuti):** Sertakan kutipan bab/halaman buku fisik, kaidah gramatika, atau bukti XML yang membantahnya (sekaligus siapkan argumen sopan untuk surat tanggapan reviewer/*rebuttal letter* bila perlu).
2. **`SEBAGIAN BENAR` (Ambil Inti Konstruktifnya):** Pisahkan diagnosis yang keliru dari saran editorial yang memang bermanfaat.
3. **`BENAR` (Wajib Diperbaiki):** Cantumkan lokasi paragraf/tabel/entri persis yang perlu dibenahi.
4. **`KONFLIK ANTAR-PENELAAH` (Perlu Putusan Terbukti / Arahan Pengguna):** Sajikan posisi Sumber A vs. Sumber B, bukti fisik yang mendukung salah satu atau keduanya, serta opsi rekomendasi.
5. **Temuan Bonus:** Catat kesalahan nyata yang ditemukan subagen auditor meskipun luput dari seluruh penelaah eksternal.

### Langkah 5: Rencana Perbaikan Bertahap (*Pause & Discuss First*)
Susun rencana perbaikan berprioritas (`Tahap 1` Validitas Ilmiah & Data -> `Tahap 2` Struktur, Prosa Alami, & Typo -> `Tahap 3` Daftar Pustaka, Mendeley, & Sanitasi Metadata) lalu tunggu persetujuan pengguna.

### Langkah 6: Eksekusi Pasca-Persetujuan, Surat Tanggapan Reviewer (*Rebuttal Letter*), & Audit Ulang
1. Lakukan penyuntingan setelah disetujui, simpan ke versi baru agar berkas asli aman, dan jalankan seluruh gerbang validasi ulang (`audit`, `preserve`, `prose`) hingga `0` galat.
2. **Penyusunan Surat Tanggapan Reviewer (*Rebuttal Letter*) — Anti-*Wrong-Reader Recap*:** Jika pengguna perlu membalas reviewer jurnal atau pembimbing, susun tabel tanggapan yang **langsung menjawab setiap poin** (`Komentar Reviewer` -> `Tindakan / Sanggahan Berbasis Bukti Fisik` -> `Lokasi Revisi [Bab/Paragraf/Halaman]`) tanpa mengulang kronologi panjang latar belakang yang sudah diketahui reviewer.

Lihat rubrik lengkap, template matriks konsolidasi multi-sumber, template *Rebuttal Letter*, serta ilustrasi kasus anonim yang menjaga privasi pada [fact-check-rubric-and-case-study.md](references/fact-check-rubric-and-case-study.md).
