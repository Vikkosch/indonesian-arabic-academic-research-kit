# Panduan Kendali Panjang Naskah 3.000–8.000 Kata, Alokasi per Bagian, & *Continuity Ledger*

Dokumen ini menjadi acuan operasional Fase 0, Fase 4, dan Fase 6 pada `arabic-academic-article-pipeline` agar naskah artikel ilmiah sepanjang **3.000–8.000 kata** tetap proporsional antarbab, tidak menggelembung di Pendahuluan, tidak menipis di Hasil/Pembahasan, serta bebas kontradiksi ketika ditulis bagian per bagian.

---

## 1. Dua Pertanyaan Wajib Fase 0 (Sebelum Menulis Satu Paragraf pun)

Jurnal ilmiah tidak seragam dalam mendefinisikan batas kata. Sebelum menyusun kerangka atau draf, agen **WAJIB** mengonfirmasi dua parameter berikut:

1. **Target Panjang atau Rentang Jurnal:**
   * Artikel jurnal ringkas/SINTA umum: `3.000–4.500` kata (~12–15 halaman B5/A4 spasi 1,15–1,5).
   * Artikel jurnal standar (SINTA 1–4 / internasional): `4.500–6.500` kata (~15–20 halaman).
   * Artikel jurnal panjang / korpus & analisis mendalam (Scopus Q1–Q3 / studi filologi panjang): `6.500–8.000` kata (~20–26 halaman).
2. **Lingkup Hitung (*Counting Scope*) yang Dipakai Jurnal Target:**
   * **`body`** *(paling umum untuk kontrol internal)*: hanya batang tubuh inti `A. Pendahuluan` + `B. Metode` + `C. Hasil dan Pembahasan` + `D. Kesimpulan`.
   * **`abstract+body`**: `Abstrak` + batang tubuh `A–D`.
   * **`all-except-references`**: seluruh naskah mulai Judul, Abstrak, Kata Kunci, `A–D`, hingga Lampiran (tanpa Daftar Pustaka).
   * **`all`**: keseluruhan dokumen termasuk Daftar Pustaka (paling dekat dengan angka total Microsoft Word `ComputeStatistics(0)`).

---

## 2. Matriks Alokasi Jatah Kata Acuan (3.000–8.000 Kata)

Proporsi bawaan untuk batang tubuh `A–D` (total `100%` body, toleransi sehat **`±10%`** per bagian; dapat diubah lewat berkas konfigurasi JSON pada `examples/audit-config.example.json`):

| Bagian Artikel | Porsi Body A–D | Target `3.000` kata (Body) | Target `5.000` kata (Body) | Target `6.500` kata (Body) | Target `8.000` kata (Body) | Fungsi Utama & Rambu Proporsi |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Abstrak** *(di luar body)* | Tetap | `190–250` *(atau `100–150` sesuai template)* | `190–250` | `190–250` | `190–250` | 5 *moves* padat, bebas sitasi panjang & kode internal |
| **A. Pendahuluan** | **18%** | `540` (`486–594`) | `900` (`810–990`) | `1.170` (`1.053–1.287`) | `1.440` (`1.296–1.584`) | Corong terbalik, 1 contoh empiris, *gap* 4–7 studi inti, RM; jangan bocorkan Metode/Hasil |
| **B. Metode Penelitian** | **13%** | `390` (`351–429`) | `650` (`585–715`) | `845` (`761–930`) | `1.040` (`936–1.144`) | Desain, sumber data, teknik kumpul & analisis sesuai rumpun ilmu, definisi batas kategori |
| **C. Hasil dan Pembahasan** | **62%** *(~38% Hasil + ~24% Pembahasan)* | `1.860` (`1.674–2.046`) | `3.100` (`2.790–3.410`) | `4.030` (`3.627–4.433`) | `4.960` (`4.464–5.456`) | Jantung artikel: pengantar substantif -> bukti verbatim/statistik -> analisis teori utama -> Pembahasan (diawali ringkasan temuan + dialog pustaka) |
| **D. Kesimpulan** | **7%** | `210` (`189–231`) | `350` (`315–385`) | `455` (`410–501`) | `560` (`504–616`) | 2–3 paragraf padat (atau maks. 2 paragraf sesuai template), jawab RM + batas + saran, 0 sitasi baru |

> **Catatan Kejujuran:** Matriks di atas adalah **acuan kerja proporsional**, bukan peraturan kaku yang mengalahkan pedoman jurnal. Apabila template jurnal menetapkan batas halaman per bagian (misalnya *Pendahuluan 2–3 halaman B5* dan *Kesimpulan maksimal 2 paragraf*), **aturan jurnal target wajib didahulukan**.

---

## 3. Perlakuan Khusus Kutipan Arab Verbatim terhadap Hitungan Kata

Pada artikel Bahasa dan Sastra Arab, kutipan bait syair, ayat, hadis, atau paragraf pidato Arab ikut dihitung sebagai kata oleh Microsoft Word dan skrip `wordcount`. Hal ini menimbulkan dua risiko nyata:
1. **Ilusi Kepanjangan Naskah:** Naskah terbaca 5.200 kata di Word, padahal 1.700 kata di antaranya adalah kutipan Arab verbatim dan terjemahannya sehingga porsi analisis bahasa Indonesia hanya ~3.500 kata.
2. **Pencampuran Analisis Prosa:** Mengukur panjang kalimat bahasa Indonesia tanpa memisahkan paragraf Arab akan merusak rerata dan simpangan baku prosa.

**Aturan Operasional:**
* Jalankan subperintah `wordcount` pada [docx-builder-and-word-audit.py](docx-builder-and-word-audit.py) yang memisahkan kolom **`Kata` (total)** dan **`Arab` (token beraksara Arab)** serta melaporkan rasio `% Token Arab` di body.
* Idealnya, porsi token Arab verbatim di batang tubuh artikel jurnal berada di kisaran **`≤ 25–30%`** dari total kata body (kecuali edisi filologi/suntingan teks kritis). Jika korpus primer sangat panjang, simpan teks korpus utuhnya pada **dokumen korpus pendamping** (`Korpus_...docx`) atau Lampiran, lalu kutip secara selektif namun tetap utuh per unit bukti di batang tubuh artikel.

---

## 4. Protokol Penulisan Bertahap (*Section-by-Section*) untuk Naskah 5.000–8.000 Kata

Menulis artikel panjang sekaligus dalam satu generasi berisiko tinggi menurunkan kedalaman analisis dan memicu inkonsistensi angka antarbab. Gunakan dua artefak kontrol kerja berikut:

### 4.1. Peta Argumen & Jatah Kata per Subbab (Disepakati Sebelum Menulis Bab A)

| Bab / Subbab | Klaim Inti Subbab | Bukti Data / Unit Korpus yang Dialokasikan | Sitasi yang Ditetapkan | Jatah Kata |
| :--- | :--- | :--- | :--- | :--- |
| `A. Pendahuluan` (Par. 1–7) | Paradoks fenomena -> 1 contoh tajam -> 4–6 gap -> teori utama -> RM | 1 cuplikan contoh pembuka | 4–6 studi inti + 1 buku teori utama | `900` |
| `B. Metode` | Rancangan, korpus, teknik pengumpulan & analisis | Spesifikasi korpus & kriteria kategori | 1–2 buku metode sesuai rumpun | `650` |
| `C.1. Deskripsi Korpus` | Profil data & verifikasi naskah/kebahasaan | Rekap distribusi / Tabel 1 | Kamus & gramatika (bila relevan) | `700` |
| `C.2. Analisis Teori Utama` | Pembuktian kategori 1..k sesuai teori tunggal | Data primer + terjemahan + analisis | Buku teori utama | `1.300` |
| `C.3. Pembahasan` | Ringkasan penemuan -> sintesis -> dialog studi lain | Tidak menyalin ulang rincian C.2 | 6–10 studi pembanding (termasuk studi luar gap) | `1.100` |
| `D. Kesimpulan` | Jawaban langsung RM + keterbatasan jujur + saran | 0 data/sitasi baru | `0` | `350` |

### 4.2. Catatan Kesinambungan (*Continuity Ledger*) — Diperbarui Setiap Selesai 1 Bagian

Setiap kali satu bab/subbab selesai ditulis atau direvisi, perbarui catatan ringkas 5 baris berikut (di chat atau berkas kerja `scratch/continuity_ledger.md`):
1. **Kemajuan Kata:** `[Bagian X: aktual N kata / jatah M kata (selisih ±k%) | Sisa jatah body: R kata]`.
2. **Glosa Sudah Didefinisikan:** daftar istilah teknis yang sudah diberi padanan pada penyebutan pertama (jangan definisikan ulang bertele-tele di bab berikutnya!).
3. **Angka & Kategori Kanonikal:** jumlah total korpus, jumlah unit per kategori, dan nilai statistik APA 7 agar Abstrak, Hasil, Pembahasan, dan Kesimpulan 100% identik.
4. **Sitasi Sudah Terpakai:** daftar `(Penulis, Tahun)` per bagian untuk menjaga distribusi sitasi merata (tidak menumpuk semua di Pendahuluan) dan mencegah sitasi baru muncul mendadak di Kesimpulan.
5. **Benang Merah Terbuka (*Open Threads*):** rumusan masalah atau janji analisis yang masih harus dijawab pada bab berikutnya.

---

## 5. Perintah Verifikasi Panjang & Kalibrasi Word COM

```bash
# Audit jatah kata per bagian (lingkup body A-D, target 5000, rentang jurnal 3000-8000)
python skills/arabic-academic-article-pipeline/references/docx-builder-and-word-audit.py wordcount "naskah.docx" --target 5000 --scope body --min 3000 --max 8000

# Kalibrasi silang dengan Microsoft Word COM (Windows: WordWords, WordPages, & nomor halaman tiap bab)
python skills/arabic-academic-article-pipeline/references/docx-builder-and-word-audit.py wordcount "naskah.docx" --target 5000 --scope all --word-com
```

**Kejujuran Pengukuran:** Hitungan Python membaca isi `<w:body>` (paragraf, tabel, dan `<w:sdt>` Mendeley) tanpa catatan kaki, *header*, *footer*, dan *text box*. Apabila jurnal memakai batas angka resmi Microsoft Word, selalu cocokkan dengan keluaran `--word-com` (`WordWords` & `WordWordsWithNotes`).
