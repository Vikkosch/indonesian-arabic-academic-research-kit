# Contoh Referensi Terverifikasi: `.ris` dan `.bib` Berdampingan

Seluruh contoh umum di bawah ini bebas polusi URL jurnal, mempertahankan lampiran berkas fisik `L1` / `file` (menggunakan jalur contoh netral), dan menerapkan teknik penyesuaian untuk penulis jamak, penulis mononim, penulis lembaga, kitab klasik bertahqiq, serta sumber web primer.

---

## 1. Artikel Jurnal Ber-DOI (Penulis Jamak)

### `.ris`
```ris
TY  - JOUR
ID  - Eswin2026
TI  - The Relationship Between Lexical and Contextual Meaning in Arabic Texts: An Applied Semantic Study
AU  - Eswin, Kembang Ari
AU  - Susiawati, Iis
PY  - 2026
JO  - INCARE: International Journal of Educational Resources
VL  - 6
IS  - 5
SP  - 647
EP  - 661
DO  - 10.59689/incare.v6i5.1318
L1  - D:\research-project\references\2026 - Eswin & Susiawati - Lexical and Contextual Meaning in Arabic Texts.pdf
ER  -
```

### `.bib`
```bibtex
@article{Eswin2026,
  author = {Eswin, Kembang Ari and Susiawati, Iis},
  title = {The Relationship Between Lexical and Contextual Meaning in Arabic Texts: An Applied Semantic Study},
  journal = {INCARE: International Journal of Educational Resources},
  year = {2026},
  volume = {6},
  number = {5},
  pages = {647-661},
  doi = {10.59689/incare.v6i5.1318},
  file = {D:/research-project/references/2026 - Eswin & Susiawati - Lexical and Contextual Meaning in Arabic Texts.pdf},
}
```

---

## 2. Buku Penulis Mononim Indonesia (Tanpa Inisial Ganda)

### `.ris`
```ris
TY  - BOOK
ID  - Sugiyono2013
TI  - Metode Penelitian Kuantitatif, Kualitatif, dan R&D
AU  - Sugiyono,
PY  - 2013
PB  - Alfabeta
CY  - Bandung
L1  - D:\research-project\references\2013 - Sugiyono - Metode Penelitian Kuantitatif Kualitatif dan R&D.pdf
ER  -
```

### `.bib`
```bibtex
@book{Sugiyono2013,
  author = {{Sugiyono}},
  title = {Metode Penelitian Kuantitatif, Kualitatif, dan R\&D},
  edition = {Cet. 19},
  publisher = {Alfabeta},
  address = {Bandung},
  year = {2013},
  note = {Pastikan field edition maksimal 20 karakter agar tidak ditolak diam-diam oleh Mendeley.},
  file = {D:/research-project/references/2013 - Sugiyono - Metode Penelitian Kuantitatif Kualitatif dan R&D.pdf},
}
```
*(Catatan: jika targetnya murni Mendeley Reference Manager dan bukan LaTeX compiler, tulis `R&D` tanpa backslash `\&`; untuk BibTeX + LaTeX, tulis `R\&D`).*

---

## 3. Buku / Kamus oleh Lembaga / Institusi (`{{...}}`)

### `.ris`
```ris
TY  - BOOK
ID  - MajmaAlLughah2004
TI  - Al-Mu'jam al-Wasit
AU  - Majma' al-Lughah al-'Arabiyyah,
PY  - 2004
PB  - Maktabat al-Syuruq al-Dawliyyah
CY  - Kairo
SN  - 978-977-09-1108-2
N1  - Penulis adalah lembaga resmi (Institution/Organization), bukan nama perorangan.
L1  - D:\research-project\references\2004 - Majma al-Lughah al-Arabiyyah - Al-Mujam al-Wasit.pdf
ER  -
```

### `.bib`
```bibtex
@book{MajmaAlLughah2004,
  author = {{Majma' al-Lughah al-'Arabiyyah}},
  title = {{Al-Mu'jam al-Wasit}},
  publisher = {Maktabat al-Syuruq al-Dawliyyah},
  address = {Kairo},
  year = {2004},
  isbn = {978-977-09-1108-2},
  note = {Penulis berstatus lembaga resmi; pastikan tipe author di Mendeley adalah Institution.},
  file = {D:/research-project/references/2004 - Majma al-Lughah al-Arabiyyah - Al-Mujam al-Wasit.pdf},
}
```

---

## 4. Kitab Klasik Ber-Tahqiq / Jilid Parsial

### `.ris`
```ris
TY  - BOOK
ID  - IbnFaris1979
TI  - Mu'jam Maqayis al-Lughah
AU  - Ibn Faris, Ahmad
ED  - Harun, 'Abd al-Salam Muhammad
PY  - 1979
PB  - Dar al-Fikr
CY  - Beirut
L1  - D:\research-project\references\1979 - Ibn Faris - Mujam Maqayis al-Lughah (Tahqiq Harun).pdf
ER  -
```

### `.bib`
```bibtex
@book{IbnFaris1979,
  author = {Ibn Faris, Ahmad},
  editor = {Harun, 'Abd al-Salam Muhammad},
  title = {{Mu'jam Maqayis al-Lughah}},
  publisher = {Dar al-Fikr},
  address = {Beirut},
  year = {1979},
  file = {D:/research-project/references/1979 - Ibn Faris - Mujam Maqayis al-Lughah (Tahqiq Harun).pdf},
}
```
*(Catatan pengecualian diakritik: apabila berkas PDF sumber asli yang dipegang benar-benar bertuliskan diakritik eksplisit pada judul/nama penulisnya, ejaan diakritik dari PDF tersebut diperbolehkan pada `.ris`/`.bib`/Mendeley; jika ragu atau tidak konsisten, gunakan bentuk Non-Diakritik seperti contoh di atas).*

---

## 5. Sumber Primer Daring Non-Jurnal (Pengecualian Sah untuk URL)

### `.ris`
```ris
TY  - ELEC
ID  - TarafahDiwanWeb
TI  - Mu'allaqat Tarafah ibn al-'Abd [Teks puisi daring]
AU  - Ibn al-'Abd, Tarafah
PY  - 2025
PB  - Al-Diwan
UR  - https://www.aldiwan.net/poem-example.html
N1  - Sumber teks puisi daring publik; ganti URL dengan tautan aktual yang diakses.
ER  -
```

### `.bib`
```bibtex
@misc{TarafahDiwanWeb,
  author = {Ibn al-'Abd, Tarafah},
  title = {{Mu'allaqat Tarafah ibn al-'Abd}},
  howpublished = {Al-Diwan},
  year = {2025},
  url = {https://www.aldiwan.net/poem-example.html},
  note = {Teks puisi daring publik; ganti URL dengan tautan aktual yang diakses.},
}
```
