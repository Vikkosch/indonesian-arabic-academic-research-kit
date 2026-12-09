# Preset Suara Akademik: [NAMA PENELITI] (Bahasa Indonesia)

*(Kerangka ini diadaptasi dengan lisensi MIT dari `humanizer-indonesia` oleh Pribadi Mumpuni Adhi untuk kebutuhan peneliti akademik Indonesia–Arab.)*

Salin berkas ini menjadi `voice-namaanda-id.md` di proyek Anda, lalu isi setiap bagian berdasarkan tulisan Anda sendiri. **Selama berkas ini masih memuat placeholder bertanda kurung siku seperti `[NAMA PENELITI]`, agen wajib memperlakukannya sebagai kerangka kosong dan tidak memakainya untuk menyunting.**

Aturan format bawaan: keluaran tidak memuat *em-dash* (`—`) maupun *en-dash* (`–`) di badan prosa Indonesia (en-dash hanya untuk rentang angka/halaman), kecuali peneliti secara eksplisit memakainya dan mencatatnya pada Bagian 2.

---

## 0. Korpus Tulisan Peneliti & Kontrol Negatif

Gunakan tulisan yang Anda susun sendiri tanpa bantuan AI (tulisan pra-2023 paling aman sebagai patokan).

| Tingkat | Dokumen | Tahun | Register / Bidang | Alasan Klasifikasi |
| :--- | :--- | :--- | :--- | :--- |
| **A. Patokan** | `[judul artikel/bab 1]` | `[tahun]` | `[akademik / jurnal]` | `[penulis tunggal, tanpa AI]` |
| **B. Pendukung** | `[judul makalah/catatan 2]` | `[tahun]` | `[ajar / semiformal]` | `[tulisan sendiri, catatan kuliah]` |
| **C. Perlu Dipastikan** | `[judul 3]` | `[tahun]` | `[register]` | `[sebagian disunting editor]` |
| **D. Tidak Dipakai** | `[judul 4]` | `[tahun]` | `[register]` | `[multi-penulis atau pernah dipoles AI]` |

### 0.1. Kontrol Negatif (Opsional, Sangat Disarankan)
Bandingkan 1 artikel penulis lain pada bidang dan tahun yang sama untuk memastikan angka metrik pada Bagian 1 benar-benar mencerminkan *suara pribadi Anda*, bukan sekadar konvensi disiplin ilmu.

### 0.2. Tag Tingkat Keyakinan Penanda (Bagian 2)
* **`[K]` Terkonfirmasi:** muncul konsisten di minimal 3 dokumen Tingkat A/B.
* **`[S]` Stabil:** muncul pada tulisan lama maupun tulisan terbaru.
* **`[T]` Tentatif:** baru terlihat pada 1 dokumen.
* **`[X]` Pudar:** pernah muncul di tulisan lama, tetapi tidak dipakai lagi (jangan ditiru).

---

## 1. Metrik Sasaran (Dikalibrasi dari Korpus Sendiri)

Jalankan perintah berikut pada setiap dokumen Tingkat A dan B, lalu salin hasilnya:
```bash
python skills/arabic-academic-article-pipeline/references/docx_prose_metrics.py "tulisan_anda.docx" --preset akademik
```

| Dokumen | Rerata Panjang Kalimat | Simpangan Baku (SD) | Kalimat >=28 Kata (%) | Konektor /100 Kata | Verba Ringan /100 Kata | Kepadatan Pemadat /1.000 Kata |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `[judul 1]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` |
| `[judul 2]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` | `[angka]` |

**Prinsip Emas Kalibrasi:** Tulisan asli Anda sendiri **wajib lulus**. Jika tulisan asli Anda berstatus `PERIKSA` pada ambang bawaan skrip, sesuaikan ambang presetnya, bukan memaksa mengubah kebiasaan wajar Anda.

---

## 2. Penanda Suara Peneliti

Tulis satu subbagian per kebiasaan beserta kutipan verbatim dari dokumen Tingkat A.

### 2.1. `[Nama kebiasaan, mis. pilihan kopula "adalah" vs "merupakan"]` `[K/S/T]`
`[Penjelasan singkat kebiasaan penulisan Anda.]`

> `[Kutipan kalimat asli dari dokumen Tingkat A.]`

### 2.2. `[Nama kebiasaan, mis. cara membuka paragraf & transisi antar-analisis]` `[K/S/T]`
`[Penjelasan singkat kebiasaan penulisan Anda.]`

> `[Kutipan kalimat asli dari dokumen Tingkat A.]`

### 2.3. `[Nama kebiasaan, mis. cara menyitir teori & menyajikan bukti teks Arab]` `[K/S/T]`
`[Penjelasan singkat kebiasaan penulisan Anda.]`

> `[Kutipan kalimat asli dari dokumen Tingkat A.]`

---

## 3. Yang Bukan Suara Ini (Pola Sisipan Model)

| Pola yang Absen dari Korpus Anda | Tindakan Saat Ditemukan di Draf |
| :--- | :--- |
| `[mis. "bukan sekadar X, melainkan Y"]` | `[Nyatakan isi secara positif]` |
| `[mis. "Konsekuensinya," di awal kalimat]` | `[Ganti "Karena itu," atau "Akibatnya,"]` |
| `[mis. pembuka penanda arah tanpa fakta]` | `[Gabungkan dengan fakta/angka pertama paragraf]` |

---

## 4. Contoh Penerapan (*Sebelum vs. Sesudah*)

* **Sebelum (keluaran AI):** `>[paragraf keluaran AI]`
* **Sesudah (dalam suara Anda):** `>[paragraf yang sama setelah disesuaikan]`

---

## 5. Catatan Kekurangan & Hipotesis yang Gugur
* **Register yang belum terwakili:** `[mis. baru punya artikel kualitatif, belum ada metode campuran]`
* **Hipotesis gaya yang sudah diuji dan gugur:** `[catat eksperimen suntingan yang ternyata merusak kelancaran agar tidak diulang]`
