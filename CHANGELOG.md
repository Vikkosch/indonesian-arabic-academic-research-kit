# Changelog

Seluruh perubahan penting pada `indonesian-arabic-academic-research-kit` didokumentasikan pada berkas ini.

---

## [2.1.0] — 2026-12-09

### Ditambahkan
* **Larangan Mutlak Sitasi/Rujukan di Kesimpulan:** `rules/AGENTS.md`, `structure-and-writing-playbook.md`, `academic-prose-validator.md`, dan `docx-builder-and-word-audit.py` (`audit` + `consistency`) kini menolak **seluruh** bentuk sitasi atau rujukan di bab Kesimpulan (`0` sitasi parentetis, naratif, `<w:sdt>` Mendeley Cite, catatan kaki rujukan, maupun URL/DOI).
* **Gerbang Visual & Tata Letak Semua Halaman PDF (`skills/journal-template-adapter/references/pdf_visual_layout_gate.py`):** Memindai seluruh halaman PDF pasca-ekspor Word via `pymupdf` untuk menangkap otomatis halaman kosong penuh (*blank page*), footer/header terpotong (`E-` atau separuh tinggi glif), halaman *widow* (1–4 baris), heading/label kutipan yatim, aksara Arab pecah per huruf (*disconnected glyphs*) atau bertabrakan (*overlap*) dengan Latin, serta ketidaksinkronan ISSN/tahun lintas halaman + opsi `--export-issue-pngs`.
* **Perbaikan BiDi Arab Inline & Anti-Orphan/Anti-Split (`ooxml_template_merger.py fix-layout`):** Mengeluarkan tanda kurung `()`, `[]`, kutip `"`, dan koma tepi dari run `<w:rtl/>`, menyisipkan LRM (`U+200E`) fungsional di batas Arab–tanda baca LTR (sambil dilindungi dari penghapusan oleh `clean-meta`), membersihkan spasi sebelum koma Arab (` ،`), melindungi *shaping* aksara Arab di Daftar Pustaka (`<w:rtl/>` + font `<w:cs>` non-miring), mengunci `<w:keepNext/>`/`<w:cantSplit/>` pada Heading, pasangan `Bait/Data -> Arab -> Terjemahan:`, dan tabel Bagan 1-kolom, serta opsi `--left-align-bib`.
* **Audit Konsistensi Lintas-Zona Template (`journal_template_inspector.py`):** Memeriksa paritas `P-ISSN`, `E-ISSN`, `Tahun`, `DOI` (`//` ganda), serta field `PAGE` vs placeholder statis `x` lintas Header hlm. 1, kotak lisensi CC-BY, dan Footer ganjil/genap.
* **Paritas 2-Arah Sitasi <-> Daftar Pustaka & Cek Keutuhan Entri Akhir (`docx-builder-and-word-audit.py`):** Menangkap sitasi in-text yang absen di Daftar Pustaka, entri tak tersitir, entri terakhir terpotong di tengah kalimat, Daftar Pustaka rata kanan-kiri (`justify`), konjungsi kapital *auto-Title-Case* (`Dan`/`Dengan`), mononim campuran, serta risiko aksara Arab tak ter-shape di Daftar Pustaka.
* **Dukungan Fleksibel Genre Proposal Skripsi/Tesis (`--genre auto|article|proposal-skripsi|skripsi-tesis`):** `manuscript_sections.py` mendukung heading 1 baris maupun 2 baris (`BAB I` + `PENDAHULUAN`, `BAB II LANDASAN TEORI`, `BAB III METODE`, `Ucapan Terima Kasih`), dipadukan panduan acuan fleksibel di `structure-and-writing-playbook.md` yang tetap menempatkan pedoman resmi tiap instansi sebagai Prioritas 1.
* **Perluasan Detektor EYD V & Prosa Indonesia (`docx_prose_metrics.py`):** Menambahkan deteksi preposisi menelan subjek yang diperluas (`Di/Dalam/Melalui ... memiliki/menyebabkan`), pleonasme & kalke nyata (`dikarenakan adanya`, `akan dapat`, `hanya sekadar`, `adalah bahwa`, `dalam kepraktisan`), kata menempel tanpa spasi (`-nyamenjadi`), spasi ganda di perbatasan Arab–Latin, serta campuran angka–huruf dalam satu kalimat data serial.
* **Cek *Auto-Title-Case* & Aksara Arab di `bib_ris_auditor.py`:** Menambahkan peringatan konjungsi kapital dan judul bermuatan aksara Arab pada audit RIS maupun BibTeX.
* **4 Skenario Uji Regresi Baru (`tests/SCENARIOS.md` & `tests/run_all_tests.py`):** Total menjadi 14 skenario otomatis end-to-end.

---

## [2.0.0] — 2026-12-09

### Ditambahkan
* **2 Skill Baru:**
  * `skills/ojs-sinta-journal-finder`: pencarian & audit *live* portal OJS + verifikasi ketat `sinta.kemdiktisaintek.go.id` berbasis ISSN eksak atau judul utuh (`>= 0,88`), anti-bug substring, deteksi spam/HTTP 403, tautan profil resmi SINTA wajib, dan `references/ojs_sinta_verifier.py`.
  * `skills/journal-template-adapter`: forensik template `.docx` vs 2–3 PDF edisi terbaru (`journal_template_inspector.py`), *shell-based merge* + fallback glif Arab/diakritik + pemisahan koma LTR-Arab + patch tahun header (`ooxml_template_merger.py`), gerbang ketat ukuran/jenis font run-by-run (`strict_font_gate.py`), serta checklist audit form OJS pra-submisi (`template-adaptation-and-ojs-checklist.md`).
* **1 Subagen *Read-Only* Baru:** `agents/journal-submission-auditor.md` (5 gerbang publikasi OJS/SINTA, template, font, Word COM, & form OJS).
* **Kendali Panjang Naskah 3.000–8.000 Kata:** `word-budget-and-section-planning.md` (matriks alokasi, 4 lingkup hitung, porsi token Arab verbatim, peta argumen, *Continuity Ledger*) + subperintah `wordcount` & `consistency` pada `docx-builder-and-word-audit.py` + `manuscript_sections.py`.
* **Mesin Metrik Prosa Akademik Indonesia & *Preservation Validator* (ATM berlisensi MIT):**
  * `id-academic-ai-tells-and-editing-contract.md` (katalog A–G Indonesia, 12 kalke EN->ID + tabel kalke AR->ID, Signal I & Staging, 7 guardrail *Never Inject These*, kartu `ec-*`, *Editing Contract* 5 pilar, 4 mode kerja, *2-pass ceiling*, *no-op rule*, 11 cek *cross-model*, bukti bias detektor bahasa Arab `arXiv:2511.16690`).
  * `docx_prose_metrics.py` (port XML-aware dari `humanizer-indonesia/scripts/metrik.py`, MIT; masking `<w:sdt>` & Arab RTL + `--per-section` + `--json`).
  * `docx_preservation_validator.py` (port *claim invariants* Bahasa Indonesia + diff-spans dari `avoid-ai-writing`, MIT + 11 cek *cross-model* + proteksi byte-for-byte `<w:sdt>` Mendeley & aksara Arab verbatim).
* **Utilitas Korpus Arab, Arsip Web, OCR, & Bundler 20-File:**
  * `arabic_corpus_scanner.py` (bebas bug koma Arab `U+060C`, normalisasi proklitik `و/ف/ب/ل/ك` & `للـ`, cek *rawi*, peta kolokasi, pencarian kamus normal + *Reversed Arabic OCR* + ekspor PNG).
  * `web_corpus_archiver.py` (arsip legal HTML + SHA-256 + PDF luring Edge/Chrome headless + paritas 3-arah).
  * `winrt_ocr_helper.ps1` (zero-install Windows WinRT Native OCR untuk PDF scan buku).
  * `ai_context_bundler.py` (pemaket <=20 berkas untuk asisten AI: *standalone* + bundel PDF ber-bookmark + dosir kamus).
* **Konfigurasi, Contoh, Lisensi, & CI/Test Suite:**
  * `THIRD_PARTY_NOTICES.md` (atribusi MIT lengkap 5 repositori sumber terbuka).
  * `examples/` (`README.md`, `audit-config.example.json`, `voice-template-akademik-id.md`, `before-after-academic-id.md`, dan 4 profil `examples/house-style/*.json`).
  * `scripts/house_style_checker.py` dan `scripts/validate_plugin_kit.py`.
  * `tests/SCENARIOS.md` (10 skenario TDD) dan `tests/run_all_tests.py`.

### Diperbaiki & Dimatangkan
* **`rules/AGENTS.md` & seluruh 5 agent sebelumnya:** menambahkan disiplin Pra-Draf (Tahap Awal, Tahap Transisi, kerangka vs prosa jadi, *Title-Last Rule*, diskusi di chat tanpa membuat file sepihak, anti-*sycophancy*, 1 teori utama non-dominan pendukung, ketepatan rumpun metode *Mahsun* vs *Sudaryanto* vs *Miles*, serta larangan menulis Dapus dari memori di chat).
* **`bib_ris_auditor.py`:** menghapus hardcoding domain kasus lama (`aldiwan.net` -> `--allowed-domains`), menambahkan strict BibTeX brace-balance parser (menangkap bug `Tad}a>dd`), menambahkan cek batas keras Mendeley **`edition <= 20` karakter**, cek residu `.bak`, cek ukuran biner riil di `peek`, serta subperintah `dedup`, `subset`, `check-doi` (Crossref live), dan `rename`.
* **`injector-and-inspector.py`:** menambahkan transplantasi `word/webextensions/*` lintas-template (`migrate-webext`) dan pembersihan selektif `MENDELEY_BIBLIOGRAPHY` (`prune-bib`).
* **`docx-builder-and-word-audit.py`:** memperbaiki deteksi en-dash non-rentang, pemecah kalimat sadar singkatan akademik (`dkk.`, `et al.`, `hlm.`, `No.`), memindahkan pola proyek ke konfigurasi JSON, menambahkan `--mode pure-narrative|coded-tables`, cek residu markdown/OOXML tabel/`hlm.` sitasi, serta Word COM `ComputeStatistics(0)`, *section-to-page mapping*, dan `--export-png`.
* **`oa_reference_fetcher.py` & `third-party-critique-fact-checker`:** menambahkan subperintah `verify-doi` (Crossref REST API), saringan anti-*ghost corpus*, dan template *Rebuttal Letter* anti-*wrong-reader recap*.
* **`.gitignore`:** mengecualikan `.temp/` dan `.outer-references/` dari Git secara permanen.

---

## [1.1.0] — 2026-11-30
* Rilis awal publik `indonesian-arabic-academic-research-kit`: 5 skills, 5 agents, `rules/AGENTS.md`, `README.md` Bahasa Indonesia, dan lisensi MIT.
