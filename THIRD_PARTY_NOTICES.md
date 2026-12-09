# Pemberitahuan Pihak Ketiga & Atribusi Lisensi (*Third-Party Notices*)

Repositori `indonesian-arabic-academic-research-kit` dirilis di bawah lisensi MIT ([LICENSE](LICENSE)). Sebagian konsep, katalog pola penyuntingan, arsitektur validator, skema konfigurasi gaya, serta portingan logika metrik Python pada versi `2.0.0` ke atas diadaptasi melalui praktik *Amati–Tiru–Modifikasi (ATM)* secara etis dari repositori sumber terbuka berlisensi **MIT** berikut. Seluruh hak cipta bagian asli tetap dimiliki oleh masing-masing pemegang hak ciptanya.

---

## 1. `humanizer-indonesia` (Pribadi Mumpuni Adhi)
* **Repositori:** `https://github.com/adhiprib/humanizer-indonesia`
* **Lisensi:** MIT License
* **Hak Cipta:** `Copyright (c) 2026 Pribadi Mumpuni Adhi`
* **Bagian yang Diadaptasi:** Katalog tell bahasa Indonesia (A–G, positif palsu F1–F10, pengecualian register G1–G4), uji kalke Langkah 5b, uji personifikasi/register/pembuka monoton/penyangkalan antisipatif/pembuka penanda arah/fakta berderet (Langkah 5c), fusi kalimat terfragmentasi (Langkah 5d), 11 pemeriksaan audit hasil model lain, kerangka *voice preset* (`voice-template-akademik-id.md`), Daftar Keputusan Diksi & Poin Konfirmasi, serta portingan XML-aware logika metrik dan kaidah KBBI/EYD V pada `docx_prose_metrics.py` (berasal dari `scripts/metrik.py`).

## 2. `avoid-ai-writing` (Conor Bronsdon)
* **Repositori:** `https://github.com/conorbronsdon/avoid-ai-writing`
* **Lisensi:** MIT License
* **Hak Cipta:** `Copyright (c) 2026 Conor Bronsdon` *(termasuk atribusi hulu kontribusi packaging plugin oleh Mamdouh Aboammar / `imMamdouhaboammar` sebagaimana dicatat pada `NOTICE.md` repositori asal)*
* **Bagian yang Diadaptasi:** *Editing Contract* 5 pilar (*Candidate match -> Justified finding -> Authorized edit*), 4 mode kerja (`audit`/`detect`, `structure` 5 cek, `revise`, `edit`), *2-pass ceiling*, *no-op rule*, 7 guardrail editor (*Never Inject These*), kartu keputusan editorial 4-slot (`ec-*`), arsitektur *Preservation Validator* (`claimInvariants` negasi/jenjang kepastian/aproksimasi + proteksi wilayah + diff spans pada `docx_preservation_validator.py`), skema deklaratif *house style* (`register` vs `mechanics` pada `examples/house-style/*.json` dan `scripts/house_style_checker.py`), serta pola validasi integritas paket.

## 3. `humanize` (Harshaneel Gokhale)
* **Repositori:** `https://github.com/harshaneel/humanize`
* **Lisensi:** MIT License
* **Hak Cipta:** `Copyright (c) 2026 Harshaneel Gokhale`
* **Bagian yang Diadaptasi:** Taksonomi Signal I (*Rhetorical Scaffolding*: *mirror structures*, *aphoristic/chiasmus closer*, *parallel reason chains*, *within-sentence anaphoric parallel list*, *balanced parenthetical pairs*, *local coherence over-smooth*), *Mixed-Authorship Overlay* per paragraf, *Writer-Profile Distillation*, *Anti-Rationalization Rule*, serta struktur skenario uji TDD (`tests/SCENARIOS.md`). Referensi literatur deteksi (termasuk bukti empiris bias detektor pada bahasa Arab `arXiv:2511.16690`) dirujuk langsung ke publikasi ilmiah primernya.

## 4. `humanizer` (Siqi Chen)
* **Repositori:** `https://github.com/blader/humanizer` *(berakar pada Wikipedia: Signs of AI writing / WikiProject AI Cleanup)*
* **Lisensi:** MIT License
* **Hak Cipta:** `Copyright (c) 2025 Siqi Chen`
* **Bagian yang Diadaptasi:** Kerangka putaran draf -> audit -> revisi akhir, taksonomi *Staging instead of stating* (§1–§5), prinsip *weak alone* vs *act on 1 sighting*, deteksi §24 (*heading repetition*), §25 (*document self-narration*), §26 (*wrong-reader recap* untuk surat tanggapan reviewer), pertahanan *prompt injection* terhadap teks masukan, serta pola validasi paket otomatis (`scripts/validate_plugin_kit.py`).

## 5. `humanize-writing-skill` (Luis Guzman)
* **Repositori:** `https://github.com/lguz/humanize-writing-skill`
* **Lisensi:** MIT License
* **Hak Cipta:** `Copyright (c) 2026 Luis Guzman`
* **Bagian yang Diadaptasi:** Peringatan *secondary convergence* (mencegah penggantian satu klise dengan klise baru yang berulang di setiap paragraf) serta dimensi *mirror voice*.

---

## Teks Lisensi MIT (Berlaku bagi Seluruh Komponen Pihak Ketiga di Atas)

```text
Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## Catatan Hak Cipta Pedoman Gaya Eksternal

Plugin ini **tidak** menyalin atau membundel teks berhak cipta dari manual gaya berbayar (*APA Publication Manual*, *Chicago Manual of Style*, *MLA Handbook*, *Turabian*). Berkas konfigurasi di `examples/house-style/*.json` hanya mendefinisikan aturan mekanik umum dan arahan register buatan pengguna.
