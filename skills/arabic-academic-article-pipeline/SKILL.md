---
name: arabic-academic-article-pipeline
description: >-
  End-to-end academic article workflow (3,000-8,000 words) for qualitative,
  quantitative, or mixed-methods research in Indonesian-Arabic language,
  literature, and linguistics. Covers pre-drafting (object mastery, full-text
  PDF transition audit, Title-Last rule, word budgeting, Continuity Ledger),
  natural EYD V prose with Indonesian AI-tell metrics and preservation
  validation, Arabic philology and U+060C-safe corpus scanning, web archiving,
  WinRT OCR, Mendeley Cite v3 XML preservation, metadata sanitization, and
  Word COM page/word verification.
---

# Academic Article Research, Drafting & Validation Pipeline (v2.1.0 — 3.000–8.000 Kata & Proposal Fleksibel)

Skill ini memandu penyusunan, penyuntingan, audit, dan validasi artikel ilmiah **3.000–8.000 kata** (serta dukungan fleksibel **proposal skripsi/tesis** sesuai pedoman masing-masing instansi) bidang Bahasa dan Sastra Arab (BSA), linguistik, pendidikan bahasa, serta humaniora—baik rancangan **kualitatif**, **kuantitatif**, maupun **campuran (*mixed-methods*)**—dari pembacaan referensi penuh hingga naskah `.docx` siap adaptasi template jurnal (`journal-template-adapter`) dan siap kirim OJS.

---

## Mode Operasi (Tentukan Sebelum Bertindak)

Sesuai kontrak penyuntingan pada [id-academic-ai-tells-and-editing-contract.md](references/id-academic-ai-tells-and-editing-contract.md), kenali mode yang diminta pengguna:
1. **`draft`** — Menyusun kerangka kerja atau draf artikel baru dari referensi/korpus terverifikasi (Fase 0 -> 6).
2. **`audit`** *(Read-Only, 0 editing pass)* — Menjalankan audit metrik prosa Indonesia, jatah kata, konsistensi lintas bab, 5 cek struktur, dan profil *mixed-authorship* tanpa mengubah berkas.
3. **`revise`** *(Maks. 2 pass + No-Op Rule)* — Menyunting paragraf bermasalah secara terarah, menjaga wilayah terproteksi (`<w:sdt>` Mendeley, teks Arab verbatim, tabel), lalu memverifikasi pelestarian makna via `docx_preservation_validator.py`.
4. **`cross-model-audit`** *(11 cek wajib)* — Memeriksa naskah yang sebelumnya disunting model AI lain terhadap versi aslinya untuk memisahkan perbaikan bahasa sah dari kerusakan diam-diam (paragraf, angka, atau sitasi yang terhapus).

---

## Fase 0 (WAJIB): Baca Penuh Referensi/Korpus, Tahap Transisi, & Kontrak Rancangan

1. **Membaca Penuh (Bukan Sekadar Judul/Abstrak):**
   * Baca utuh seluruh PDF referensi, korpus teks, dataset, panduan mata kuliah/jurnal, dan template. Untuk PDF pindaian gambar tanpa teks OCR, jalankan utilitas zero-install Windows WinRT OCR ([winrt_ocr_helper.ps1](references/winrt_ocr_helper.ps1)) atau render visual PNG (`pymupdf`).
   * Saring artikel cacat sebelum masuk kerangka: deteksi *ghost corpus* (artikel tanpa data nyata), korpus tercemar, sitasi tempelan, atau berkas resume kuliah pihak ketiga.
   * Bila referensi belum memadai/ambigu, jalankan skill `open-access-reference-finder`.
2. **Pra-Draf Terstruktur (Untuk Proyek dari Nol atau Draf Ditolak Pembimbing):**
   * **Tahap Awal:** penguasaan utuh objek material verbatim + terjemahan kerja non-destruktif tanpa menyentuh naskah asli. Untuk sumber web rawan berubah/diblokir WAF, arsipkan legal via [web_corpus_archiver.py](references/web_corpus_archiver.py) (`HTML` + `SHA-256` + `PDF` luring + paritas 3-arah).
   * **Tahap Transisi:** bedah satu per satu artikel referensi & rekonstruksi konsep/langkah analisis buku teori primer.
   * **Kerangka vs. Prosa Jadi & *Title-Last Rule*:** Konfirmasi apakah *"draf pendahuluan"* yang diminta berupa **kerangka bertabel** atau **prosa jadi**; kunci judul definitif **paling terakhir** setelah fenomena, *gap* (4–7 studi terdekat), teori utama, dan rumusan masalah disepakati.
3. **Kesepakatan Kontrak Rancangan (Wajib Konfirmasi di Chat, Tanpa Membuat File Sepihak):**
   * **Target panjang & lingkup hitung** (`3.000–8.000` kata; lingkup `body` / `abstract+body` / `all-except-references` / `all`) -> rujuk [word-budget-and-section-planning.md](references/word-budget-and-section-planning.md).
   * **1 teori utama tunggal** (pendukung non-dominan) & **rumpun buku metode** (Bahasa: *Mahsun/Sudaryanto/Yusuf*; Sastra/Sosial: *Miles et al./Sugiyono*; Kuantitatif/Campuran).
   * **Mode data:** Mode A (narasi murni / tabel rekap bersih bebas kode internal) atau Mode B (tabel hitam-putih, lampiran 1A/1B & 2A/2B, skema *coding* 4 lapisan).
   * **Format dokumen & sitasi:** Template jurnal target (jika ada) atau standar `.docx` bawaan ([docx-formatting-and-layout-standard.md](references/docx-formatting-and-layout-standard.md)), profil Non-Diakritik + koma atas (`'`), serta kebijakan sitasi (`hlm.`/`pp.` opsional vs dilarang untuk teori).

---

## Fase 1–3: Penguncian Korpus, Verifikasi Filologi Arab, & Penguncian Teori Primer

1. **Korpus & Data (Fase 1):** Kunci teks primer secara **verbatim utuh** tanpa elipsis pemotongan yang merusak bukti. Untuk pemindaian korpus Arab, gunakan [arabic_corpus_scanner.py](references/arabic_corpus_scanner.py) yang memisahkan tanda baca Arab (`،` `U+060C`) dari huruf Arab murni `[\u0621-\u064A]`, mendukung normalisasi proklitik (`و/ف/ب/ل/ك`, `للـ`), cek rima (*rawi*), pemetaan kolokasi, dan pencarian kamus PDF (*normal + reversed OCR + Presentation Forms* + ekspor PNG). Untuk kuantitatif/campuran, kunci variabel, `H0`/`Ha`, sampling, validitas/reliabilitas, dan angka mentah fisik.
2. **Filologi & Gramatika Arab (Fase 2):** Silang rujuk kamus otoritatif (pisahkan tegas **entri kamus tiap leksem** dari **pembacaan komposisional frasa**), verifikasi *sarf/nahwu/i'rab* terhadap `Ryding (2005)` dan `Wright & Caspari (1896)`, cek *na't*/sifat lanjutan batas klausa, serta bedakan `klitik` vs `imbuhan` (rujuk [arabic-philology-and-pitfalls.md](references/arabic-philology-and-pitfalls.md)).
3. **Teori & Metode Primer (Fase 3):** Panggil subagen `primary-theory-verifier` untuk memverifikasi bab/halaman cetak PDF (dibedakan dari halaman PDF), atribusi konsep asli vs adopsi tokoh lain, kepatuhan 1 teori utama non-dominan pendukung, dan ketepatan rumpun metode.

---

## Fase 4: Penulisan Bertahap (3.000–8.000 Kata) & Prosa Akademik Alami Indonesia

Rujuk [structure-and-writing-playbook.md](references/structure-and-writing-playbook.md), [word-budget-and-section-planning.md](references/word-budget-and-section-planning.md), dan [id-academic-ai-tells-and-editing-contract.md](references/id-academic-ai-tells-and-editing-contract.md):
1. **Peta Argumen & *Continuity Ledger*:** Susun peta argumen + jatah kata per subbab sebelum menulis Bab A; perbarui *Continuity Ledger* (kemajuan kata, glosa yang sudah didefinisikan, angka kanonikal, sitasi terpakai) setiap selesai 1 bagian.
2. **Batas Bab & Awalan Wajib:** Patuhi 7 aturan mikro Pendahuluan Corong Terbalik (`Section Bleed Guard`); buka pengantar `C. HASIL DAN PEMBAHASAN` dengan panorama temuan; **wajib awali subbab `Pembahasan` dengan ringkasan penemuan analisis** sebelum dialog pustaka; **Kesimpulan dilarang memuat sitasi atau rujukan dalam bentuk apa pun (`0` sitasi parentetis, naratif, `<w:sdt>` Mendeley, catatan kaki rujukan, maupun URL/DOI)**. Untuk **proposal skripsi/tesis** (`--genre proposal-skripsi`), ikuti pedoman resmi kampus/instansi pengguna sebagai Prioritas 1 dan gunakan sistematika Bab I–III sebagai acuan fleksibel.
3. **Prosa Alami Indonesia (Langkah 5b–5d & 7 Guardrail):** Terapkan variasi ritme alami (`14–20` kata/kalimat, `SD >= 6,4`, pemadat `73–139`/1.000 kata), eliminasi nominalisasi/verba ringan, konektor bertumpuk, penyangkalan antisipatif, triplet kosong, pleonasme/kalke nyata (`dikarenakan adanya`, `akan dapat`, `hanya sekadar`, `adalah bahwa`), kata menempel tanpa spasi, preposisi menelan subjek, campuran angka–huruf pada satu kalimat data serial, dan pembuka penanda arah; jalankan **Uji Kalke Inggris->ID & Arab->ID (5b)**, **Uji Personifikasi/Register (5c)**, dan **Fusi Kalimat Terfragmentasi (5d)**; terapkan `0` bold acak, `0` em/en dash prosa, `0` guillemet `«»`, isolasi BiDi Arab inline + LRM (`U+200E`), serta `7 Never Inject These`. **Dilarang mengetik ulang metadata Daftar Pustaka dari memori di ruang obrolan.**

---

## Fase 5: Bedah Mikro XML, Metrik Prosa, Preservation Validator, & Audit Multi-Agen

1. **Audit Deterministik Terpadu via CLI:**
   ```bash
   # 1. Audit higiene, bold, variasi paragraf, larangan sitasi Kesimpulan, paritas 2-arah Dapus, BiDi/layout OOXML, & metadata luar
   python references/docx-builder-and-word-audit.py audit "naskah.docx" --genre auto --config ../../examples/audit-config.example.json

   # 2. Audit jatah kata 3.000-8.000 per bagian (atau --genre proposal-skripsi) + token Arab + kalibrasi Word COM
   python references/docx-builder-and-word-audit.py wordcount "naskah.docx" --genre auto --target 5000 --scope body --min 3000 --max 8000 --word-com

   # 3. Audit konsistensi lintas bab (redundansi, abstrak vs isi, 0 sitasi di Kesimpulan, paritas 2-arah Daftar Pustaka, pembuka Pembahasan)
   python references/docx-builder-and-word-audit.py consistency "naskah.docx" --genre auto

   # 4. Audit metrik prosa akademis Indonesia (XML-aware, mask Mendeley SDT & Arab RTL, per bagian)
   python references/docx-builder-and-word-audit.py prose "naskah.docx" --preset akademik --per-section

   # 5. Audit pelestarian makna & wilayah terproteksi pasca-revisi atau cross-model (before vs after)
   python references/docx-builder-and-word-audit.py preserve "sebelum.docx" "sesudah.docx" --residual-policy warn
   ```
2. **Audit Paralel Subagen (*Read-Only*):** Jalankan serentak `primary-theory-verifier`, `arabic-corpus-grammar-auditor`, `reference-mendeley-auditor`, dan `academic-prose-validator` (ditambah `journal-submission-auditor` bila sedang mengadaptasi template jurnal target).

---

## Fase 6: Sanitasi Metadata Luar, Validasi Word COM, & Handoff Publikasi

1. **Sanitasi Metadata Eksternal** ([metadata-sanitization-guide.md](references/metadata-sanitization-guide.md)):
   ```bash
   python references/docx-builder-and-word-audit.py check-meta "naskah.docx"
   python references/docx-builder-and-word-audit.py clean-meta "naskah.docx" --output "naskah_clean.docx" --author "Nama Penulis"
   ```
   Melindungi 100% `customXml/`, `word/webextensions/`, dan `<w:sdt>` Mendeley Cite v3.
2. **Validasi Akhir Word COM & Pratinjau Visual:** Jalankan `audit "naskah_clean.docx" --pages` (mengukur halaman aktual `ComputeStatistics(2)`, kata resmi `ComputeStatistics(0)`, peta halaman per bab `Information(3)`, dan opsional `--export-png` untuk cek visual).
3. **Handoff ke Publikasi (Opsional):**
   * Mencari & memverifikasi jurnal SINTA 1–6 / OJS target -> jalankan skill **`ojs-sinta-journal-finder`**.
   * Mengadaptasi naskah ke template `.docx` jurnal target (termasuk *strict font gate* & audit form OJS pra-submit) -> jalankan skill **`journal-template-adapter`**.
   * Menyerahkan hasil revisi disertai 6 artefak wajib (termasuk Daftar Keputusan Diksi, Tabel Metrik Sebelum–Sesudah, blok *Verification* 4 item, dan Poin Konfirmasi) serta pengakuan jujur atas batasan teknis.
