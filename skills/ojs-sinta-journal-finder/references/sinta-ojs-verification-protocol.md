# Protokol Verifikasi Live OJS & SINTA, Edukasi Publikasi, & Template Laporan

Dokumen ini menjadi panduan operasional bagi skill `ojs-sinta-journal-finder` agar rekomendasi jurnal target publikasi 100% berbasis bukti *live* dan melindungi peneliti dari informasi palsu maupun calo publikasi.

---

## 1. Protokol Anti-Halusinasi Peringkat SINTA (3 Lapisan Bukti)

| Lapisan | Sumber Bukti | Aturan Penetapan |
| :--- | :--- | :--- |
| **Lapisan 1 (Utama — Penentu Sah)** | Laman resmi `https://sinta.kemdiktisaintek.go.id/journals/profile/{id}` yang dicocokkan lewat **ISSN eksak** (`P-ISSN`/`E-ISSN`) atau **judul utuh `sim >= 0,88`** | Satu-satunya sumber sah untuk menetapkan peringkat `S1`–`S6` dan masa berlaku akreditasi SK Arjuna |
| **Lapisan 2 (Bukti Operasional OJS)** | Laman *live* OJS (`/about`, `/about/submissions`, `/about/contact`, `/issue/archive`, halaman `Author Fees`) | Menentukan APC aktual, bahasa naskah yang diterima, batas kata/halaman, tautan template, email/WA editor, dan keaktifan isu terbaru |
| **Lapisan 3 (Peringatan & Penolakan)** | Snippet mesin pencari, blog pihak ketiga, atau daftar lama tanpa cek ulang | **DILARANG** dijadikan bukti peringkat SINTA; hanya boleh dipakai sebagai bibit nama/URL kandidat untuk diverifikasi ke Lapisan 1 & 2 |

> **Catatan Penting:** Banyak portal OJS kampus tidak menampilkan lencana SINTA di bilah samping (*sidebar*) meskipun terdaftar sah di SINTA. Oleh karena itu, **wajib sertakan tautan profil resmi SINTA** di sebelah peringkat setiap jurnal yang direkomendasikan.

---

## 2. Edukasi Singkat Standar Publikasi Ilmiah

1. **ISSN vs. ISBN:** Jurnal berkala menggunakan **ISSN** (`P-ISSN` cetak / `E-ISSN` elektronik, format `XXXX-XXXX`), bukan ISBN (khusus buku/monograf).
2. **Realitas *Peer-Review* & Anti-Calo:** Jurnal terakreditasi SINTA yang sehat menjalankan tahapan *desk evaluation -> blind peer-review -> revisi -> copyediting -> terbit* (umumnya 1–6 bulan). Waspadai pihak yang menjanjikan *"terbit hari ini / pasti LoA tanpa review"* karena berisiko melanggar etika publikasi dan membahayakan rekam jejak akademik.
3. **Deteksi Portal Bermasalah:** Periksa tanda situs terinjeksi spam judi/iklan, isu terakhir berhenti lebih dari 2 tahun, atau tautan unduh PDF rusak sebelum memilih jurnal.

---

## 3. Format Wajib Keluaran Laporan Rekomendasi

### 3.1. Tabel Jurnal Lolos Kriteria
| Peringkat | Nama Jurnal & Penerbit | Akreditasi & Profil SINTA | Bahasa & Batas Naskah | APC Aktual (Bukti Laman) | Jadwal & Isu Terbaru | Tautan OJS, Template, & Kontak |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `#1` | `[Nama Jurnal]` (`[Institusi]`) | `SINTA 4` ([Profil SINTA](https://sinta.kemdiktisaintek.go.id/journals/profile/00000)) | ID / EN / AR (`3.000–6.000` kata) | `Rp0` (*Author Fees*: gratis) | Juni & Des (`Vol. X No. 1, 2026`) | OJS, Template, Email/WA |

### 3.2. Tabel Audit Transparan Jurnal Gugur Kriteria
| Nama Jurnal | Sumber Daftar | Status Live | Alasan Gugur Faktual |
| :--- | :--- | :--- | :--- |
| `[Jurnal A]` | Daftar dosen | `HTTP 200` | APC `Rp500.000` melebihi batas anggaran `Rp100.000` |
| `[Jurnal B]` | Pencarian daring | `HTTP 200` | Wajib berbahasa Arab/Inggris penuh (tidak menerima Bahasa Indonesia) |
| `[Jurnal C]` | Daftar dosen | `HTTP 403` / Spam | Portal tidak dapat diakses / terdeteksi injeksi spam |

### 3.3. Template Pesan Konfirmasi Editor (WhatsApp / Surel)

```text
Assalamu'alaikum warahmatullahi wabarakatuh / Salam hormat,
Yth. Tim Redaksi [Nama Jurnal],

Perkenalkan, saya [Nama Penulis] dari [Institusi]. Saya bermaksud mengajukan naskah artikel penelitian berjudul "[Judul Singkat Naskah]" yang ditulis dalam Bahasa Indonesia dengan fokus pada [fokus/objek singkat].

Mohon izin mengonfirmasi tiga hal sebelum saya melakukan submisi melalui OJS:
1. Apakah topik dan bahasa naskah tersebut sesuai dengan Focus & Scope [Nama Jurnal]?
2. Apakah masih tersedia slot pertimbangan review untuk terbitan terdekat ([Bulan/Tahun])?
3. Mohon konfirmasi kebijakan biaya publikasi (APC) yang berlaku saat ini.

Terima kasih banyak atas waktu dan arahan Bapak/Ibu Redaksi.
Hormat saya,
[Nama Penulis]
[Afiliasi] | [Surel]
```
