---
name: arabic-academic-article-pipeline
description: >-
  End-to-end 7-phase workflow for reading references, planning structure,
  drafting (full or section-by-section), revising, sanitizing external DOCX
  metadata, and validating academic journal articles (qualitative, quantitative,
  or mixed-methods) in Arabic language/literature and linguistics in Microsoft
  Word (.docx). Covers natural EYD V prose (anti-AI-tell), structured bold,
  DOCX layout defaults, Arabic philology/grammar verification, primary theory
  anchoring, multi-agent auditing, and Word COM page validation.
---

# Academic Article Research, Drafting & Validation Pipeline (7 Fase End-to-End)

Skill ini memandu penyusunan, revisi, dan validasi artikel ilmiah Bahasa dan Sastra Arab (BSA) serta humaniora-linguistik secara umum—baik rancangan **kualitatif**, **kuantitatif**, maupun **campuran (*mixed-methods*)**—dari pembacaan referensi hingga naskah `.docx` siap kirim yang bebas halusinasi, alami secara kebahasaan, dan bersih dari metadata alat eksternal.

---

## Fase 0 (WAJIB): Baca & Pahami Referensi/Data + Saran Struktur Artikel

1. **Membaca & Memahami Utuh Sebelum Bertindak:**
   * Baca seluruh berkas yang disediakan pengguna (PDF jurnal/buku teori, korpus teks, dataset kuantitatif/kualitatif, instrumen, catatan riset, dan template jurnal jika ada).
   * Petakan: objek material, objek formal, rancangan penelitian, daftar temuan pustaka, dan celah/ambiguitas data.
   * Jika referensi atau data belum memadai/ambigu, tawarkan atau jalankan skill `open-access-reference-finder` untuk mencari sumber terbuka gratis (`PDF`/`TXT`/`EPUB`/`DOCX`/`HTML`, maks. 5–10 tahun, prioritas Indonesia -> Inggris -> Arab).
2. **Menyusun Saran Struktur & Kesepakatan Rancangan:**
   * Berikan rancangan struktur artikel lengkap sesuai paradigma riset (lihat [structure-and-writing-playbook.md](references/structure-and-writing-playbook.md)).
   * Konfirmasikan dengan pengguna sebelum menyusun draf: (a) penulisan penuh atau bagian per bagian (*section-by-section*), (b) mode **narasi murni** atau mode **tabel, lampiran data lengkap, skema pengkodean, & kategorisasi**, (c) template jurnal atau standar `.docx` bawaan ([docx-formatting-and-layout-standard.md](references/docx-formatting-and-layout-standard.md)), serta (d) profil Non-Diakritik default (dengan pengecualian diakritik berbasis bukti PDF asli pada Daftar Pustaka/`.ris`/`.bib`/Mendeley).

---

## Fase 1: Pemahaman Objek Material & Pengumpulan Data (Kualitatif / Kuantitatif / Campuran)

1. **Untuk Penelitian Kualitatif / Korpus Teks Arab:**
   * Kunci naskah sumber primer secara **verbatim** tanpa koreksi diam-diam atas harakat, ejaan, atau varian teks; catat seluruh varian filologis secara transparan.
   * Saring unit analisis secara sistematis (mis. penyaringan akar konsonan tanpa harakat agar seluruh infleksi terjaring) dan pisahkan tegas antara data inti, unsur paratekstual (seperti judul), dan data pendukung (lapisan konteks teoretis).
2. **Untuk Penelitian Kuantitatif / Campuran:**
   * Tetapkan variabel operasional, hipotesis (`H0`/`Ha`), populasi & sampel, instrumen pengukuran, uji validitas & reliabilitas, serta verifikasi seluruh angka mentah dari dataset fisik (dilarang mengarang angka statistik atau hasil uji!).

---

## Fase 2: Verifikasi Kebahasaan, Gramatika Arab, & Kualitas Data

1. **Verifikasi Leksikografis & Tata Bahasa Arab (untuk korpus Arab):**
   * Silang rujuk kamus otoritatif lintas zaman untuk memetakan rentang makna ragam *fusha* secara sinkronis (atau diakronis bila desainnya memang historis); dilarang mengarang padanan kamus.
   * Uji setiap bentuk morfologis (*sarf*), struktur frasa (*tarkib/idafah*), dan kedudukan kalimat (*nahwu/i'rab*) terhadap kitab standar (`Ryding, 2005`; `Wright & Caspari, 1896`) dengan memeriksa katalog jebakan umum di [arabic-philology-and-pitfalls.md](references/arabic-philology-and-pitfalls.md).
2. **Verifikasi Kualitas Data Kuantitatif / Lapangan:**
   * Pastikan uji asumsi (normalitas, homogenitas, linearitas) sesuai jenis uji statistik (parametrik vs. non-parametrik) dan seluruh triangulasi kualitatif berdasar catatan bukti nyata.

---

## Fase 3: Penguncian Teori Primer & Kesesuaian Metodologi

1. **Verifikasi Buku Teori & Metode Primer (PDF):**
   * Panggil subagen `primary-theory-verifier` untuk memverifikasi nomor bab, subbab, nomor halaman cetak (dibedakan dari nomor halaman PDF), serta atribusi konsep asli vs. adopsi tokoh lain vs. rujukan sekunder.
2. **Kesesuaian Buku Metode:**
   * Pilih rujukan metodologi yang benar-benar sejalan dengan sifat data (studi teks/kepustakaan vs. tuturan lisan vs. eksperimen/survei kuantitatif) dan tetapkan definisi operasional batas antarkategori analisis.

---

## Fase 4: Penulisan Terstruktur (Penuh atau Bagian per Bagian) & Standar `.docx`

Rujuk penuh [structure-and-writing-playbook.md](references/structure-and-writing-playbook.md) dan [docx-formatting-and-layout-standard.md](references/docx-formatting-and-layout-standard.md). Prinsip inti:
1. **Kelengkapan Artikel:** Judul -> Identitas Penulis -> Abstrak 5-move (~190–250 kata) -> Kata Kunci -> Heading & Penomoran Otomatis Word (`A. PENDAHULUAN`, `B. METODE PENELITIAN`, `C. HASIL DAN PEMBAHASAN`, `D. KESIMPULAN`, `DAFTAR PUSTAKA`).
2. **Pengantar Hasil & Awalan `Pembahasan`:** Pengantar `C. HASIL DAN PEMBAHASAN` merangkum temuan inti secara substantif; subbab `Pembahasan` **wajib dibuka dengan ringkasan penemuan analisis** terlebih dahulu sebelum masuk ke sintesis dan dialog pustaka.
3. **Prosa Akademik Alami (Anti-Deteksi AI) & *Bold* Terstruktur:**
   * Variasikan jumlah kalimat per paragraf secara organik (mis. 3–7 kalimat) dan variasikan struktur/pembuka kalimat; hindari klise AI berulang; terapkan **EYD V** presisi.
   * Terapkan **aturan *bold* terstruktur** (`0` *bold* acak di tengah paragraf narasi).
   * Gunakan **glosa istilah teknis yang ringkas dan mengalir** pada penyebutan pertama.
4. **Integritas Data Pendukung & Anti-Overclaim:** Setiap data pendukung wajib menyertakan bukti teks/angka nyata + penjelasan keterkaitannya; hindari *overclaim*, *false information*, *false argument*, dan *intentional fallacy*.
5. **Format `.docx`:** Ikuti template jurnal pengguna bila ada; bila belum ada, terapkan standar `.docx` bawaan (A4, margin `2.54 cm`, Times New Roman `12 pt` `#000000`, spasi `1.5`, heading otomatis Word, `<w:bidi/>`/`<w:rtl/>` untuk Arab, 1 kolom, APA 7, tabel hitam-putih polos tanpa gradien bila tabel dipakai).

---

## Fase 5: Bedah Mikro XML (Preservasi Mendeley) & Audit Multi-Agent Paralel

1. **Suntingan XML-Safe:** Gunakan helper pada [docx-builder-and-word-audit.py](references/docx-builder-and-word-audit.py) agar seluruh `<w:sdt>` Mendeley Cite v3 dan `MENDELEY_BIBLIOGRAPHY` tidak rusak saat penyuntingan.
2. **Audit Paralel 4 Subagen (*Read-Only*):**
   * `primary-theory-verifier`
   * `arabic-corpus-grammar-auditor`
   * `reference-mendeley-auditor`
   * `academic-prose-validator`

---

## Fase 6: Sanitasi Metadata Luar & Validasi Akhir Microsoft Word COM

1. **Inspeksi & Sanitasi Metadata Eksternal (`.docx`/`.pdf`):**
   Ikuti prosedur di [metadata-sanitization-guide.md](references/metadata-sanitization-guide.md) untuk membersihkan jejak alat pembangkit (`python-docx`, converter pihak ketiga, komentar sisa, dan karakter Unicode tak kasatmata) sambil **melindungi penuh** `customXml/` dan `<w:sdt>` Mendeley Cite:
   ```bash
   python references/docx-builder-and-word-audit.py check-meta "path/to/manuscript.docx"
   python references/docx-builder-and-word-audit.py clean-meta "path/to/manuscript.docx" --output "path/to/manuscript_clean.docx" --author "Nama Penulis"
   ```
2. **Validasi Akhir Menyeluruh & Pengukuran Halaman Word COM:**
   ```bash
   python references/docx-builder-and-word-audit.py audit "path/to/manuscript_clean.docx" --pages
   ```
   Pastikan gerbang audit bernilai `0` galat pada seluruh metrik wajib, variasi panjang paragraf sehat, metadata luar bersih, serta dokumen terbuka normal dengan jumlah halaman aktual terverifikasi di Microsoft Word COM.
