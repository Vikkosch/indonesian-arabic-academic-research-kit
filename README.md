# Indonesian–Arabic Academic Research & Manuscript Kit (v2.1.0)

Bundel lengkap **7 Skills**, **6 Agents**, **Global Rules**, **Konfigurasi House-Style & Preset Suara**, **Skrip Deterministik**, dan **Suite Uji Otomatis** untuk riset, penulisan artikel ilmiah **3.000–8.000 kata** (serta dukungan fleksibel **proposal skripsi/tesis** sesuai pedoman tiap instansi), audit filologi Bahasa Indonesia–Arab, manajemen Mendeley Cite v3 & `.ris`/`.bib`, pencarian jurnal **OJS/SINTA**, adaptasi template jurnal `.docx`, gerbang visual PDF semua halaman, hingga audit pra-submisi OJS.

---

## 1. Struktur Paket v2.1.0

### 1.1. Global Rules ([rules/AGENTS.md](rules/AGENTS.md))
* Kewajiban baca teks penuh sebelum bertindak (termasuk WinRT OCR/PNG untuk pindaian & deteksi *ghost corpus*), pembedaan **kerangka draf** vs **prosa jadi**, **Judul Terakhir (*Title-Last Rule*)**, diskusi di chat tanpa membuat file sepihak, anti-*sycophancy*, **1 teori utama tunggal** (pendukung non-dominan), serta **larangan mutlak sitasi/rujukan bentuk apa pun di Kesimpulan (`0` sitasi/rujukan)**.
* Kendali panjang **3.000–8.000 kata** (*word budget* + *Continuity Ledger*) plus dukungan fleksibel genre proposal skripsi/tesis (pedoman instansi tetap Prioritas 1), profil Non-Diakritik + koma atas (`'`) default (dengan pengecualian PDF asli berdiakritik), *bold* terstruktur (`0` *bold* acak), prosa alami EYD V/KBBI (22 diagnostik kaidah termasuk preposisi menelan subjek, pleonasme/kalke nyata, kata menempel, campuran angka–huruf data serial, *Editing Contract* 5 pilar, 4 mode, *2-pass ceiling*, *no-op rule*, 7 guardrail *Never Inject These*, 11 cek *cross-model*), serta prinsip **suara peneliti & EYD V menang atas skor detektor AI**.
* Isolasi BiDi Arab inline + LRM (`U+200E`), anti-orphan/anti-split (`keepNext`/`cantSplit`), paritas 2-arah sitasi <-> Daftar Pustaka rata kiri, verifikasi *live* OJS/SINTA (wajib URL profil resmi SINTA), forensik template lintas-zona terhadap 2–3 PDF edisi terbaru, gerbang visual PDF semua halaman (`pdf_visual_layout_gate.py`), serta batasan teknis transparan.

### 1.2. Tujuh Skills (`skills/*/SKILL.md`)
1. **[`arabic-academic-article-pipeline`](skills/arabic-academic-article-pipeline/SKILL.md)** — Alur 7 fase (dengan Pra-Draf & Tahap Transisi) untuk naskah `3.000–8.000` kata (kualitatif, kuantitatif, campuran):
   * Panduan jatah kata & *Continuity Ledger* (`word-budget-and-section-planning.md`), katalog tell AI Indonesia–Arab & *Editing Contract* (`id-academic-ai-tells-and-editing-contract.md`), playbook arsitektur & batas bab (`structure-and-writing-playbook.md`), katalog filologi & bug `U+060C` (`arabic-philology-and-pitfalls.md`), standar `.docx` (`docx-formatting-and-layout-standard.md`), dan sanitasi metadata (`metadata-sanitization-guide.md`).
   * Skrip terpadu: `docx-builder-and-word-audit.py` (`audit`, `wordcount`, `consistency`, `prose`, `preserve`, `check-meta`, `clean-meta`, Word COM `ComputeStatistics(0)/(2)` + peta halaman per bab + ekspor PNG), `manuscript_sections.py`, `docx_prose_metrics.py`, `docx_preservation_validator.py`, `arabic_corpus_scanner.py`, `web_corpus_archiver.py`, dan `winrt_ocr_helper.ps1`.
2. **[`bib-ris-reference-auditor`](skills/bib-ris-reference-auditor/SKILL.md)** — Audit paritas 1-to-1 berkas fisik, strict BibTeX brace-balance parser, batas keras Mendeley **`edition <= 20` karakter**, penghapusan polusi URL, deduplikasi SHA-256 (`dedup`, hormati pengecualian ekstensi berbeda), ekspor `subset` khusus entri tersitir, verifikasi *live* DOI Crossref (`check-doi`), `rename`, serta pemaket <=20 berkas untuk asisten AI (`ai_context_bundler.py`).
3. **[`mendeley-cite-docx-injector`](skills/mendeley-cite-docx-injector/SKILL.md)** — Inspeksi XML-aware `<w:sdt>` & `MENDELEY_BIBLIOGRAPHY`, perbaikan penulis lembaga & bug `suppress-author`, injeksi UUID yang sudah ada, **transplantasi `word/webextensions/*` lintas-template (`migrate-webext`)**, dan pembersihan selektif entri tak terpakai (`prune-bib`).
4. **[`open-access-reference-finder`](skills/open-access-reference-finder/SKILL.md)** — Pencarian sumber *open-access* legal gratis (`PDF`/`TXT`/`EPUB`/`DOCX`/`HTML`, 5–10 tahun, Indonesia -> Inggris -> Arab) via OpenAlex & meta-tag OJS, verifikasi DOI Crossref (`verify-doi`), serta saringan teks penuh anti-*ghost corpus*.
5. **[`third-party-critique-fact-checker`](skills/third-party-critique-fact-checker/SKILL.md)** — Verifikasi *read-only* kritik satu atau multi-sumber (pembimbing, penguji, reviewer, AI lain) terhadap buku PDF/kitab gramatika/XML, matriks resolusi konflik, dan template *Rebuttal Letter* anti-*wrong-reader recap*.
6. **[`ojs-sinta-journal-finder`](skills/ojs-sinta-journal-finder/SKILL.md)** *(Baru)* — Crawler *live* portal OJS + verifikasi ketat `sinta.kemdiktisaintek.go.id` berbasis **ISSN eksak atau judul utuh** (anti-bug substring), deteksi spam/HTTP 403, tabel ranking lolos & tabel gugur transparan, tautan profil SINTA wajib, serta draf pesan editor (`ojs_sinta_verifier.py`).
7. **[`journal-template-adapter`](skills/journal-template-adapter/SKILL.md)** — Forensik template `.docx` lintas-zona (`Header <-> CC-BY <-> Footer` + cek field `PAGE`) vs 2–3 PDF edisi terbaru (`journal_template_inspector.py`), *shell-based merge* + fallback glif font non-Arab (`Bell MT` -> `Times New Roman`) + `fix-layout` (isolasi BiDi kurung/koma/LRM `U+200E`, proteksi *shaping* Arab Dapus, rata kiri Dapus, anti-orphan/Bagan) + patch tahun header/footer (`ooxml_template_merger.py`), gerbang ketat ukuran/jenis font (`strict_font_gate.py`), **gerbang visual PDF semua halaman (`pdf_visual_layout_gate.py`)**, serta checklist audit form pra-submisi OJS.

### 1.3. Enam Agents (`agents/*.md`)
* **Koordinator Utama:** `academic-research-orchestrator` (alur terpadu 10 tahap).
* **Lima Subagen Auditor *Read-Only*:** `primary-theory-verifier`, `arabic-corpus-grammar-auditor`, `reference-mendeley-auditor`, `academic-prose-validator` (8 gerbang), dan **`journal-submission-auditor`** *(Baru — 5 gerbang publikasi)*.

### 1.4. Contoh, Tooling Repo, & Suite Uji (`examples/`, `scripts/`, `tests/`)
* `examples/`: `audit-config.example.json`, `voice-template-akademik-id.md`, `before-after-academic-id.md`, serta 4 profil *house-style* deklaratif (`jurnal-sinta-id.json`, `skripsi-tesis-id.json`, `jurnal-b5-bellmt.example.json`, `arab-linguistics-en.json`).
* `scripts/`: `house_style_checker.py` (validator mekanik *house-style*) dan `validate_plugin_kit.py` (CI validator integritas paket, tautan, sintaks Python, & anti-kebocoran berkas privat).
* `tests/`: `SCENARIOS.md` (14 skenario TDD terstruktur) dan `run_all_tests.py` (uji otomatis Python stdlib terhadap seluruh skrip deterministik).

---

## 2. Pemasangan & Uji Cepat

Salin repositori ini ke direktori plugin Antigravity (`~/.gemini/config/plugins/indonesian-arabic-academic-research-kit`), lalu aktifkan di menu **Customizations**.

**Dependensi Python:** `python-docx`, `lxml`, dan opsional `pymupdf` (untuk inspeksi/OCR/bundle PDF & ekspor PNG). Seluruh validasi paket dapat diuji langsung:

```bash
# Validasi struktur plugin, frontmatter, tautan, sintaks Python, & anti-kebocoran file privat
python scripts/validate_plugin_kit.py

# Jalankan seluruh suite uji deterministik (membangun .docx/.ris/.bib sintetis sementara)
python tests/run_all_tests.py
```

---

## 3. Lisensi & Atribusi Pihak Ketiga

Dirilis di bawah lisensi [MIT](LICENSE). Atribusi dan pemberitahuan lisensi MIT atas pola dan mekanisme yang diadaptasi secara etis (*ATM*) dari proyek sumber terbuka pihak ketiga tercatat lengkap di [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).
