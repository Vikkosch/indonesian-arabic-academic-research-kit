# Skema XML & Payload JSON Mendeley Cite v3

Dokumen rujukan ini merangkum anatomi lengkap Content Control (`<w:sdt>`) yang dihasilkan oleh **Mendeley Cite** (plugin modern berbasis Web/Office.js untuk Mendeley Reference Manager) di dalam berkas Microsoft Word (`.docx`).

---

## 1. Anatomi Lengkap `<w:sdt>` dalam `word/document.xml`

Setiap sitasi Mendeley Cite berada di dalam elemen `<w:p>` sebagai anak langsung paragraf (sejajar dengan `<w:r>`):

```xml
<w:sdt>
  <w:sdtPr>
    <w:rPr>
      <w:color w:val="000000"/>
    </w:rPr>
    <w:tag w:val="MENDELEY_CITATION_v3_eyJjaXRhdGlvbklEIjoi..."/>
    <w:id w:val="1444808006"/>
    <w:placeholder>
      <w:docPart w:val="DefaultPlaceholder_-1854013440"/>
    </w:placeholder>
  </w:sdtPr>
  <w:sdtContent>
    <w:r>
      <w:rPr>
        <w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman" w:cs="Times New Roman"/>
        <w:sz w:val="24"/>
        <w:szCs w:val="24"/>
      </w:rPr>
      <w:t>(Abd Elgadir et al., 2026; Aulawi &amp; Akmaliyah, 2025)</w:t>
    </w:r>
  </w:sdtContent>
</w:sdt>
```

### Catatan Penting Struktur XML
* **Prefix Tag Wajib:** Nilai atribut `<w:tag w:val="..."/>` selalu diawali string tepat `MENDELEY_CITATION_v3_` diikuti string **Base64 UTF-8** dari objek JSON terkompresi (tanpa spasi berlebih).
* **Spasi Berujung/Berpangkal:** Bila teks di dalam `<w:t>` berpotensi diawali atau diakhiri spasi, wajib beri atribut `xml:space="preserve"`, meskipun praktik paling bersih adalah menaruh spasi pemisah pada run `<w:r>` biasa di luar `<w:sdt>`.
* **Teks Murni di `<w:sdtContent>`:** Plugin Word yang belum terpasang tetap merender isi `<w:sdtContent>` seperti teks normal. Hanya saat add-in Mendeley Cite terbuka dan memindai document XML, tag `MENDELEY_CITATION_v3_...` diproses sebagai sitasi terkelola.

---

## 2. Struktur JSON di Balik `MENDELEY_CITATION_v3_<BASE64>`

### 2.1. Mode Parenthetical Standar `(Author, Year)` & Multi-Sitasi `(A, Year; B, Year)`

```json
{
  "citationID": "MENDELEY_CITATION_0c74fd3c-c10d-4ec6-9840-113f8089f3fb",
  "properties": {
    "noteIndex": 0
  },
  "isEdited": false,
  "manualOverride": {
    "isManuallyOverridden": false,
    "citeprocText": "(Abd Elgadir et al., 2026; Aulawi &#38; Akmaliyah, 2025)",
    "manualOverrideText": ""
  },
  "citationItems": [
    {
      "id": "0d255511-f139-35ad-b733-e3a5c673452c",
      "itemData": {
        "type": "article-journal",
        "id": "0d255511-f139-35ad-b733-e3a5c673452c",
        "title": "Semantic States, Relations, Types, and their Syntactic and Morphological Levels...",
        "author": [
          {"family": "Abd Elgadir", "given": "Ibrahim Babikir Elhag"}
        ],
        "container-title": "International Journal of Academic Research in Business and Social Sciences",
        "DOI": "10.6007/IJARBSS/v16-i6/21818",
        "issued": {"date-parts": [[2026]]},
        "volume": "16",
        "issue": "6",
        "page": "1200-1215"
      },
      "isTemporary": false,
      "suppress-author": false,
      "composite": false,
      "author-only": false
    }
  ]
}
```

> **Perhatikan Escaping `&` pada `citeprocText`:** Di dalam `manualOverride.citeprocText`, Mendeley sering meng-encode `&` sebagai `&#38;` (sesuai output citeproc-js), sedangkan di dalam `<w:t>` OOXML cukup di-escape oleh parser XML standar menjadi `&amp;` (yang dilakukan otomatis oleh `python-docx` / `lxml` ketika mengisi `t.text = "... & ..."`).

### 2.2. Mode Naratif / Composite (`Author (Year)`)

Digunakan ketika nama penulis menyatu ke dalam struktur kalimat aktif, misalnya `Ullmann (1962) menyatakan...` atau `Eswin & Susiawati (2026) mengulas...`:

```json
{
  "citationID": "MENDELEY_CITATION_592802c3-98d7-48e6-b90c-42ecde08ab35",
  "properties": {
    "noteIndex": 0,
    "mode": "composite"
  },
  "isEdited": false,
  "manualOverride": {
    "isManuallyOverridden": false,
    "citeprocText": "Eswin &#38; Susiawati (2026)",
    "manualOverrideText": ""
  },
  "citationItems": [
    {
      "id": "f987d9b8-2d45-34af-8aae-2a75566f5417",
      "itemData": { "...": "..." },
      "isTemporary": false,
      "suppress-author": false,
      "composite": true,
      "author-only": false
    }
  ]
}
```

### 2.3. Mode Suppress-Author (`Stephen Ullmann (1962)`) — Anti-Bug Wajib

Digunakan ketika penulis ingin menuliskan nama lengkap penulis (termasuk nama depan seperti `Stephen Ullmann`) atau istilah khusus di luar tag sitasi agar Mendeley hanya merender tahunnya:

* Teks paragraf biasa (`<w:r>`) sebelum SDT: `"Pada tahap inti semantik, teori Stephen Ullmann "`
* `properties`: `{"noteIndex": 0, "mode": "suppress-author"}`
* Di dalam `citationItems[0]`: `"suppress-author": true, "composite": false, "author-only": false`
* `manualOverride.citeprocText`: `"(1962)"`
* `<w:sdtContent>` `<w:t>`: `"(1962)"`

> **Contoh Kasus Bug Nyata vs. Perbaikan:**
> * **SALAH (Bug `suppress-author`):** Run teks sebelum `<w:sdt>` hanya berisi `"Pada tahap inti semantik, teori "` lalu diikuti `<w:sdt>` bertag `suppress-author: true` (`"(1962)"`). Saat dibuka atau di-*Refresh* di Word, kalimat rusak menjadi `"Pada tahap inti semantik, teori (1962)"` tanpa nama pengarang!
> * **BENAR:** Run teks tepat sebelum `<w:sdt>` wajib memuat nama pengarang `"Pada tahap inti semantik, teori Stephen Ullmann "`, diikuti `<w:sdt>` berisi `"(1962)"`, sehingga kalimat terbaca utuh `"Pada tahap inti semantik, teori Stephen Ullmann (1962)"`.

### 2.4. Mode Author-Only (`Sugiyono` tanpa tahun)

Digunakan ketika hanya nama penulis yang dirender oleh Mendeley Cite (misal saat tahun sudah disebut di tempat lain pada kalimat yang sama):

* `properties`: `{"noteIndex": 0, "mode": "author-only"}`
* Di dalam `citationItems[0]`: `"suppress-author": false, "composite": false, "author-only": true`
* `manualOverride.citeprocText`: `"Sugiyono"`

### 2.5. Blok Daftar Pustaka Otomatis (`MENDELEY_BIBLIOGRAPHY`) — Tingkat `<w:body>`

Ketika pengguna mengeklik **Insert Bibliography** di add-in Mendeley Cite Word, seluruh daftar pustaka diletakkan di dalam satu `<w:sdt>` tunggal yang berada **langsung di bawah `<w:body>`** (bukan di dalam `<w:p>`), dengan tag `<w:tag w:val="MENDELEY_BIBLIOGRAPHY"/>` tanpa payload Base64:

```xml
<w:body>
  <w:p>...<w:t>DAFTAR PUSTAKA</w:t>...</w:p>
  <w:sdt>
    <w:sdtPr>
      <w:tag w:val="MENDELEY_BIBLIOGRAPHY"/>
      <w:id w:val="123456789"/>
    </w:sdtPr>
    <w:sdtContent>
      <w:p>...<w:t>Abd Elgadir, I. B. E., et al. (2026)...</w:t>...</w:p>
      <w:p>...<w:t>Ullmann, S. (1962)...</w:t>...</w:p>
    </w:sdtContent>
  </w:sdt>
</w:body>
```

**Implikasi Teknis Kritis:**
1. `doc.paragraphs` di `python-docx` **TIDAK** mengembalikan paragraf `<w:p>` yang ada di dalam `<w:body>/<w:sdt>/<w:sdtContent>`. Skrip audit yang hanya memakai `doc.paragraphs` akan melaporkan jumlah entri Daftar Pustaka = `0`!
2. **Audit Polusi Cloud Mendeley:** Pada kasus riset nyata, hasil *Insert Bibliography* dari cloud Mendeley sempat memunculkan **11 entri metadata usang/keliru** (selisih volume, nomor isu, halaman, atau ejaan dari PDF fisik), **13 URL polusi** (`archive.org`, `search.mandumah.com`, `asjp.cerist.dz`, OJS kampus), serta **entri duplikat tak terpakai** (mis. `Altohami 2023a`/`2023b`). Seluruh entri di dalam `MENDELEY_BIBLIOGRAPHY` tetap wajib diaudit terhadap PDF fisik.

### 2.6. Perbaikan Penulis Lembaga (*Institutional Author*) pada `itemData`

Jika suatu entri lembaga diimpor salah dari `.ris`/PDF, Mendeley kerap memecahnya menjadi nama orang:

```json
"author": [
  {
    "family": "al-Lughah al-‘Arabiyyah",
    "given": "Majma‘",
    "parse-names": false,
    "dropping-particle": "",
    "non-dropping-particle": ""
  }
]
```

Akibatnya di naskah tercetak `(al-Lughah al-‘Arabiyyah, 2004)`. Perbaikan format CSL-JSON yang benar untuk lembaga adalah menggunakan kunci `"literal"`:

```json
"author": [
  {
    "literal": "Majma' al-Lughah al-'Arabiyyah"
  }
]
```

Bersamaan dengan itu, ubah `manualOverride.citeprocText` dan `<w:t>` menjadi `(Majma' al-Lughah al-'Arabiyyah, 2004)`.

### 2.7. Pengikatan Add-in Office.js (`word/webextensions/*`) untuk Adaptasi Lintas-Template
Selain `<w:sdt>` pada `word/document.xml` dan `customXml/`, dokumen yang terhubung aktif dengan add-in Mendeley Cite menyimpan konfigurasi panel add-in di tiga lokasi paket ZIP `.docx`:
1. `word/webextensions/taskpanes.xml`, `word/webextensions/webextension1.xml`, dan `word/webextensions/_rels/taskpanes.xml.rels`.
2. Entri `<Override PartName="/word/webextensions/..." .../>` di `[Content_Types].xml`.
3. Entri `<Relationship ... Target="word/webextensions/taskpanes.xml"/>` di `_rels/.rels`.

Saat naskah dipindahkan ke shell `.docx` template jurnal baru, ketiganya wajib ikut disalin (`injector-and-inspector.py migrate-webext` atau `ooxml_template_merger.py`) agar pengguna tetap dapat menekan *Change Citation Style* (mis. APA 7 <-> Chicago 17) di Mendeley Cite Word.

---

## 3. Jebakan `python-docx` (`p.text` vs. XML Traversal)

Secara desain, properti `p.text` di pustaka `python-docx` didefinisikan sebagai gabungan elemen `w:t` yang berada langsung di bawah `<w:r>` anak langsung `<w:p>`. Elemen `<w:sdt>` membungkus `<w:r>` dua tingkat lebih dalam (`<w:p>/<w:sdt>/<w:sdtContent>/<w:r>/<w:t>`), sehingga:

* `p.text` **TIDAK** menampilkan teks sitasi di dalam `<w:sdt>`.
* Apabila skrip audit memanggil `p.text` untuk mencari sitasi `(Ullmann, 1962)`, ia akan melaporkannya hilang (*false negative* / *uncited reference*) padahal di Microsoft Word sitasi tersebut tampil jelas!

**Solusi Wajib:**

```python
from docx.oxml.ns import qn

def full_paragraph_text(p):
    """Membaca seluruh teks paragraf termasuk run di dalam <w:sdt> Mendeley Cite."""
    return "".join(t.text or "" for t in p._p.iter(qn("w:t")))

def iter_bibliography_paragraphs(doc):
    """Membaca seluruh paragraf entri di dalam body-level MENDELEY_BIBLIOGRAPHY <w:sdt>."""
    entries = []
    for sdt in doc.element.body.findall(qn("w:sdt")):
        tag = sdt.find(f".//{qn('w:tag')}")
        if tag is not None and tag.get(qn("w:val")) == "MENDELEY_BIBLIOGRAPHY":
            content = sdt.find(qn("w:sdtContent"))
            if content is not None:
                for p in content.findall(qn("w:p")):
                    txt = "".join(t.text or "" for t in p.iter(qn("w:t"))).strip()
                    if txt:
                        entries.append(txt)
    return entries
```
