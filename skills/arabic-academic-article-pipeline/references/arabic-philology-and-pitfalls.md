# Katalog Umum Jebakan Filologi, Gramatika Arab, Pemindaian Korpus, & Konsistensi Internal

Katalog ini disusun bagi peneliti, mahasiswa, dan penyunting umum bidang Bahasa dan Sastra Arab (BSA) serta linguistik Arab berdasarkan kitab tata bahasa standar `Ryding (2005)` dan `Wright & Caspari (1896)` serta temuan teknis pemrosesan korpus Arab di Python/OOXML.

---

## 1. Jebakan Transliterasi & Morfologi Arab (*Sarf*)

### 1.1. Pelafalan *Ta' Marbutah* pada Susunan *Idafah* Tunggal (`-at` vs. `-ah`)
* **Kaidah Otoritatif:** Menurut Ryding (2005, Bab 2 §3.4.3.2 hlm. 24 & Bab 8 §1.2.1.5 hlm. 212) serta Wright & Caspari (1896, Vol. 1 §2 hlm. 7), kata benda tunggal feminin berakhiran *ta' marbutah* (`ة`) pada posisi kata pertama susunan penyandaran (*mudaf*) **wajib dilafalkan dan ditransliterasikan dengan `-at`**, termasuk pada bentuk waqaf (*pause form*).
* **Contoh Benar:** `قَصِيدَةُ العَصْرِ` -> `Qasidat al-'Asr`; `مُعَلَّقَةُ الشَّاعِرِ` -> `Mu'allaqat al-Sya'ir`; `حِكْمَةُ القَوْلِ` -> `Hikmat al-Qawl`. *(Saat berdiri sendiri dalam terjemahan Indonesia, bentuk `-ah` lazim dipakai kembali.)*
* **Jebakan Penelaah/AI:** Pada penulisan non-diakritik tanpa makron, akhiran `-at` tunggal kerap salah dikira jamak *mu'annats salim* (`ـَات`).

### 1.2. *Ya' al-Mutakallim al-Maftuhah* (`ـِيَ` -> `-iya`)
* **Kaidah Otoritatif:** Wright & Caspari (1896, Vol. 1 §185 Rem. d hlm. 101 & §317 Rem. a hlm. 252) menegaskan bahwa pronomina posesif orang pertama tunggal memiliki varian klasik/puitis berharakat *fathah* di atas *ya'* (`ـِيَ`, kode `U+064A + U+064E`).
* **Aturan:** Jika teks sumber berharakat `كِتَابِيَ` (`kitabiya`) atau `بَيْتِيَ` (`baytiya`), **jangan ubah diam-diam** menjadi `kitabi`; berikan glosa 1 frasa pada penyebutan pertama agar pembaca tidak mengiranya adjektiva *nisbah* feminin (`ـِيَّة`).

### 1.3. Nomina Bersufiks Pronomina Posesif Berstatus DEFINIT (*Ma'rifah*)
* **Kaidah Otoritatif:** Ryding (2005, Bab 12 §2.1 hlm. 301–302) menyatakan bahwa nomina berimbuhan pronomina posesif (*damir muttasil*, mis. `كِتَابِي`, `بِقَوْلِهِ`, `دَارُنَا`) berstatus **definit (`ma'rifah`)**, bukan indefinit (`nakirah`). Pembandingan gramatikal yang sah adalah antara **definit bersufiks pronomina** (`بِقَوْلِي`) dan **definit berartikel `al-`** (`بِالقَوْلِ`), di mana bentuk ber-`al-` tidak dapat menjadi *mudaf* bagi nomina sesudahnya (Ryding 2005, hlm. 205).

### 1.4. Pembedaan Tegas **Klitik** (*Proclitic/Enclitic*) vs. **Imbuhan/Afiks** (*Sarf*)
Dalam penghitungan frekuensi kata korpus Arab, pembaca dan peneliti sering mencampuradukkan keduanya:
* **Klitik (*harf* satu huruf yang melekat ortografis tanpa mengubah kelas kata):** proklitik `وـ` (*wa-*), `فـ` (*fa-*), `بـ` (*bi-*), `لـ` (*li-*, termasuk peluluhan *alif* pada `لـ + الـ -> للـ`), dan `كـ` (*ka-*), serta enklitik pronomina (*damir muttasil*). Kata `وَالْمَاءُ` atau `لِلْمَاءِ` tetap merupakan leksem `المَاء` yang dilekati proklitik.
* **Imbuhan/Afiks (*sarf* derivasional yang membentuk kata/kelas baru):** mis. sufiks *nisbah* `ـِيَّة` (`الوطن` -> `الوطنية`, `الماء` -> `المائية`) atau pola derivasi *wazan*.
* **Transparansi Pelaporan:** Laporkan secara eksplisit batas penghitungan korpus, misalnya `bentuk bebas (total termasuk proklitik)` dan tegaskan apakah bentuk turunan *nisbah*/*jamak* dipisahkan atau digabungkan.

### 1.5. Profil Non-Diakritik dengan Koma Atas (`'`)
Pada profil default Non-Diakritik (Latin polos tanpa makron/underdot), **tanda koma atas biasa (`'`) tetap wajib dipertahankan** untuk membedakan fonem `'ayn` dan `hamzah` agar dua kata Arab berbeda tidak tertukar makna (contoh: `ba'di` vs `badi`, `ma'rifah`, `mu'aradhah`, `i'rab`).

---

## 2. Jebakan Sintaksis Arab (*Nahwu* & *I'rab*)

### 2.1. Pembuktian *Idafah Mahdah* vs. *Tasybih* & Langkah *I'rab* Eksplisit
* Ketiadaan partikel penyerupaan (`كَـ`/`مِثْل`) serta hilangnya `al-` dan *tanwin* pada kata pertama (mis. `فِي حَدِّ السَّيْفِ`) menunjukkan susunan penyandaran murni (*idafah mahdah*), bukan *tasybih*.
* Saat menguraikan *i'rab* di naskah, tulis **langkah pembuktiannya secara eksplisit** (verba/*fi'il*, objek/*maf'ul bih*, artikel `al-` penolak *mudaf*, serta `'a'id` pada *silah al-mawsul*) — jangan hanya menempel label gramatika jadi.

### 2.2. Konstruksi Klausa Relatif (`ma mawsulah` + `silah` + `'a'id`)
Pada klausa seperti `بِمَا العِلْمُ أَهْلُهُ`: `بِـ` (*harf jarr*) + `مَا` (*ism mawsul*, Ryding hlm. 325–327) diikuti *jumlah ismiyyah* `العِلْمُ` (*mubtada'*) + `أَهْلُ` (*khabar*) + `ـهُ` (*'a'id* pengikat ke `مَا`, Ryding hlm. 324–326). Mengabaikan `'a'id` menyebabkan kesalahan menentukan subjek/predikat klausa.

### 2.3. Pembuktian Subjek (*Fa'il*) & Keterangan Keadaan (*Hal Mansub*)
Jika verba aktif diikuti frasa preposisi yang nominanya berartikel `al-` (mis. `يَأْتِيكَ بِالخَبَرِ كِتَابِيَ خَالِداً`), nomina ber-`al-` (`الخَبَرِ`) tidak dapat menjadi *mudaf* bagi `كِتَابِيَ` (Ryding hlm. 205), sehingga `كِتَابِيَ` menduduki jabatan *fa'il* dan partisipel aktif indefinit `خَالِداً` berkedudukan sebagai *hal mansub* (Ryding hlm. 283).

### 2.4. Cek *Na't* (Sifat Lanjutan) Sebelum Menetapkan Batas Klausa Stilistika
Dalam analisis posisi repetisi/stilistika (seperti *epistrofa* akhir klausa vs *tautotes* dalam satu kalimat), periksa apakah kata setelah tanda koma Arab (`،`) sebenarnya masih merupakan ***na't* (sifat lanjutan)** atau *badal* dari nomina sebelumnya (contoh: `لمشاريع السدود، المبرمجة`). Jika kata terakhir masih merupakan *na't* dari frasa tersebut, klausa belum berakhir pada nomina sebelum koma sehingga tidak sah diklasifikasikan sebagai *epistrofa*!

---

## 3. Jebakan Leksikografi, Filologi Naskah, & Pemrosesan Digital Arab

### 3.1. Pemisahan Entri Kamus Tiap Kata vs. Pembacaan Komposisional Frasa
* Saat membedah frasa *idafah* atau gabungan dua kata (`A + B`), **verifikasi dan kutip entri kamus kata `A` dan kata `B` secara terpisah** dari kamus otoritatif (`Ibn Faris`, `Al-Firuzabadi`, `Lane`, `Al-Mu'jam al-Wasit`, `Wehr & Cowan`, `Munawwir`).
* **DILARANG KERAS** menggabungkan arti kamus `A` + arti kamus `B` lalu mengklaim hasil tafsiran gabungannya (atau parafrase puitis bebas) sebagai "definisi kamus klasik".

### 3.2. Bug Kritis Regex Koma Arab (`،` `U+060C`) pada Penghitung Korpus
* Rentang Unicode `[\u0600-\u06FF]` mencakup **huruf Arab sekaligus tanda baca Arab** (`،` `U+060C`, `؛` `U+061B`, `؟` `U+061F`, harakat `[\u064B-\u065F]`).
* **Dampak Bug:** Regex tokenisasi yang memakai `[\u0600-\u06FF]+` akan menyatukan kata dengan koma di belakangnya (mis. `الماء،` dianggap berbeda dari `الماء`), sehingga angka frekuensi korpus meleset!
* **Solusi Wajib:** Gunakan skrip [arabic_corpus_scanner.py](arabic_corpus_scanner.py) yang memisahkan tanda baca terlebih dahulu, membuang harakat/tatwil (`[\u064B-\u065F\u0670\u0640]`), dan hanya mencocokkan huruf Arab murni `[\u0621-\u064A]`.

### 3.3. *Reversed Arabic OCR*, *Presentation Forms*, & Kitab Multi-Jilid Parsial
* Banyak PDF kamus Arab klasik/modern (seperti *Al-Mu'jam al-Wasit* atau *Lisan al-'Arab*) menyimpan lapisan teks OCR dalam urutan **terbalik** (`دربملا` alih-alih `المبرد`) atau memakai *Arabic Presentation Forms* (`\uFB50-\uFEFF`, seperti pada *Lane's Lexicon*).
* Gunakan fitur pencarian multi-bentuk di [arabic_corpus_scanner.py](arabic_corpus_scanner.py) (mencari bentuk normal + bentuk terbalik `s[::-1]` + bentuk NFKC) lalu **selalu render halaman hasil ke PNG (`dpi=150`)** untuk verifikasi visual mata.
* Pastikan cakupan jilid fisik lokal (catat di `VL` & `N1`/`note` jika hanya memegang jilid tertentu; jangan mengutip entri dari jilid yang tidak dimiliki).

### 3.4. Orientasi Kolom Tabel Syair Arab & Koma LTR dalam Run Arab Inline
* Pada tabel syair 2 kolom RTL di `.docx`, indeks `cells[0]` pada `python-docx` sering menyimpan *'ajuz* (sisi kiri) dan `cells[1]` menyimpan *shadr* (sisi kanan). Verifikasi urutan sebelum merangkai `shadr .. 'ajuz`.
* Ketika menuliskan beberapa kata Arab inline dipisahkan koma Latin `, ` di dalam paragraf Indonesia (LTR), pisahkan `, ` ke dalam run LTR terpisah (`split_ltr_comma_inside_arabic_runs`) agar urutan kata tidak terbalik saat patah baris di Microsoft Word.

### 3.5. Varian Naskah Sumber, Aritmetika Paratekstual, & Konsistensi Klaim
1. **Larangan Koreksi Diam-Diam:** Pertahankan kutipan teks sumber secara **verbatim**; catat varian harakat/ejaan beserta dugaan bacaan gramatikalnya dalam kurung.
2. **Aritmetika Data Isi vs. Paratekstual (Judul):** Hitung terpisah jumlah bentuk kata dan peran sintaksis pada data isi vs. unsur paratekstual agar tidak terjadi selisih hitung.
3. **Konsistensi Klaim *Arudh* & *Qafiyah*:** Jangan mengklaim *bahr* (metrum) tertentu atau keseragaman *rawi* tanpa pemindaian penuh seluruh bait (`arabic_corpus_scanner.py rawi`), dan pastikan tidak ada kontradiksi antara Pembahasan dan Keterbatasan di Kesimpulan.
4. **Kejelasan Redaksi Sinkronis:** Saat memakai kamus klasik dan modern secara sejajar pada studi sinkronis, tegaskan bahwa rujukan kamus memetakan rentang makna ragam *fusha* yang tersedia secara sinkronis (hindari diksi diakronis seperti *"berubah dari zaman dahulu"*).
