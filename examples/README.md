# Direktori Contoh, Konfigurasi Audit, & Profil Gaya (`examples/`)

Direktori ini menyediakan berkas konfigurasi deklaratif, contoh preset suara peneliti, dan katalog perbandingan prosa *Sebelum vs. Sesudah* yang 100% generik (bebas data pribadi) agar seluruh skrip audit dan skill penulisan dapat dikalibrasi tanpa mengubah kode sumber.

---

## 1. Isi Direktori

| Berkas | Fungsi Utama | Digunakan Oleh |
| :--- | :--- | :--- |
| [audit-config.example.json](audit-config.example.json) | Konfigurasi generik auditor: kode internal, domain polusi URL, nama platform non-miring, alias heading, proporsi jatah kata `3.000–8.000`, ambang toleransi, dan ambang redundansi | `docx-builder-and-word-audit.py`, `docx_prose_metrics.py`, `bib_ris_auditor.py` |
| [voice-template-akademik-id.md](voice-template-akademik-id.md) | Kerangka kosong preset suara pribadi peneliti akademik (adaptasi MIT dari `humanizer-indonesia`) dengan tag keyakinan `[K]`/`[S]`/`[T]`/`[X]` dan kontrol negatif | `arabic-academic-article-pipeline` (Langkah Kalibrasi Suara) |
| [before-after-academic-id.md](before-after-academic-id.md) | Katalog contoh konkret perbaikan prosa akademik Indonesia–Arab (Pendahuluan, Awalan Pembahasan, Kalke Inggris->ID & Arab->ID, Nominalisasi, Triplet, Penyangkalan Antisipatif, Tabel, & Glosa) | `arabic-academic-article-pipeline`, `academic-prose-validator` |
| [house-style/jurnal-sinta-id.json](house-style/jurnal-sinta-id.json) | Profil bawaan artikel jurnal SINTA Indonesia (A4, 2,54 cm, APA 7, Non-Diakritik + koma atas `'`, 0 em/en dash, 0 bold acak, larangan `saya`) | `scripts/house_style_checker.py`, `journal-template-adapter` |
| [house-style/skripsi-tesis-id.json](house-style/skripsi-tesis-id.json) | Profil makalah/skripsi/tesis Indonesia ber-cover (A4, margin 4-4-3-3 cm) | `scripts/house_style_checker.py` |
| [house-style/jurnal-b5-bellmt.example.json](house-style/jurnal-b5-bellmt.example.json) | Contoh profil template jurnal khusus non-A4 (JIS B5, font Latin `Bell MT`, fallback Arab `Times New Roman`, abstrak bilingual 100–150 kata, aturan ukuran font ketat) | `strict_font_gate.py`, `journal-template-adapter` |
| [house-style/arab-linguistics-en.json](house-style/arab-linguistics-en.json) | Profil jurnal internasional berbahasa Inggris bidang linguistik/sastra Arab (opsional transliterasi diakritik IJMES) | `scripts/house_style_checker.py` |

---

## 2. Skema `examples/house-style/*.json` & Hierarki Prioritas (*Precedence*)

Setiap berkas profil gaya memisahkan dua lapisan:
1. **`register`** *(model-applied)*: arahan nada, sudut pandang, gaya transisi, dan keseimbangan teori yang diterapkan agen saat menulis/menyunting.
2. **`mechanics`** *(deterministic / advisory)*: aturan terukur yang diverifikasi oleh `scripts/house_style_checker.py` dan `strict_font_gate.py`:
   * **Hard Checks (exit `1` jika dilanggar):** `emDash` (`never` | `sparing`), `enDashInProse` (`never` | `range-only`), `guillemets` (`never`), `boldInProse` (`never`), `transliteration` (`plain-ascii-apostrophe` | `ijmes-diacritics`), `pronounSaya` (`never` | `allowed`), `citationPageNumbers` (`optional` | `forbid-for-theory`), `dataMode` (`pure-narrative` | `coded-tables`).
   * **Advisory Checks (peringatan tinjauan):** `wordRange` (`[min, max]`), `abstractWords` (`[min, max]`), `conclusionMaxParagraphs`, `paperSizeCm`, `fontContract`.

**Urutan Prioritas Saat Terjadi Konflik:**
```text
1. Source Fidelity (kebenaran data, kutipan Arab verbatim, angka, sitasi)
2. Protected Content (<w:sdt> Mendeley Cite v3, teks Arab primer, tabel data, kutipan langsung)
3. Template & PDF Terbitan Terbaru Jurnal Target (mengalahkan asumsi umum)
4. Context Applicability (pengecualian F1-F10 & G1-G4)
5. House-Style Mechanics (JSON config pengguna)
6. Explicit Voice / Preset Suara Peneliti (voice-*.md tanpa placeholder)
7. Inferred Register Default (akademik Indonesia baku EYD V)
```

---

## 3. Contoh Pemakaian CLI

```bash
# 1. Audit jatah kata & konsistensi memakai konfigurasi kustom
python skills/arabic-academic-article-pipeline/references/docx-builder-and-word-audit.py wordcount "naskah.docx" --target 5000 --scope body --min 3000 --max 8000 --config examples/audit-config.example.json

# 2. Validasi mekanik house-style terhadap profil jurnal SINTA Indonesia
python scripts/house_style_checker.py "naskah.docx" --style examples/house-style/jurnal-sinta-id.json

# 3. Validasi gerbang ukuran font ketat untuk template B5 Bell MT
python skills/journal-template-adapter/references/strict_font_gate.py "naskah_b5.docx" --profile examples/house-style/jurnal-b5-bellmt.example.json
```
