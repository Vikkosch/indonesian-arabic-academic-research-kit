# Indonesian–Arabic Academic Research & Manuscript Kit

Bundel **Skills**, **Agents**, dan **Global Rules** untuk riset dan penulisan artikel ilmiah Bahasa Indonesia–Arab (EYD V, filologi Arab, pencarian referensi *open-access*, audit `.ris`/`.bib`, sitasi Mendeley Cite v3 `.docx`, serta verifikasi kritik penelaah).

## Struktur Paket

- **Global Rules (`rules/AGENTS.md`):** Kewajiban membaca referensi sebelum bertindak, larangan halusinasi/*overclaim*/argumen dari data palsu, standar Non-Diakritik default (dengan pengecualian daftar pustaka jika PDF asli berdiakritik), *bold* terstruktur, prosa alami EYD V, standar `.docx` bawaan, serta batasan teknis transparan.
- **5 Skills (`skills/*/SKILL.md`):**
  - `arabic-academic-article-pipeline` — Alur 7 fase penulisan (kualitatif, kuantitatif, campuran), standar tata letak `.docx`, pembersih metadata luar (`check-meta`/`clean-meta`), dan audit halaman Word COM.
  - `open-access-reference-finder` — Pencarian referensi *open-access* gratis (`PDF`/`TXT`/`EPUB`/`DOCX`/`HTML`, 5–10 tahun, prioritas Indonesia -> Inggris -> Arab) dengan abstrak asli terverifikasi.
  - `third-party-critique-fact-checker` — Verifikasi kritik dari satu atau banyak penelaah/AI terhadap berkas fisik dan matriks resolusi konflik.
  - `mendeley-cite-docx-injector` — Inspeksi, perbaikan penulis lembaga & `suppress-author`, audit `MENDELEY_BIBLIOGRAPHY`, serta injeksi `<w:sdt>` Mendeley Cite v3 (khusus UUID yang sudah ada di dokumen).
  - `bib-ris-reference-auditor` — Audit paritas 1-to-1 berkas fisik, penghapusan polusi URL, cek visual CMap PDF, dan sinkronisasi `.ris`/`.bib`/`.docx`.
- **5 Agents (`agents/*.md`):** `academic-research-orchestrator` (koordinator utama) bersama 4 auditor *read-only* (`primary-theory-verifier`, `arabic-corpus-grammar-auditor`, `reference-mendeley-auditor`, `academic-prose-validator`).

## Pemasangan Singkat

Salin folder ini ke direktori plugin Antigravity (`~/.gemini/config/plugins/indonesian-arabic-academic-research-kit`), lalu aktifkan di menu **Customizations**. Skrip Python membutuhkan `python-docx`, `lxml`, dan opsional `pymupdf` (untuk inspeksi halaman/CMap PDF).

## Lisensi

Dirilis di bawah lisensi [MIT](LICENSE).
