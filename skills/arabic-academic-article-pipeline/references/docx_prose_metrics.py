#!/usr/bin/env python3
"""
docx_prose_metrics.py - Pengukur metrik gaya prosa akademik Bahasa Indonesia (XML-aware untuk .docx, .md, .txt).

Atribusi Lisensi (MIT):
  Logika metrik gaya Bahasa Indonesia (9 metrik berambang, detektor triplet, deret sejajar,
  kalimat pendek lepas, penyangkalan antisipatif, kepadatan kata pemadat, serta 11 kaidah KBBI/EYD V)
  diadaptasi secara etis dari `humanizer-indonesia/scripts/metrik.py`
  Copyright (c) 2026 Pribadi Mumpuni Adhi (MIT License).
  Lihat THIRD_PARTY_NOTICES.md pada root repositori.

Perluasan Khusus Plugin Akademik Indonesia-Arab:
  * XML-aware untuk .docx: memotong sebelum DAFTAR PUSTAKA / MENDELEY_BIBLIOGRAPHY,
    melewati halaman judul/identitas, tabel, serta paragraf dominan Arab RTL.
  * Memasking sitasi di dalam <w:sdt> Mendeley Cite v3 saat menghitung panjang kalimat
    agar sitasi parentetik panjang tidak menggelembungkan rerata/SD kalimat.
  * Menambahkan diagnostik khas artikel ilmiah Indonesia-Arab:
    et al. di prosa non-sitasi, pertanyaan retoris pembuka Pendahuluan, label mentah
    Das Sein/Das Sollen, diksi evaluatif merendahkan riset lain, residu markdown/AI URL,
    bold acak, serta pencampuran diakritik Latin (hybrid mixing) di batang tubuh.
  * Mendukung --per-section (rincian tiap bagian A-D untuk naskah 3.000-8.000 kata) dan --json.

Penggunaan CLI:
  python docx_prose_metrics.py "naskah.docx" --preset akademik
  python docx_prose_metrics.py "naskah.docx" --preset akademik --per-section
  python docx_prose_metrics.py "draf.md" --preset akademik --json
"""

import argparse
import json
import os
import re
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from manuscript_sections import (  # noqa: E402
    BODY_SECTIONS,
    SECTION_LABELS,
    body_sections_for_genre,
    count_words,
    detect_genre,
    full_text,
    is_arabic_dominant,
    section_labels_for_genre,
    split_sections,
    split_sentences,
)

# ---------------------------------------------------------------------------
# Konstanta & Pola Bahasa Indonesia (diadaptasi dari metrik.py v1.4, MIT)
# ---------------------------------------------------------------------------

KONEKTOR = [
    "Selain itu", "Namun demikian", "Di sisi lain", "Oleh karena itu",
    "Dengan demikian", "Lebih lanjut", "Sementara itu", "Akan tetapi",
    "Oleh sebab itu", "Walaupun demikian", "Sayangnya", "Di samping itu",
    "Lebih jauh lagi", "Sehubungan dengan itu", "Konsekuensinya",
]

VERBA_PENGOSONG = r"melakukan|memberikan|mengalami|melaksanakan|menjalankan|mengadakan"
NOMINA_TURUNAN = r"(?:pe|ke)(?!pada\b|tika\b|mbali\b|mudian\b|luar\b|dua\b|tiga\b)[a-z]{3,}"
POLA_VERBA_RINGAN = re.compile(r"\b(?:" + VERBA_PENGOSONG + r")\s+" + NOMINA_TURUNAN + r"\b", re.I)

PEMADAT = re.compile(
    r"\b(?:akan|telah|sudah|dapat|bisa|suatu|untuk|yang|melalui|hal|merupakan|"
    r"adalah|dilakukan|terhadap|tersebut|ini|itu)\b",
    re.I,
)

POLA_KOORDINASI = re.compile(r",\s*(?:dan|serta|lalu|kemudian|sehingga|sedangkan|tetapi)\b", re.I)

FRASA_KOSONG = [
    "sangat penting", "tidak dapat dipungkiri", "memegang peranan penting",
    "menjadi kunci utama", "menjadi faktor kunci", "berperan vital",
    "aspek vital", "tak lepas dari", "semakin krusial", "patut diperhatikan",
    "di era", "seiring dengan perkembangan", "dapat disimpulkan bahwa",
    "menjadi sorotan", "di tengah derasnya", "mengupas tuntas",
]

POLA_SANGKAL = re.compile(
    r"\bbukan\s+berarti\b|\bbukan\s+sekadar\b[^.]{0,80}?\bmelainkan\b"
    r"|\bbukan\s+[^.,]{1,60},\s*melainkan\b",
    re.I,
)

VERBA_LAPOR = (
    r"menunjukkan|menjelaskan|membahas|memperlihatkan|membuktikan|menyimpulkan|"
    r"menyatakan|mengungkapkan|menguraikan|memaparkan|menghasilkan|diperoleh|"
    r"memiliki|menyebabkan|mengakibatkan"
)
POLA_SUBJEK_HILANG = re.compile(
    r"^(?:Di|Dalam|Pada|Di dalam|Dengan|Melalui|Bagi|Untuk|Menurut)\s+[^,.;:]{3,85}?\s+(?:ini\s+|tersebut\s+)?(?:"
    + VERBA_LAPOR
    + r")\b",
    re.I,
)

POLA_KONJ_GANDA = re.compile(
    r"\b(?:meskipun|walaupun|walau|kendatipun|biarpun|sekalipun)\b[^.]{3,160}?,\s*"
    r"(?:tetapi|namun|akan tetapi)\b"
    r"|\b(?:karena|oleh karena|sebab)\b[^.]{3,160}?,\s*maka\b",
    re.I,
)

POLA_RUJUKAN_SPASIAL = re.compile(
    r"\b(?:tabel|gambar|grafik|diagram|persamaan|bagan|kurva)\s+(?:di|pada bagian|yang ada di)\s+"
    r"(?:atas|bawah)\b|\b(?:di atas|di bawah) ini\b(?=[^.]{0,40}\b(?:tabel|gambar|grafik)\b)",
    re.I,
)

BENTUK_TIDAK_BAKU = {
    "mempengaruhi": "memengaruhi", "merubah": "mengubah",
    "dirubah": "diubah", "mensintesis": "menyintesis",
    "mensukseskan": "menyukseskan", "mentaati": "menaati",
    "menterjemahkan": "menerjemahkan", "analisa": "analisis",
    "menganalisa": "menganalisis", "praktek": "praktik",
    "resiko": "risiko", "standarisasi": "standardisasi",
    "efektifitas": "efektivitas", "aktifitas": "aktivitas",
    "produktifitas": "produktivitas", "kreatifitas": "kreativitas",
    "sensitifitas": "sensitivitas", "selektifitas": "selektivitas",
    "sistim": "sistem", "linier": "linear",
    "nonlinier": "taklinear atau nonlinear", "apapun": "apa pun",
    "siapapun": "siapa pun", "manapun": "mana pun",
    "kapanpun": "kapan pun", "dimanapun": "di mana pun",
    "ijin": "izin", "obyek": "objek", "subyek": "subjek",
    "kwalitas": "kualitas", "nampak": "tampak", "himbauan": "imbauan",
    "otentik": "autentik", "hipotesa": "hipotesis",
    "disamping": "di samping", "diantara": "di antara",
}

POLA_TERIKAT = re.compile(
    r"\b(?:pasca|antar|multi|non|pra|sub|semi|swa|tuna|purna|nir)\s+"
    r"(?!jemput\b|dan\b|atau\b|yang\b)[a-z]{3,}",
    re.I,
)
POLA_TOLAK_UKUR = re.compile(r"\btolak\s+ukur\b", re.I)
POLA_BERDASARKAN_DARI = re.compile(r"\bberdasarkan\s+dari\b", re.I)

POLA_MODAL_GANDA = re.compile(
    r"\b(?:mungkin|barangkali|kemungkinan besar)\s+(?:dapat|bisa|berpotensi|akan dapat|diduga)\b"
    r"|\bberpotensi\s+(?:dapat|bisa|mungkin)\b|\b(?:dapat|bisa)\s+berpotensi\b"
    r"|\bdiduga\s+(?:mungkin|dapat)\b",
    re.I,
)

POLA_OTORITAS = re.compile(
    r"\b(?:banyak|sebagian besar|para|berbagai)\s+(?:peneliti|ahli|pakar|studi|penelitian|kajian|"
    r"literatur)\b(?:\s+\w+){0,4}\s+(?:sepakat|menyatakan|menunjukkan|meyakini|berpendapat|"
    r"telah membuktikan)",
    re.I,
)

POLA_SITASI_FORMULA = re.compile(
    r"\b(?:senada dengan (?:itu|hal tersebut|pendapat)|sejalan dengan (?:itu|hal tersebut|pendapat)|"
    r"hal (?:serupa|senada|yang sama) (?:juga )?(?:diungkapkan|dikemukakan|disampaikan|dinyatakan))\b",
    re.I,
)
POLA_MENURUT_PENULIS = re.compile(
    r"^Menurut\s+[A-Z][\w\-]+(?:\s+(?:dkk\.?|et al\.?|dan\s+[A-Z][\w\-]+))?\s*\(\d{4}"
)

POLA_RESIDU_BOT = re.compile(
    r"\b(?:tentu,? berikut|berikut (?:adalah )?(?:draf|versi|revisi|hasil suntingan)|"
    r"semoga membantu|semoga penjelasan ini membantu|jangan ragu untuk|"
    r"apakah ada yang ingin (?:anda )?(?:tanyakan|tambahkan))\b"
    r"|\[(?:isi di sini|masukkan [^\]]+|placeholder[^\]]*)\]"
    r"|utm_source=(?:chatgpt|openai|claude|perplexity|grok)"
    r"|:contentReference\[|citeturn\d+",
    re.I,
)

POLA_RENTANG_SEMU = re.compile(r"\bmulai dari\s+[^.,]{2,50}?\s+(?:hingga|sampai)\b", re.I)

# Tambahan khusus akademik Indonesia-Arab (dari 3 sesi nyata & rules/AGENTS.md)
POLA_ET_AL_NON_SITASI = re.compile(r"\bet\s+al\.(?!\s*,?\s*\(?(?:1[5-9]|20)\d{2})", re.I)
POLA_LABEL_DAS = re.compile(r"\(\s*das\s+(?:sein|sollen)\s*\)|\bdas\s+(?:sein|sollen)\s*:", re.I)
POLA_MERENDAHKAN_RISET = re.compile(
    r"\b(?:melampaui kajian terdahulu|lebih unggul dari penelitian sebelumnya|"
    r"belum pernah diteliti sama sekali|penelitian pertama di dunia)\b",
    re.I,
)
POLA_PEMBUKA_MEKANIS = re.compile(
    r"^(?:Fungsi|Aspek|Temuan|Faktor|Pola)\s+(?:pertama|kedua|ketiga|keempat|kelima)\b", re.I
)
POLA_SEDANGKAN_AWAL = re.compile(r"^Sedangkan\b")
POLA_DIAC_LATIN = re.compile(r"[ḥṣṭḍẓāīūʿʾḤṢṬḌẒĀĪŪ]")

# Tambahan v2.1.0 (berbasis pola cacat nyata pasca-audit lintas genre):
POLA_PLEONASME_KALKE = re.compile(
    r"\bdikarenakan\s+adanya\b|\bakan\s+dapat\b|\bhanya\s+sekadar\b|\badalah\s+bahwa\b"
    r"|\bdalam\s+kepraktisan\b|\bmelalui\b[^,.;:]{4,60}\bmenyebabkan\b"
    r"|\b(?:namun|tetapi)\b[^.]{4,70}\bmaka\s+(?:ter|di|me)[a-z]+\b",
    re.I,
)
POLA_KATA_MENEMPEL = re.compile(
    r"\b[a-z]{3,}nya(?:menjadi|adalah|merupakan|menunjukkan|memiliki|membuat|"
    r"dalam|pada|dengan|untuk|dari|yang|tidak|akan|dapat|secara|bahwa|karena|sehingga)\b",
    re.I,
)
POLA_SPASI_GANDA_ARAB = re.compile(r"[\u0600-\u06FF]\s{2,}[A-Za-z]|[A-Za-z]\s{2,}[\u0600-\u06FF]")
POLA_BILANGAN_KATA_DATA = re.compile(
    r"\b(?:satu|dua|tiga|empat|lima|enam|tujuh|delapan|sembilan)\s+"
    r"(?:kali|kemunculan|bebas|total|persen|bait|data|satuan)\b",
    re.I,
)
POLA_BILANGAN_ANGKA_DATA = re.compile(
    r"\b\d{1,4}(?:[.,]\d+)?\s+(?:kali|kemunculan|bebas|total|persen|bait|data|satuan)\b",
    re.I,
)

PEMBUKA_KONEKTOR = (
    "namun", "selain itu", "akan tetapi", "tetapi", "sedangkan",
    "meski", "walaupun", "oleh karena", "dengan demikian",
    "sementara", "kemudian", "selanjutnya", "jadi", "sehingga",
    "karena itu", "sebaliknya", "akibatnya", "konsekuensinya",
)
PEMBUKA_KETERANGAN = (
    "pada", "dalam", "di ", "untuk", "setelah", "sebelum",
    "ketika", "saat", "karena", "begitu", "dengan",
    "berdasarkan", "dari", "sejak", "menurut", "selama",
    "tanpa", "jika", "bila", "apabila", "melalui", "terhadap",
)

PRESET = {
    "akademik": {
        "rerata": (14.0, 20.0), "sd": (6.4, None), "konektor": (None, 0.40),
        "verba_ringan": (None, 0.40), "enum_seperti": (None, 1.00),
        "merupakan_per_1000": (None, 4.00), "dash": (None, 0),
        "panjang_pct": (None, 20.0), "koordinasi": (None, 1.50),
    },
    "ajar": {
        "rerata": (16.0, 21.0), "sd": (6.4, None), "konektor": (None, 0.40),
        "verba_ringan": (None, 0.40), "enum_seperti": (None, 1.00),
        "merupakan_per_1000": (None, 6.10), "dash": (None, 0),
        "panjang_pct": (None, 20.0), "koordinasi": (None, 1.50),
    },
    "semiformal": {
        "rerata": (13.0, 17.0), "sd": (6.4, None), "konektor": (None, 0.40),
        "verba_ringan": (None, 0.40), "enum_seperti": (None, 1.00),
        "merupakan_per_1000": (None, 1.00), "dash": (None, 0),
        "panjang_pct": (None, 15.0), "koordinasi": (None, 1.50),
    },
}

AMBANG_PANJANG = 28

LEWATI = re.compile(
    r"^\s*(\||!\[|#{1,6}\s|\[\d+\]|\d+\.\t|Gambar\s|Tabel\s|Pers\.|https?://|"
    r"Jl\.|e?ISSN|doi:|Vol\.|\u00a9|>\s|E-?mail|Received|Accepted|Published)",
    re.I,
)

BUKAN_BUTIR = PEMBUKA_KONEKTOR + PEMBUKA_KETERANGAN + (
    "secara", "yang", "masing-masing", "dan", "atau", "serta", "bahwa", "agar", "supaya",
    "bagi", "termasuk", "yaitu", "yakni", "berbeda", "dibandingkan", "maka", "artinya",
    "terutama", "khususnya", "hampir",
)
POLA_VERBA = re.compile(r"^(?:me|ber|ter|di)[a-z]{3,}$", re.I)
PENGHUBUNG_DAFTAR = ("dan ", "serta ", "atau ")


# ---------------------------------------------------------------------------
# Ekstraksi Prosa XML-Aware dari .docx (masking <w:sdt> & skip Arab dominan)
# ---------------------------------------------------------------------------

def _text_without_sdt_citations(p_el):
    """
    Membaca teks paragraf XML sambil mengganti sitasi parentetik di dalam <w:sdt>
    menjadi penanda pendek '(CITE)' agar sitasi panjang tidak mengacaukan panjang kalimat.
    Sitasi naratif (composite/author-only) tetap menyisakan teks nama penulisnya.
    """
    from docx.oxml.ns import qn

    parts = []
    for child in p_el:
        if child.tag == qn("w:r"):
            parts.append("".join(t.text or "" for t in child.iter(qn("w:t"))))
        elif child.tag == qn("w:sdt"):
            stxt = full_text(child).strip()
            if stxt.startswith("(") and stxt.endswith(")"):
                parts.append("(CITE)")
            else:
                parts.append(stxt)
        elif child.tag == qn("w:hyperlink"):
            parts.append(full_text(child))
    return "".join(parts)


def extract_docx_prose_by_section(docx_path, cfg=None):
    """
    Mengembalikan dict section_key -> list paragraf prosa Indonesia (teks sudah di-mask SDT),
    serta jumlah paragraf Arab yang dikecualikan dari pengukuran gaya Indonesia.
    """
    from docx import Document

    cfg = cfg or {}
    doc = Document(docx_path)
    sections, headings = split_sections(doc, cfg.get("section_aliases"))
    genre = detect_genre(headings)
    body_keys = body_sections_for_genre(genre)
    sec_paras = {}
    skipped_arabic = 0

    for key in ["abstrak"] + body_keys:
        paras = []
        for b in sections[key]:
            if b["kind"] != "p":
                continue
            raw = b["text"].strip()
            if not raw:
                continue
            style_low = (b["style"] or "").lower()
            if style_low.startswith(("heading", "judul", "title")) or (b["bold"] and len(raw.split()) <= 8):
                continue
            if is_arabic_dominant(raw, threshold=0.45):
                skipped_arabic += 1
                continue
            if raw.lower().startswith(("terjemahan:", "tabel ", "gambar ", "sumber:", "catatan:")):
                continue
            masked = _text_without_sdt_citations(b["el"]).strip()
            if masked:
                paras.append(masked)
        sec_paras[key] = paras
    return sec_paras, skipped_arabic, headings


# ---------------------------------------------------------------------------
# Fungsi Pengukuran Inti
# ---------------------------------------------------------------------------

def ambil_prosa_plain(teks):
    teks = re.split(
        r"(?im)^#{0,6}\s*(daftar pustaka|referensi|references|ucapan terima kasih)\s*$", teks
    )[0]
    baris = [b for b in teks.split("\n") if b.strip() and not LEWATI.match(b) and not is_arabic_dominant(b, 0.45)]
    body = " ".join(baris)
    body = re.sub(r"`{1,3}[^`]*`{1,3}", " ", body)
    body = re.sub(r"\$[^$]*\$", " ", body)
    body = re.sub(r"[*_]{1,3}", "", body)
    return re.sub(r"\s+", " ", body).strip()


def pecah_kalimat_prosa(body):
    return [k for k in split_sentences(body) if len(k.split()) > 3]


def jenis_pembuka(kalimat):
    low = kalimat.lower()
    if low.startswith(PEMBUKA_KONEKTOR):
        return "K"
    if low.startswith(PEMBUKA_KETERANGAN):
        return "T"
    return "S"


def deret_pembuka(paragraphs):
    hasil = []
    for p in paragraphs:
        kal = pecah_kalimat_prosa(p)
        if len(kal) < 3:
            continue
        pola = "".join(jenis_pembuka(k) for k in kal)
        hasil.append((pola, max(len(x) for x in re.findall(r"S+|T+|K+", pola))))
    return hasil


def _bukan_butir(seg):
    return (seg.strip().lower() + " ").startswith(BUKAN_BUTIR)


def _kata1(seg):
    w = seg.strip().split()
    return w[0].lower() if w else ""


def cari_triplet(kal):
    hasil = []
    for k in kal:
        kk = re.sub(r"\([^)]*\)", "", re.sub(r"(\d),(\d)", r"\1<D>\2", k))
        for m in re.finditer(r",?\s+(?:dan|atau|serta)\s+", kk):
            r = list(reversed(kk[: m.start()].split(",")))
            if len(r) < 2:
                continue
            nb, na = len(r[0].split()), len(r[1].split())
            batas_b = 10 if POLA_VERBA.match(_kata1(r[0])) else 6
            if not 1 <= nb <= batas_b or _bukan_butir(r[0]) or na == 0:
                continue
            a_dibuka_penghubung = r[1].strip().lower().startswith(PENGHUBUNG_DAFTAR) and na >= 3
            if not a_dibuka_penghubung:
                if na <= 8 and _bukan_butir(r[1]):
                    continue
                if len(r) == 2 and na <= 3 and nb >= 4:
                    continue
                if na <= 6 and len(r) > 2 and r[2].strip() and (
                    len(r) > 3 or not _bukan_butir(r[2]) or len(r[2].split()) > 3
                ):
                    continue
            hasil.append(k)
            break
    return hasil


def _templat(kata):
    if len(kata) > 5 and kata.endswith("nya"):
        return "-nya"
    for awalan in ("me", "ber", "di"):
        if POLA_VERBA.match(kata) and kata.startswith(awalan):
            return awalan + "-"
    if kata.startswith("pe") and kata.endswith("an"):
        return "pe-an"
    if kata.startswith("ke") and kata.endswith("an"):
        return "ke-an"
    return None


def deret_sejajar(kal):
    hasil = []
    for k in kal:
        kk = re.sub(r"\([^)]*\)", "", re.sub(r"(\d),(\d)", r"\1<D>\2", k))
        for m in re.finditer(r",?\s+(?:dan|atau|serta)\s+", kk):
            c = re.split(r"[,.;]", kk[m.end():])[0]
            butir = [c]
            for seg in reversed(kk[: m.start()].split(",")):
                if ":" in seg:
                    butir.append(seg.split(":")[-1])
                    break
                if len(seg.split()) > 6 or _bukan_butir(seg):
                    break
                butir.append(seg)
            templat = {_templat(_kata1(b)) for b in butir}
            if len(butir) >= 4 and len(templat) == 1 and None not in templat:
                hasil.append(k)
                break
    return hasil


def pendek_lepas(paragraphs):
    hasil = []
    for p in paragraphs:
        kal = pecah_kalimat_prosa(p)
        for k in kal[:-1]:
            if len(k.split()) <= 7 and not k.lower().startswith(PEMBUKA_KONEKTOR):
                hasil.append(k)
    return hasil


def periksa_kaidah(kal, body, intro_paragraphs=None):
    h = {}
    h["subjek_hilang"] = [k for k in kal if POLA_SUBJEK_HILANG.match(k)]
    h["konjungsi_ganda"] = [m.group(0) for m in POLA_KONJ_GANDA.finditer(body)]
    h["rujukan_spasial"] = [m.group(0) for m in POLA_RUJUKAN_SPASIAL.finditer(body)]
    tb = []
    for w in re.findall(r"\b[a-z]+\b", body.lower()):
        if w in BENTUK_TIDAK_BAKU:
            tb.append(f"{w} -> {BENTUK_TIDAK_BAKU[w]}")
    tb += [f"{m.group(0)} -> serangkai" for m in POLA_TERIKAT.finditer(body)]
    tb += ["tolak ukur -> tolok ukur" for _ in POLA_TOLAK_UKUR.finditer(body)]
    tb += ["berdasarkan dari -> berdasarkan" for _ in POLA_BERDASARKAN_DARI.finditer(body)]
    h["tidak_baku"] = tb
    h["modal_ganda"] = [m.group(0) for m in POLA_MODAL_GANDA.finditer(body)]
    h["otoritas"] = [
        m.group(0) for m in POLA_OTORITAS.finditer(body)
        if "(" not in body[m.end(): m.end() + 120].split(".")[0]
    ]
    formula = [m.group(0) for m in POLA_SITASI_FORMULA.finditer(body)]
    menurut = [k[:65] for k in kal if POLA_MENURUT_PENULIS.match(k)]
    h["sitasi_formula"] = formula + (menurut if len(menurut) >= 3 else [])
    h["residu_bot"] = [m.group(0) for m in POLA_RESIDU_BOT.finditer(body)]
    h["rentang_semu"] = [m.group(0) for m in POLA_RENTANG_SEMU.finditer(body)]
    tanpa_kutipan = re.sub(r'["\u201c][^"\u201d]*["\u201d]', " ", body)
    h["saya"] = [k[:70] for k in pecah_kalimat_prosa(tanpa_kutipan) if re.search(r"\b(?:saya|aku|ku)\b", k, re.I)]
    h["bila"] = [
        k[:70] for k in pecah_kalimat_prosa(tanpa_kutipan)
        if re.search(r"\bbila\b", k, re.I) and not k.rstrip().endswith("?")
    ]
    h["et_al_non_sitasi"] = [k[:70] for k in kal if POLA_ET_AL_NON_SITASI.search(k)]
    h["sedangkan_awal"] = [k[:70] for k in kal if POLA_SEDANGKAN_AWAL.match(k)]
    h["label_das_mentah"] = [m.group(0) for m in POLA_LABEL_DAS.finditer(body)]
    h["diksi_merendahkan"] = [m.group(0) for m in POLA_MERENDAHKAN_RISET.finditer(body)]
    h["pembuka_mekanis"] = [k[:70] for k in kal if POLA_PEMBUKA_MEKANIS.match(k)]
    h["diakritik_latin_tubuh"] = POLA_DIAC_LATIN.findall(body)
    h["pleonasme_kalke_nyata"] = [m.group(0) for m in POLA_PLEONASME_KALKE.finditer(body)]
    h["kata_menempel"] = [m.group(0) for m in POLA_KATA_MENEMPEL.finditer(body)]
    h["spasi_ganda_arab"] = [m.group(0) for m in POLA_SPASI_GANDA_ARAB.finditer(body)]
    h["campur_angka_huruf_data"] = [
        k[:80] for k in kal
        if POLA_BILANGAN_KATA_DATA.search(k) and POLA_BILANGAN_ANGKA_DATA.search(k)
    ]
    h["tanya_pembuka_pendahuluan"] = []
    if intro_paragraphs:
        first_intro = pecah_kalimat_prosa(intro_paragraphs[0])
        if first_intro and first_intro[0].rstrip().endswith("?"):
            h["tanya_pembuka_pendahuluan"].append(first_intro[0][:80])
    return h


LABEL_KAIDAH = [
    ("subjek_hilang", "Preposisi menghilangkan subjek (Di/Dalam ... memiliki/menunjukkan)"),
    ("konjungsi_ganda", "Konjungsi berpasangan (Meskipun ..., tetapi; Karena ..., maka)"),
    ("rujukan_spasial", "Rujukan spasial semu (tabel di bawah ini, grafik di atas)"),
    ("tidak_baku", "Bentuk tidak baku KBBI/EYD V & bentuk terikat terpisah"),
    ("modal_ganda", "Modalitas bertumpuk (mungkin dapat, berpotensi dapat)"),
    ("otoritas", "Otoritas tanpa rujukan (banyak peneliti sepakat)"),
    ("sitasi_formula", "Sitasi formulaik (Senada dengan itu, Menurut X (tahun) berderet)"),
    ("residu_bot", "Residu chatbot, placeholder, & pelacak URL AI"),
    ("rentang_semu", "Rentang semu (mulai dari X hingga Y)"),
    ("saya", "Kata ganti saya/aku di luar kutipan (preset akademik/ajar)"),
    ("bila", "Konjungsi bila, utamakan jika/apabila (preset akademik/ajar)"),
    ("et_al_non_sitasi", "et al. di prosa non-sitasi (ganti 'dan kawan-kawan')"),
    ("sedangkan_awal", "Sedangkan membuka kalimat (seharusnya intrakalimat)"),
    ("label_das_mentah", "Label mentah (Das Sein)/(Das Sollen) di badan prosa"),
    ("diksi_merendahkan", "Diksi evaluatif merendahkan studi lain / klaim mutlak"),
    ("pembuka_mekanis", "Pembuka mekanis berurutan (Fungsi pertama..., kedua...)"),
    ("diakritik_latin_tubuh", "Karakter diakritik Latin di batang tubuh (cek profil Non-Diakritik)"),
    ("pleonasme_kalke_nyata", "Pleonasme & kalke nyata (dikarenakan adanya, akan dapat, hanya sekadar, adalah bahwa)"),
    ("kata_menempel", "Indikasi kata menempel tanpa spasi (mis. -nyamenjadi)"),
    ("spasi_ganda_arab", "Spasi ganda di perbatasan teks Arab-Latin"),
    ("campur_angka_huruf_data", "Campuran angka-huruf dalam satu kalimat data serial"),
    ("tanya_pembuka_pendahuluan", "Pertanyaan retoris di kalimat pembuka Pendahuluan"),
]


def measure_paragraphs(paragraphs, intro_paragraphs=None):
    body = " ".join(paragraphs)
    kal = pecah_kalimat_prosa(body)
    if not kal:
        return None
    # Hitung kata kalimat dengan membuang placeholder (CITE) agar adil
    panjang = [len([w for w in k.split() if w != "(CITE)"]) for k in kal]
    kata = sum(panjang) or 1
    low = body.lower()
    lpj = [k for k, p in zip(kal, panjang) if p >= AMBANG_PANJANG]
    koord = [len(POLA_KOORDINASI.findall(k)) for k in lpj]
    seperti = re.findall(r"\b(?:seperti|antara lain|misalnya|di antaranya)\b[^.]{0,150}", low)
    enum = [s for s in seperti if re.search(r",\s*(?:dan|serta)\b", s)]
    rujukan = [s for s in seperti if re.match(r"seperti (yang|pada|terlihat|ditunjukkan|dijelaskan)", s)]
    return {
        "kalimat": len(kal),
        "kata": kata,
        "rerata": round(statistics.mean(panjang), 2),
        "sd": round(statistics.pstdev(panjang), 2),
        "terpendek": min(panjang),
        "terpanjang": max(panjang),
        "pendek_pct": round(sum(1 for p in panjang if p <= 10) / len(panjang) * 100, 1),
        "panjang_pct": round(len(lpj) / len(kal) * 100, 1),
        "koordinasi": round(statistics.mean(koord), 2) if koord else 0.0,
        "n_panjang": len(lpj),
        "konektor": round(sum(len(re.findall(r"\b" + c.lower() + r"\b", low)) for c in KONEKTOR) / kata * 100, 2),
        "buka_konektor_pct": round(
            sum(1 for k in kal if any(k.lower().startswith(c.lower()) for c in KONEKTOR)) / len(kal) * 100, 1
        ),
        "verba_ringan": round(len(POLA_VERBA_RINGAN.findall(body)) / kata * 100, 2),
        "contoh_ringan": [x.group(0) for x in POLA_VERBA_RINGAN.finditer(body)][:5],
        "merupakan": len(re.findall(r"\bmerupakan\b", low)),
        "adalah": len(re.findall(r"\badalah\b", low)),
        "merupakan_per_1000": round(len(re.findall(r"\bmerupakan\b", low)) / kata * 1000, 2),
        "enum_seperti": round(len(enum) / kata * 1000, 2),
        "n_enum": len(enum),
        "n_rujukan": len(rujukan),
        "dimana": len(re.findall(r"\bdimana\b", low)),
        "yang_mana": len(re.findall(r"\byang mana\b", low)),
        "frasa_kosong": sum(low.count(f) for f in FRASA_KOSONG),
        "sangkal": len(POLA_SANGKAL.findall(body)),
        "contoh_sangkal": [x.group(0) for x in POLA_SANGKAL.finditer(body)][:4],
        "dash": body.count("\u2014") + len(re.findall(r"(?<!\d)\u2013|\u2013(?!\d)", body)),
        "en_rentang": len(re.findall(r"\d\s?\u2013\s?\d", body)),
        "guillemet": body.count("«") + body.count("»"),
        "pemadat": round(len(PEMADAT.findall(body)) / kata * 1000, 1),
        "contoh_enum": enum[:3],
        "deret": deret_pembuka(paragraphs),
        "triplet": cari_triplet(kal),
        "pendek_lepas": pendek_lepas(paragraphs),
        "sejajar": deret_sejajar(kal),
        "kaidah": periksa_kaidah(kal, body, intro_paragraphs=intro_paragraphs),
    }


def status_metric(nilai, rentang):
    lo, hi = rentang
    if lo is not None and nilai < lo:
        return "PERIKSA (terlalu rendah)"
    if hi is not None and nilai > hi:
        return "PERIKSA (terlalu tinggi)"
    return "LULUS"


def print_report(m, preset_name, skipped_arabic=0, per_section_results=None):
    p = PRESET[preset_name]
    print(f"=== METRIK PROSA AKADEMIK INDONESIA (preset={preset_name}) ===")
    print(f"  Kalimat diukur: {m['kalimat']} | Kata prosa ID: {m['kata']} | Paragraf Arab dikecualikan: {skipped_arabic}")
    print("=" * 78)
    rows = [
        ("Rerata panjang kalimat", "rerata", "%.1f"),
        ("Simpangan baku (SD)", "sd", "%.1f"),
        ("Kalimat >= 28 kata (%)", "panjang_pct", "%.1f"),
        ("Koordinasi kalimat panjang", "koordinasi", "%.2f"),
        ("Konektor per 100 kata", "konektor", "%.2f"),
        ("Verba ringan per 100 kata", "verba_ringan", "%.2f"),
        ("Enumerasi 'seperti' /1.000 kata", "enum_seperti", "%.2f"),
        ("'merupakan' per 1.000 kata", "merupakan_per_1000", "%.2f"),
        ("Em-dash & en-dash non-rentang", "dash", "%d"),
    ]
    failed = 0
    for label, key, fmt in rows:
        lo, hi = p[key]
        target = (
            f"{lo:g}-{hi:g}" if lo is not None and hi is not None
            else (f"maks {hi:g}" if lo is None else f"min {lo:g}")
        )
        st = status_metric(m[key], p[key])
        if st != "LULUS":
            failed += 1
        print(f"  {label:<34} {fmt % m[key]:>7}  target {target:<12} {st}")
    print("-" * 78)
    print(f"  Rentang kalimat       : {m['terpendek']}..{m['terpanjang']} kata | <=10 kata: {m['pendek_pct']}% | dibuka konektor: {m['buka_konektor_pct']}%")
    print(f"  Kepadatan pemadat     : {m['pemadat']} /1.000 kata (pita wajar korpus: 73-139; <73 = terlalu mampat)")
    print(f"  Guillemet '«»'        : {m['guillemet']} | En-dash rentang angka sah: {m['en_rentang']}")
    print(f"  'merupakan' vs 'adalah': {m['merupakan']} vs {m['adalah']} | 'dimana': {m['dimana']} | 'yang mana': {m['yang_mana']} | frasa kosong: {m['frasa_kosong']}")
    print(f"  Triplet               : {len(m['triplet'])} ({len(m['triplet']) / m['kata'] * 1000:.2f}/1.000 kata) | Deret sejajar >=4: {len(m['sejajar'])} | Pendek lepas <=7: {len(m['pendek_lepas'])}")
    print(f"  Penyangkalan antisip. : {m['sangkal']} (sasaran 0)")
    for c in m["contoh_sangkal"]:
        print(f"    > {c}")
    if m["contoh_ringan"]:
        print(f"  Contoh verba ringan   : {m['contoh_ringan']}")
    print("  Diagnostik kaidah EYD V & wacana akademik:")
    for key, label in LABEL_KAIDAH:
        if key in ("saya", "bila") and preset_name == "semiformal":
            continue
        items = m["kaidah"][key]
        if items:
            print(f"    - {label}: {len(items)}")
            for sample in items[:3]:
                print(f"        > {str(sample)[:82]}")
    if m["deret"]:
        longest = max(d for _, d in m["deret"])
        print(f"  Deret pembuka sejenis terpanjang (S/T/K): {longest}")
    if m["rerata"] < 16.0 and m["pendek_pct"] > 30.0:
        print("  SARAN (Langkah 5d): Kalimat terfragmentasi (rerata <16 & pendek >30%). Gabungkan sebagian memakai konjungsi subordinatif.")
    if m["pemadat"] < 73.0:
        print("  SARAN (Anti-Kompresi): Kepadatan pemadat <73. Kembalikan demonstratif ('itu'/'tersebut') dan frasa wajar.")
    if m["sd"] < p["sd"][0]:
        if m["terpanjang"] < 30 and m["pendek_pct"] >= 20:
            print("  SARAN (SD Rendah): Panjangkan 2-3 kalimat penjelas lewat klausa relatif/keterangan (bukan deretan ', dan').")
        elif m["pendek_pct"] < 15:
            print("  SARAN (SD Rendah): Tambahkan kalimat pendek faktual sebagai penutup paragraf.")
    if per_section_results:
        print("-" * 78)
        print("  RINGKASAN PER BAGIAN:")
        print(f"  {'Bagian':<26}{'Kal':>5}{'Kata':>6}{'Rerata':>8}{'SD':>6}{'Kon':>6}{'VRing':>7}{'Pemdt':>7}{'Sngk':>6}")
        for key, sm in per_section_results.items():
            if sm is None:
                continue
            print(
                f"  {SECTION_LABELS[key]:<26}{sm['kalimat']:>5}{sm['kata']:>6}"
                f"{sm['rerata']:>8.1f}{sm['sd']:>6.1f}{sm['konektor']:>6.2f}"
                f"{sm['verba_ringan']:>7.2f}{sm['pemadat']:>7.1f}{sm['sangkal']:>6}"
            )
    print(f"  CATATAN: {failed} dari 9 metrik berambang berstatus PERIKSA. Kelulusan metrik tetap wajib diikuti Uji Kalke (Langkah 5b).")


def run(path, preset="akademik", per_section=False, cfg=None, as_json=False):
    skipped_arabic = 0
    per_sec = None
    intro_paras = None
    if path.lower().endswith(".docx"):
        sec_paras, skipped_arabic, headings = extract_docx_prose_by_section(path, cfg=cfg)
        genre = detect_genre(headings)
        body_keys = body_sections_for_genre(genre)
        all_paras = []
        for k in ["abstrak"] + body_keys:
            all_paras.extend(sec_paras.get(k, []))
        intro_paras = sec_paras.get("pendahuluan", [])
        m = measure_paragraphs(all_paras, intro_paragraphs=intro_paras)
        if per_section:
            per_sec = {
                k: measure_paragraphs(sec_paras.get(k, []), intro_paragraphs=intro_paras if k == "pendahuluan" else None)
                for k in ["abstrak"] + body_keys
            }
    else:
        raw = sys.stdin.read() if path == "-" else open(path, encoding="utf-8").read()
        paras = [ambil_prosa_plain(p) for p in re.split(r"\n\s*\n", raw) if ambil_prosa_plain(p)]
        m = measure_paragraphs(paras, intro_paragraphs=paras[:1])

    if m is None:
        print("Tidak ada prosa Bahasa Indonesia yang cukup untuk diukur.", file=sys.stderr)
        return 2

    if as_json:
        payload = {"preset": preset, "skipped_arabic_paragraphs": skipped_arabic, "overall": m}
        if per_sec is not None:
            payload["per_section"] = per_sec
        print(json.dumps(payload, ensure_ascii=False, indent=2))
        return 0

    print_report(m, preset, skipped_arabic=skipped_arabic, per_section_results=per_sec)
    return 0


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pengukur metrik gaya prosa akademik Bahasa Indonesia (XML-aware)")
    ap.add_argument("path", help="Path berkas .docx, .md, .txt, atau '-' untuk stdin")
    ap.add_argument("--preset", default="akademik", choices=sorted(PRESET))
    ap.add_argument("--per-section", action="store_true", help="Tampilkan ringkasan per bagian (khusus .docx)")
    ap.add_argument("--json", action="store_true", help="Keluarkan laporan dalam format JSON")
    args = ap.parse_args()
    sys.exit(run(args.path, preset=args.preset, per_section=args.per_section, as_json=args.json))
