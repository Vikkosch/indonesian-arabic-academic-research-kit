---
name: ojs-sinta-journal-finder
description: >-
  Search, live-audit OJS portals, strictly verify SINTA 1-6 accreditation on
  sinta.kemdiktisaintek.go.id (by exact ISSN or strict full-title match, never
  substring guesswork), filter by APC/budget, language, scope, and publication
  schedule, detect dead/403/spam-injected portals, and draft editor inquiry
  messages. Use when the user wants to find verified Indonesian SINTA/OJS target
  journals to publish a manuscript.
---

# OJS & SINTA Live Journal Finder and Verifier

Skill ini memandu agen AI mencari, mengaudit *live* portal OJS, memverifikasi akreditasi SINTA secara empiris (bukan dari ingatan atau snippet pencarian web!), menyaring jurnal target sesuai anggaran (APC), bahasa, ruang lingkup, dan jadwal terbit, serta menyiapkan laporan ranking transparan beserta draf kontak editor.

---

## 1. Aturan Keras Anti-Halusinasi Peringkat SINTA

1. **DILARANG menebak peringkat SINTA dari ingatan atau teks `search_web` semata:** Portal pihak ketiga dan snippet pencarian kerap mencantumkan peringkat usang atau keliru (mis. jurnal SINTA 4 disebut SINTA 2, atau jurnal yang sudah naik ke SINTA 2/3 masih tercatat SINTA 5 di daftar lama).
2. **Wajib Verifikasi Langsung ke `sinta.kemdiktisaintek.go.id` dengan Pencocokan Ketat:**
   * Cocokkan kandidat melalui **ISSN eksak** (`P-ISSN` / `E-ISSN`) atau **kesamaan judul utuh `>= 0,88`** melalui [ojs_sinta_verifier.py](references/ojs_sinta_verifier.py).
   * **DILARANG** memakai pencocokan *substring* kata pertama (mencegah salah cocok seperti *Quality* [S5] tertukar ke *Gender Equality* [S2]).
3. **Wajib Sertakan URL Profil Resmi SINTA:** Setiap jurnal yang direkomendasikan **WAJIB** mencantumkan tautan langsung `https://sinta.kemdiktisaintek.go.id/journals/profile/{id}` karena banyak laman OJS jurnal tidak memasang lencana SINTA di *sidebar*-nya.
4. **Dilarang Mempromosikan Jurnal Mati/Terinjeksi Spam/Calo:** Tolak situs HTTP 403/404, terinjeksi spam judi/iklan, atau klaim publikasi instan tanpa *peer-review*.

---

## 2. Alur Kerja 5 Tahap

1. **Kunci Kriteria Pengguna:** Konfirmasikan target peringkat SINTA (mis. S4–S6 atau S2–S4), batas anggaran APC (mis. gratis `Rp0` atau `<= Rp100.000`), bahasa naskah (`Indonesia` / `Inggris` / `Arab`), target bulan terbit, dan rumpun bidang/fakultas.
2. **Kumpulkan Kandidat Awal:** Mulai dari daftar saran dosen/institusi (bila ada) ditambah pencarian portal SINTA/Garuda/OJS PTKIN, PTN, dan Balai Bahasa Kemendikdasmen.
3. **Audit Live OJS & Verifikasi SINTA Paralel:**
   ```bash
   # Audit satu jurnal OJS + verifikasi profil SINTA ketat
   python references/ojs_sinta_verifier.py audit-one --name "Nama Jurnal" --url "https://journal.contoh.ac.id/index.php/jurnal"

   # Audit batch dari berkas JSON daftar kandidat (paralel)
   python references/ojs_sinta_verifier.py audit-batch "kandidat_jurnal.json" --out "hasil_audit_ojs.json" --workers 8

   # Verifikasi langsung profil SINTA lewat ISSN eksak atau judul utuh
   python references/ojs_sinta_verifier.py verify-sinta --title "Nama Jurnal" --issn "2798-XXXX"
   ```
   Skrip otomatis menormalisasi base URL OJS, memeriksa `/`, `/about`, `/about/submissions`, `/about/contact`, `/issue/archive`, dan halaman biaya/APC dinamis, mendeteksi spam/HTTP 403, mengekstrak ISSN, email, nomor WhatsApp, tautan template, dan memulihkan domain OJS baru bila alamat lama sudah pindah.
4. **Pemeringkatan & Laporan 2 Tabel Transparan:**
   * **Tabel 1 — Jurnal Lolos Kriteria (Terurut Skor Kecocokan):** Nama Jurnal, Institusi, Peringkat SINTA + **URL Profil SINTA**, ISSN, Bahasa Diterima, APC Aktual (dengan bukti kutipan halaman biaya), Jadwal & Isu Terakhir, Tautan OJS + Template, serta Kontak Editor (Email/WA).
   * **Tabel 2 — Jurnal Gugur Kriteria (Transparan):** Cantumkan alasan faktual gugurnya setiap kandidat (APC melebihi anggaran, wajib bahasa Arab/Inggris, SINTA naik ke S2/S3, HTTP 403/mati, atau spam).
5. **Draf Pesan Konfirmasi Editor & Edukasi Publikasi:** Sediakan draf singkat pesan WA & surel profesional kepada pengelola jurnal (menanyakan ketersediaan slot terbitan terdekat, kepastian APC, dan kesesuaian ruang lingkup). Rujuk protokol & template di [sinta-ojs-verification-protocol.md](references/sinta-ojs-verification-protocol.md).
