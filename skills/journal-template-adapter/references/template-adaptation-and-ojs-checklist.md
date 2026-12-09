# Checklist Forensik Adaptasi Template Jurnal & Audit Pra-Submisi OJS

Dokumen ini menjadi pegangan operasional skill `journal-template-adapter` untuk mencegah cacat tipografi tersembunyi, konflik aturan web vs. template lama, terputusnya add-in Mendeley Cite, serta typo pada form submisi OJS.

---

## 1. Matriks Resolusi Konflik Web OJS vs. Template `.docx` Lama

| Sumber Konflik yang Sering Muncul | Cara Memverifikasi Secara Empiris | Keputusan Baku |
| :--- | :--- | :--- |
| **Gaya Sitasi:** Template `.docx` lama menyebut *Chicago Footnote*, sedangkan *Author Guidelines* web menyebut *APA 7 In-Text* | Audit 2–3 PDF artikel edisi paling baru (`journal_template_inspector.py inspect-pdfs`) | **Ikuti praktik edisi paling baru + *Author Guidelines* web** (laporkan bukti rasio PDF kepada penulis) |
| **Font Arab pada Template Non-Arab (`Bell MT`, `Cambria`, `Garamond`)** | Cek distribusi font karakter Arab pada PDF edisi terbaru berbahasa Indonesia vs berbahasa Arab penuh | Gunakan font fallback yang terbukti dipakai edisi terbaru (umumnya `Times New Roman 12 pt` untuk kutipan Arab pada artikel ID/EN, atau `Sakkal Majalla 16 pt` untuk artikel AR penuh) |
| **Format Afiliasi Penulis:** Prodi + Fakultas + Universitas + Negara vs ringkas `Institusi, Kota` | Cocokkan langsung baris afiliasi 2–3 artikel terbitan terbaru jurnal tersebut | Terapkan persis format afiliasi artikel terbitan terbaru |
| **Hierarki Subjudul Bab C saat "Tanpa Penomoran"** | Cek gaya visual Heading 2 vs Heading 3 pada artikel terbitan terbaru | Bedakan tegas secara visual: Tingkat-2 **Bold** tegak (`12 pt`), Tingkat-3 **Bold Italic** (`12 pt`) |
| **Batas Judul, Abstrak, Kesimpulan, & Total Halaman** | Bandingkan angka pedoman web vs batas halaman template (`Word COM` `ComputeStatistics(2)` + `Information(3)`) | Patuhi batas tersulit (mis. judul `<= 12` kata, abstrak bilingual `100–150` kata muat utuh di Halaman 1, Kesimpulan `<= 2` paragraf) |

---

## 2. Daftar Periksa 14 Titik Pasca-Rakit `.docx` Template & PDF Ekspor

1. [ ] Ukuran kertas & margin cocok 100% dengan shell template (mis. JIS B5 `18,2 x 25,7 cm` atau A4 `21,0 x 29,7 cm`).
2. [ ] `strict_font_gate.py` mengembalikan **`0` pelanggaran** pada `w:sz`, `w:szCs`, `rFonts`, dan `<w:pPr><w:rPr>` (*paragraph mark*).
3. [ ] Tidak ada font residu asing (mis. `Bookman Old Style`, `Calibri`, atau `Times New Roman` pada teks Latin di template `Bell MT`).
4. [ ] Audit lintas-zona (`journal_template_inspector.py inspect-docx`): P-ISSN, E-ISSN, Tahun, dan DOI konsisten antara Header hlm. 1, kotak lisensi CC-BY, dan Footer ganjil/genap (`0` residu ISSN jurnal lain, `0` `//` ganda DOI, serta nomor halaman memakai field `PAGE` bukan huruf statis `x`).
5. [ ] BiDi inline Arab (`ooxml_template_merger.py fix-layout`): tanda kurung `()`, `[]`, kutip `"`, dan koma LTR sudah di luar run `<w:rtl/>`, LRM (`U+200E`) terpasang di batas Arab–tanda baca LTR, dan `0` spasi sebelum koma Arab (` ،`).
6. [ ] Daftar Pustaka rata kiri (`left`, bukan `justify` yang meregangkan spasi di atas URL DOI), entri beraksara Arab ber-`<w:rtl/>` + font `<w:cs>` non-miring, entri terakhir utuh (tidak terpotong), dan paritas 2-arah 100% dengan sitasi in-text.
7. [ ] Anti-orphan & anti-split: Heading, pasangan `Bait/Data -> Arab -> Terjemahan:`, dan tabel Bagan 1-kolom memiliki `<w:keepNext/>` & `<w:cantSplit/>`.
8. [ ] Tahun pada `word/header*.xml` & `word/footer*.xml` sudah diperbarui ke tahun/edisi berjalan (termasuk run tahun terpecah lintas `<w:r>`).
9. [ ] Seluruh `<w:sdt>` sitasi Mendeley Cite v3, `MENDELEY_BIBLIOGRAPHY`, `customXml/`, dan **`word/webextensions/*`** utuh 100%.
10. [ ] Metadata luar (`python-docx`, `docProps/custom.xml`, karakter sampah `U+200B`/`U+2060`/`U+FEFF`) bersih melalui `clean-meta` sambil mempertahankan LRM `U+200E`.
11. [ ] **Gerbang Visual PDF Semua Halaman (`pdf_visual_layout_gate.py`):** `0` halaman kosong penuh, `0` footer/header terpotong (`E-` / separuh glif), `0` aksara Arab pecah per huruf/bertabrakan, serta tinjau peringatan halaman *widow* / heading yatim.
12. [ ] Pratinjau PNG Halaman 1 memastikan judul, afiliasi, dan kotak abstrak bilingual muat rapi tanpa terpotong janggal.
13. [ ] Peta halaman per bab Word COM (`SecPage[...]`) sesuai syarat proporsi jurnal (dan Kesimpulan `0` sitasi/rujukan bentuk apa pun).
14. [ ] Alamat surel korespondensi dan nama penulis sudah diverifikasi huruf demi huruf tanpa typo.

---

## 3. Checklist Audit Form Submisi OJS (4 Layar Utama)

| Layar OJS | Yang Wajib Diperiksa Agen AI & Penulis |
| :--- | :--- |
| **1. Upload Files** | Pastikan hanya mengunggah **1 berkas utama** hasil adaptasi final sebagai `Article Text` (jangan mengunggah draf induk A4 atau file lampiran mentah ganda kecuali diminta redaksi). Jika jurnal *double-blind*, gunakan keluaran `clean-meta --anonymous` dan pastikan identitas penulis di halaman 1 juga dianonimkan. |
| **2. Enter Metadata** | Cocokkan **Title**, **Abstract** (bahasa utama & kedua bila bilingual), **Keywords** (dipisah per tag sesuai OJS, tanpa typo ejaan), **List of Contributors** (nama, afiliasi sesuai format jurnal, ORCID bila ada, surel korespondensi), serta **References** (bila OJS menyediakan kotak tempel Daftar Pustaka terpisah). |
| **3. For the Editors (*Comments for the Editor*)** | Tulis 3–4 kalimat padat, sopan, bebas *fluff*: (1) kesesuaian naskah dengan *Focus & Scope* jurnal, (2) ringkasan kontribusi/kebaruan 1 kalimat, (3) konfirmasi kepatuhan template & gaya sitasi + naskah belum pernah diterbitkan/sedang dinilai di tempat lain, dan (4) kesiapan mengikuti proses *peer-review*. |
| **4. Review and Submit** | Sebelum penulis menekan tombol *Finish Submission*, pindai seluruh ringkasan layar *Review and Submit* untuk menangkap typo ejaan pada Judul, Keywords, Abstrak, dan *Comments for the Editor*. |
