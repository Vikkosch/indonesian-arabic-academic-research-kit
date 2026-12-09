"""
manuscript_sections.py - Pembaca struktur bagian naskah .docx (dipakai bersama oleh
docx-builder-and-word-audit.py dan id_prose_metrics.py).

Fungsi utama:
  * iter_blocks(doc)        : menelusuri isi body sesuai urutan dokumen (paragraf, tabel,
                              dan <w:sdt> tingkat body seperti MENDELEY_BIBLIOGRAPHY).
  * split_sections(doc)     : memetakan setiap blok ke bagian kanonik artikel
                              (judul, abstrak, kata_kunci, pendahuluan, metode,
                              hasil_pembahasan, kesimpulan, daftar_pustaka, lampiran).
  * count_words(text)       : menghitung kata berbasis spasi (mendekati cara Word menghitung)
                              beserta jumlah token beraksara Arab.
  * split_sentences(text)   : pemecah kalimat yang melindungi singkatan akademik
                              (dkk., et al., hlm., vol., no., pp., mis., inisial nama) dan
                              angka desimal.

Batasan jujur:
  * Teks catatan kaki, kotak teks (text box), header, dan footer TIDAK ikut dihitung.
  * Deteksi heading bersifat heuristik: memakai gaya Heading Word, atau paragraf pendek
    yang diawali kata kunci bagian (PENDAHULUAN, METODE, HASIL, dst.). Bila template jurnal
    memakai nama bagian lain, tambahkan polanya lewat berkas konfigurasi audit
    ("section_aliases").
"""

import re
from docx.oxml.ns import qn

ARABIC_CHAR_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")

# Urutan kanonik bagian artikel.
SECTION_ORDER = [
    "judul",
    "abstrak",
    "kata_kunci",
    "pendahuluan",
    "metode",
    "hasil_pembahasan",
    "kesimpulan",
    "daftar_pustaka",
    "lampiran",
]

BODY_SECTIONS = ["pendahuluan", "metode", "hasil_pembahasan", "kesimpulan"]

SECTION_LABELS = {
    "judul": "Judul & Identitas",
    "abstrak": "Abstrak",
    "kata_kunci": "Kata Kunci",
    "pendahuluan": "A. Pendahuluan",
    "metode": "B. Metode Penelitian",
    "hasil_pembahasan": "C. Hasil dan Pembahasan",
    "kesimpulan": "D. Kesimpulan",
    "daftar_pustaka": "Daftar Pustaka",
    "lampiran": "Lampiran",
}

# Pola heading bawaan (Indonesia + Inggris). Diuji pada teks heading tanpa awalan "A." / "1.".
DEFAULT_SECTION_PATTERNS = {
    "abstrak": [r"abstrak", r"abstract"],
    "kata_kunci": [r"kata[\s-]*kunci", r"keywords?"],
    "pendahuluan": [r"pendahuluan", r"latar belakang", r"introduction"],
    "metode": [r"metode", r"metodologi", r"methods?", r"methodology", r"research method"],
    "hasil_pembahasan": [r"hasil", r"results?", r"temuan", r"findings", r"discussion", r"pembahasan"],
    "kesimpulan": [r"kesimpulan", r"simpulan", r"penutup", r"conclusions?", r"closing"],
    "daftar_pustaka": [r"daftar pustaka", r"daftar rujukan", r"referensi", r"references",
                       r"bibliography", r"pustaka acuan"],
    "lampiran": [r"lampiran", r"appendix", r"appendices"],
}

PREFIX_RE = re.compile(r"^\s*(?:[A-Z]\.|[IVX]+\.|\d+(?:\.\d+)*\.?)\s+")


def full_text(el):
    """Membaca teks utuh termasuk teks di dalam <w:sdt> Mendeley Cite."""
    return "".join(t.text or "" for t in el.iter(qn("w:t")))


def _para_style_name(doc, p_el):
    """Mengambil nama gaya paragraf (mis. 'Heading 1') dari elemen <w:p>."""
    ppr = p_el.find(qn("w:pPr"))
    if ppr is None:
        return ""
    ps = ppr.find(qn("w:pStyle"))
    if ps is None:
        return ""
    sid = ps.get(qn("w:val")) or ""
    try:
        for st in doc.styles:
            if getattr(st, "style_id", None) == sid:
                return st.name or sid
    except Exception:
        pass
    return sid


def _para_is_bold(p_el):
    """True bila seluruh run bertek pada paragraf bercetak tebal."""
    runs = [r for r in p_el.iter(qn("w:r")) if "".join(t.text or "" for t in r.iter(qn("w:t"))).strip()]
    if not runs:
        return False
    for r in runs:
        rpr = r.find(qn("w:rPr"))
        b = rpr.find(qn("w:b")) if rpr is not None else None
        if b is None or (b.get(qn("w:val")) in ("0", "false")):
            return False
    return True


def iter_blocks(doc):
    """
    Menelusuri body sesuai urutan dokumen. Menghasilkan dict:
      {"kind": "p"|"table", "text": str, "style": str, "bold": bool, "el": elemen lxml}
    Paragraf di dalam <w:sdt> tingkat body (mis. MENDELEY_BIBLIOGRAPHY) ikut dibaca.
    """
    body = doc.element.body

    def _walk(container):
        for child in container:
            if child.tag == qn("w:p"):
                yield {
                    "kind": "p",
                    "text": full_text(child),
                    "style": _para_style_name(doc, child),
                    "bold": _para_is_bold(child),
                    "el": child,
                }
            elif child.tag == qn("w:tbl"):
                cells = []
                for tc in child.iter(qn("w:tc")):
                    cells.append(full_text(tc))
                yield {"kind": "table", "text": " ".join(cells), "style": "", "bold": False, "el": child}
            elif child.tag == qn("w:sdt"):
                content = child.find(qn("w:sdtContent"))
                if content is not None:
                    yield from _walk(content)

    yield from _walk(body)


def compile_patterns(extra_aliases=None):
    """Menggabungkan pola heading bawaan dengan alias tambahan dari konfigurasi."""
    pats = {k: list(v) for k, v in DEFAULT_SECTION_PATTERNS.items()}
    for key, alias_list in (extra_aliases or {}).items():
        if key in pats:
            pats[key].extend(re.escape(a) for a in alias_list if a)
    return {k: re.compile(r"^(?:" + "|".join(v) + r")\b", re.I) for k, v in pats.items()}


def detect_heading(block, patterns, current_section):
    """
    Mengembalikan kunci bagian bila blok adalah heading bagian utama; None bila bukan.
    Heading utama dikenali bila teksnya cocok dengan pola bagian DAN salah satu syarat
    berikut terpenuhi: gaya Heading 1/Title, seluruh huruf kapital, berawalan "A." / "IV.",
    atau tebal dengan maksimal 4 kata. Heading 2 ke bawah selalu dianggap subbab.
    Bagian hanya bergerak maju sesuai SECTION_ORDER.
    """
    if block["kind"] != "p":
        return None
    raw = block["text"].strip()
    if not raw or len(raw) > 60:
        # Paragraf "Kata kunci: a, b, c" bisa panjang; tangani terpisah.
        if re.match(r"^\s*(kata[\s-]*kunci|keywords?)\s*:", raw, re.I):
            return "kata_kunci"
        if re.match(r"^\s*(abstrak|abstract)\s*:", raw, re.I):
            return "abstrak"
        return None
    if re.match(r"^\s*(kata[\s-]*kunci|keywords?)\s*:", raw, re.I):
        return "kata_kunci"
    style = (block["style"] or "").lower()
    m_level = re.search(r"(?:heading|judul)\s*(\d)", style)
    level = int(m_level.group(1)) if m_level else None
    if level is not None and level >= 2:
        # Heading 2 ke bawah adalah subbab, bukan bagian utama artikel.
        return None
    letters = re.sub(r"[^A-Za-z]", "", raw)
    is_caps = bool(letters) and letters.isupper()
    has_main_prefix = bool(re.match(r"^\s*(?:[A-Z]|[IVX]+)\.\s+", raw))
    text = PREFIX_RE.sub("", raw).strip().rstrip(":").strip()
    short_bold = block["bold"] and len(text.split()) <= 4
    if not (level == 1 or style == "title" or is_caps or has_main_prefix or short_bold):
        return None
    for key, rx in patterns.items():
        if rx.search(text):
            # Bagian hanya bergerak maju; subbab "Hasil"/"Pembahasan" di dalam C,
            # atau kata serupa di bagian akhir, tidak membuka ulang bagian sebelumnya.
            if SECTION_ORDER.index(key) <= SECTION_ORDER.index(current_section):
                return None
            return key
    return None


def split_sections(doc, extra_aliases=None):
    """
    Memetakan seluruh blok ke bagian kanonik. Mengembalikan:
      sections : dict kunci -> list blok isi (heading bagian tidak ikut dihitung)
      headings : list (kunci, teks heading)
    Blok sebelum heading pertama dianggap 'judul' (judul artikel + identitas penulis).
    """
    patterns = compile_patterns(extra_aliases)
    sections = {k: [] for k in SECTION_ORDER}
    headings = []
    current = "judul"
    for block in iter_blocks(doc):
        key = detect_heading(block, patterns, current)
        if key:
            current = key
            headings.append((key, block["text"].strip()))
            # Paragraf "Kata kunci: a, b, c" / "Abstrak: ..." membawa isi di baris yang sama.
            raw = block["text"].strip()
            m = re.match(r"^\s*(kata[\s-]*kunci|keywords?|abstrak|abstract)\s*:\s*(.+)$", raw, re.I)
            if m and m.group(2).strip():
                sections[key].append(dict(block, text=m.group(2).strip()))
            continue
        if block["text"].strip():
            sections[current].append(block)
    return sections, headings


def count_words(text):
    """Menghitung kata berbasis spasi dan token beraksara Arab."""
    tokens = [t for t in text.split() if re.search(r"\w", t)]
    arabic = [t for t in tokens if ARABIC_CHAR_RE.search(t)]
    return len(tokens), len(arabic)


ABBREV_RE = re.compile(
    r"\b(dkk|dll|dsb|dst|hlm|h|vol|Vol|no|No|pp|mis|cf|bdk|ed|eds|terj|cet|jil|juz|"
    r"Gambar|Tabel|Pers|Prof|Dr|Drs|Hj|H|M|S|et al|al|i\.e|e\.g|vs|ca)\."
)
INITIAL_RE = re.compile(r"\b([A-Z])\.(?=\s*[A-Z])")


def split_sentences(text):
    """Memecah teks menjadi kalimat dengan melindungi singkatan, inisial, dan desimal."""
    body = re.sub(r"\s+", " ", text).strip()
    if not body:
        return []
    body = ABBREV_RE.sub(lambda m: m.group(0)[:-1] + "<DOT>", body)
    body = INITIAL_RE.sub(r"\1<DOT>", body)
    body = re.sub(r"(\d)[.,](\d)", lambda m: m.group(1) + ("<DEC>" if "." in m.group(0) else "<COM>") + m.group(2), body)
    out = []
    for k in re.split(r"(?<=[.!?\u061F])[\"\u201d']?\s+", body):
        k = k.replace("<DOT>", ".").replace("<DEC>", ".").replace("<COM>", ",").strip()
        if k:
            out.append(k)
    return out


def is_arabic_dominant(text, threshold=0.5):
    """True bila lebih dari separuh token paragraf beraksara Arab (kutipan verbatim)."""
    total, arabic = count_words(text)
    return total > 0 and arabic / total > threshold
