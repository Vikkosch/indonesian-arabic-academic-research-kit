# Skenario Uji TDD & Regresi Plugin (`tests/SCENARIOS.md`)

*(Struktur skenario diadaptasi dengan lisensi MIT dari `humanize/tests/SCENARIOS.md` — Copyright (c) 2026 Harshaneel Gokhale.)*

Sepuluh skenario di bawah ini mengunci perilaku deterministik dan kualitas penyuntingan plugin `indonesian-arabic-academic-research-kit` v2.0.0. Seluruh skenario deterministiknya dieksekusi otomatis melalui `python tests/run_all_tests.py`.

---

## Skenario 1 — Kalibrasi *False-Positive* Prosa Akademik Indonesia Alami (*No-Op Gate*)
* **Target:** `docx_prose_metrics.py` & `arabic-academic-article-pipeline` (mode `revise`)
* **Masukan:** Naskah `.docx` berbahasa Indonesia akademik yang bervariasi panjang kalimatnya (`14–20` kata, `SD >= 6,4`), memakai `adalah`, minim verba ringan, bebas em/en dash, bebas *bold* acak, dan memuat paragraf kutipan Arab RTL + sitasi `<w:sdt>` Mendeley.
* **Kriteria Lulus:** `docx_prose_metrics.py` melewati paragraf Arab RTL, memasking sitasi `<w:sdt>`, meluluskan metrik inti, mencatat `0` pelanggaran `tidak_baku`/`residu_bot`/`dash`, dan dalam mode `revise` paragraf bersih tidak dirombak (0 *editing pass*).
* **Alasan Penting:** Mencegah plugin menghukum tulisan peneliti manusia yang sudah alami.

## Skenario 2 — Deteksi Tell AI Indonesia & Kaidah KBBI/EYD V
* **Target:** `docx_prose_metrics.py` & `docx-builder-and-word-audit.py audit`
* **Masukan:** Naskah `.docx` bermuatan tell: *"Dalam penelitian ini menunjukkan..."* (A6), *"Meskipun..., tetapi..."* (A7), *"Ini bukan berarti..."* (D7), *"melakukan analisis terhadap"* (A1), *"analisa/otentik/resiko"* (tidak baku), *"tabel di bawah ini"* (D10), *"et al."* di luar sitasi, em-dash `—`, en-dash non-rentang `–`, guillemet `«»`, dan `?` di kalimat pertama Pendahuluan.
* **Kriteria Lulus:** Seluruh pola di atas tertangkap tepat oleh skrip deterministik, sementara en-dash rentang angka (`190–250`) dan tanda hubung kata ulang (`rata-rata`) **tidak** ditandai sebagai pelanggaran.
* **Alasan Penting:** Memastikan pembedaan akurat antara cacat nyata vs tanda baca sah EYD V.

## Skenario 3 — Kendali Jatah Kata 3.000–8.000 & Pemisahan Token Arab
* **Target:** `docx-builder-and-word-audit.py wordcount`
* **Masukan:** Naskah `.docx` lengkap (`Judul`, `Abstrak`, `Kata Kunci`, `A. PENDAHULUAN`, `B. METODE PENELITIAN`, `C. HASIL DAN PEMBAHASAN`, `D. KESIMPULAN`, `DAFTAR PUSTAKA`) termasuk paragraf kutipan Arab.
* **Kriteria Lulus:** Keempat bagian inti terdeteksi utuh; jumlah kata per bagian dibandingkan terhadap jatah proporsional (`18/13/62/7%`), token Arab dihitung terpisah, serta lingkup `body` vs `all` menghasilkan selisih sesuai Daftar Pustaka.
* **Alasan Penting:** Mengunci kendali panjang 3.000–8.000 kata tanpa tertipu pembengkakan kutipan Arab.

## Skenario 4 — Konsistensi Lintas Bab & Anti-Redundansi
* **Target:** `docx-builder-and-word-audit.py consistency`
* **Masukan:** Naskah `.docx` yang sengaja memuat: (a) angka `99%` di Abstrak yang absen di isi, (b) kata kunci `stilistika fiktif` yang absen di isi, (c) sitasi baru `(Baru, 2026)` di Kesimpulan, (d) dua kalimat identik di Pendahuluan dan Pembahasan, serta (e) subbab `Pembahasan` yang langsung dibuka `Menurut Ahmad (2024)...`.
* **Kriteria Lulus:** Kelima anomali terdeteksi seluruhnya oleh subperintah `consistency`.
* **Alasan Penting:** Mencegah cacat konsistensi yang sering muncul saat menulis artikel panjang 5.000–8.000 kata bagian per bagian.

## Skenario 5 — Pelestarian Makna & Wilayah Terproteksi OOXML (*Preservation Validator*)
* **Target:** `docx_preservation_validator.py` (`preserve`)
* **Masukan:** Sepasang `before.docx` (berisi `<w:sdt>` Mendeley v3 + kutipan Arab berharakat + klaim *"tidak menunjukkan"* + *"mengindikasikan"* + *"sekitar 40%"*) vs `after.docx` yang merusak `<w:sdt>`, mengubah 1 huruf Arab, menghapus *"tidak"*, menaikkan *"mengindikasikan"* -> *"membuktikan secara mutlak"*, dan menghapus *"sekitar"*.
* **Kriteria Lulus:** Exit code `1`; `mendeley-sdt-lost` dan `arabic-verbatim-changed` memicu **Hard Blocking Error**, sedangkan `negation-flipped`/`dropped`, `certainty-shifted-up`/`absolute-claim-added`, dan `approximation-dropped` memicu **Advisory Warning** + hunk diff JSON tercatat akurat.
* **Alasan Penting:** Melindungi naskah dari kerusakan diam-diam saat revisi atau audit hasil model AI lain.

## Skenario 6 — Anti-Bug Koma Arab (`U+060C`), Proklitik vs. Afiks, & *Rawi*
* **Target:** `arabic_corpus_scanner.py`
* **Masukan:** Korpus Arab memuat `الماء، والماء، للماء، المائية` dan bait syair dengan 1 baris ber-*rawi* berbeda.
* **Kriteria Lulus:** `freq --targets "الماء"` mencatat `Bebas=1`, `Dengan Proklitik=2` (`والماء`, `للماء`), `Total=3` (tidak terkecoh koma `،` `U+060C` dan tidak mencampur afiks *nisbah* `المائية`); `rawi` menangkap tepat 1 baris pengecualian.
* **Alasan Penting:** Menutup bug regex koma Arab yang terbukti terjadi pada sesi penulisan riil.

## Skenario 7 — Audit `.ris`/`.bib`: `edition <= 20` Mendeley, Kurung Kurawal BibTeX, Dedup, & Subset
* **Target:** `bib_ris_auditor.py`
* **Masukan:** Folder referensi berisi 2 PDF identik (SHA-256 sama), 1 pasang PDF+TXT (ekstensi berbeda -> sah), berkas `.bib` dengan bug `Tad}a>dd` dan `edition = {Edisi yang Diperbarui, Cet. 16}` (30 karakter), serta `.ris` berpasangan.
* **Kriteria Lulus:** `audit` menangkap galat kurung kurawal BibTeX & `edition > 20`; `dedup` menandai duplikat SHA-256 dan meloloskan pasangan `.pdf`/`.txt`; `subset` mengekspor tepat jumlah kunci yang diminta.
* **Alasan Penting:** Mencegah penolakan impor diam-diam di Mendeley Reference Manager dan kerusakan field BibTeX.

## Skenario 8 — Transplantasi `word/webextensions/*` & Pembersihan Selektif Mendeley
* **Target:** `injector-and-inspector.py` (`migrate-webext`, `prune-bib`, `inspect`)
* **Masukan:** `source.docx` ber-`word/webextensions/taskpanes.xml` + `MENDELEY_BIBLIOGRAPHY` berisi 2 entri (`Keraf`, `Halliday`), dan `target.docx` template kosong tanpa `webextensions`.
* **Kriteria Lulus:** `migrate-webext` menyalin `word/webextensions/*` + mendaftarkan `[Content_Types].xml` dan `_rels/.rels`; `prune-bib --remove "Halliday"` menghapus tepat entri Halliday sambil menjaga entri Keraf & `<w:sdt>` tetap valid.
* **Alasan Penting:** Menjaga add-in Mendeley Cite tetap hidup setelah naskah dipindahkan ke template jurnal baru.

## Skenario 9 — Pencocokan Ketat SINTA (Anti-Bug Substring `Quality` -> `Gender Equality`)
* **Target:** `ojs_sinta_verifier.py` (`match_sinta_candidate`)
* **Masukan:** Uji pasangan: (a) target `"Quality"` vs kandidat `"Gender Equality"` (tanpa ISSN cocok) -> **WAJIB DITOLAK**; (b) target dengan ISSN `"2798-1234"` vs teks SINTA ber-ISSN sama -> **WAJIB LOLOS (`EXACT_ISSN`)**; (c) judul utuh sama persis -> **WAJIB LOLOS (`EXACT_TITLE`)**.
* **Kriteria Lulus:** 0 salah cocok substring; 100% cocok pada ISSN eksak dan judul penuh.
* **Alasan Penting:** Mencegah halusinasi peringkat akreditasi SINTA lintas jurnal.

## Skenario 10 — Adaptasi Template (`ooxml_template_merger.py`), `strict_font_gate.py`, `house_style_checker.py`, & `clean-meta`
* **Target:** `ooxml_template_merger.py`, `strict_font_gate.py`, `house_style_checker.py`, `docx-builder-and-word-audit.py clean-meta`
* **Masukan:** `.docx` template B5 `Bell MT 12 pt` dengan: (a) run Arab diselingi koma `, ` yang masih `Bell MT 15 pt`, (b) header bertahun terpecah `'202'` + `'4'`, dan (c) `<dc:creator>python-docx</dc:creator>` + `U+200B`.
* **Kriteria Lulus:** Sebelum perbaikan, `strict_font_gate.py` gagal (`exit 1`); setelah `fix-runs` + `patch-year` + `clean-meta`, `strict_font_gate.py` lulus (`exit 0`), tahun header berubah menjadi `2026`, `python-docx` & `U+200B` hilang (`0`), sementara `customXml/` & `word/webextensions/` tetap utuh 100%.
* **Alasan Penting:** Menjamin adaptasi template jurnal non-standar bebas cacat ukuran font dan bebas jejak alat luar.
