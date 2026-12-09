"""
Utilitas Pencarian & Pengambilan Metadata Referensi Open-Access (Gratis & Legal)
Menggunakan OpenAlex REST API dan pembacaan meta-tag HTML halaman jurnal terbuka (OJS/DOAJ).

Dependensi:
  Tidak ada dependensi pihak ketiga (100% Python Standard Library).

Penggunaan CLI:
  python oa_reference_fetcher.py search "semantik leksikal bahasa Arab" --lang id --max-age 5 --limit 5
  python oa_reference_fetcher.py search "Arabic poetry semantics" --lang en --max-age 5 --limit 5
  python oa_reference_fetcher.py fetch-meta "https://example.org/article/view/123"
"""

import argparse
import datetime
from html.parser import HTMLParser
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

USER_AGENT = "IndonesianArabicAcademicResearchKit/2.0 (Open-Access Metadata Helper; mailto:research@example.org)"


def reconstruct_openalex_abstract(inv_idx):
    """Merekonstruksi teks abstrak asli verbatim dari abstract_inverted_index OpenAlex."""
    if not isinstance(inv_idx, dict) or not inv_idx:
        return ""
    pos_map = {}
    for word, positions in inv_idx.items():
        for pos in positions:
            pos_map[pos] = word
    if not pos_map:
        return ""
    return " ".join(pos_map[i] for i in sorted(pos_map))


def detect_file_types(links):
    """Mendeteksi tipe berkas yang tersedia (PDF, HTML, EPUB, DOCX, TXT) dari daftar tautan."""
    types = []
    for label, url in links:
        low = (url or "").lower()
        if "pdf" in label.lower() or low.endswith(".pdf") or "/download/" in low:
            if "PDF" not in types:
                types.append("PDF")
        elif low.endswith(".epub"):
            if "EPUB" not in types:
                types.append("EPUB")
        elif low.endswith(".docx"):
            if "DOCX" not in types:
                types.append("DOCX")
        elif low.endswith(".txt"):
            if "TXT" not in types:
                types.append("TXT")
        else:
            if "HTML" not in types:
                types.append("HTML")
    return types or ["HTML"]


def search_openalex(query, lang="id", max_age=5, limit=5, base_year=None):
    """Mencari publikasi Open-Access gratis di OpenAlex sesuai batas usia dan bahasa."""
    cur_year = base_year or datetime.datetime.now().year
    min_year = cur_year - max_age
    filters = [
        "is_oa:true",
        f"publication_year:{min_year}-{cur_year}",
    ]
    if lang and lang.lower() != "all":
        filters.append(f"language:{lang.lower()}")

    params = urllib.parse.urlencode({
        "search": query,
        "filter": ",".join(filters),
        "per-page": str(limit),
        "sort": "relevance_score:desc",
    })
    url = f"https://api.openalex.org/works?{params}"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode("utf-8", errors="replace"))
    except urllib.error.URLError as exc:
        print(f"ERROR koneksi OpenAlex: {exc}", file=sys.stderr)
        sys.exit(1)

    results = payload.get("results", [])
    print(f"=== HASIL PENCARIAN OPEN-ACCESS (OpenAlex) ===")
    print(f"Kueri={query!r} | Bahasa={lang} | Rentang={min_year}-{cur_year} (maks {max_age} thn) | Ditemukan={len(results)}\n")

    for idx, w in enumerate(results, 1):
        title = (w.get("display_name") or "").strip()
        year = w.get("publication_year", "?")
        wlang = w.get("language", "?")
        authors = [
            a.get("author", {}).get("display_name", "").strip()
            for a in w.get("authorships", [])
            if a.get("author", {}).get("display_name")
        ]
        src = ((w.get("primary_location") or {}).get("source") or {}).get("display_name", "")
        doi = w.get("doi") or ""
        abstract = reconstruct_openalex_abstract(w.get("abstract_inverted_index"))

        # Kumpulkan semua tautan resmi terbuka (single atau multi-links)
        links = []
        seen = set()
        def _add_link(label, u):
            if u and u not in seen:
                seen.add(u)
                links.append((label, u))

        best = w.get("best_oa_location") or {}
        prim = w.get("primary_location") or {}
        _add_link("PDF Langsung", best.get("pdf_url"))
        _add_link("Laman Artikel (OA)", best.get("landing_page_url"))
        _add_link("PDF Primer", prim.get("pdf_url"))
        _add_link("Laman Primer", prim.get("landing_page_url"))
        if doi:
            _add_link("DOI", doi)
        for loc in w.get("locations", []):
            if loc.get("is_oa"):
                _add_link("PDF Repositori", loc.get("pdf_url"))

        ftypes = detect_file_types(links)
        print(f"[{idx}] {title}")
        print(f"    Penulis     : {', '.join(authors) if authors else '(tidak tercantum)'}")
        print(f"    Publikasi   : {year} | {src or '(sumber tidak tercantum)'} | Bahasa={wlang} | Berkas={', '.join(ftypes)}")
        if abstract:
            print(f"    Abstrak Asli: {abstract[:700]}{'...' if len(abstract) > 700 else ''}")
        else:
            print("    Abstrak Asli: (Tidak tersedia di OpenAlex — periksa langsung laman artikel di bawah sebelum merangkum.)")
        if len(links) == 1:
            print(f"    Tautan (Single): {links[0][0]} -> {links[0][1]}")
        elif len(links) > 1:
            print("    Tautan (Multi-Links):")
            for lbl, u in links:
                print(f"      - {lbl}: {u}")
        else:
            print("    Tautan      : (Tidak ada tautan OA langsung)")
        print()


class MetaTagParser(HTMLParser):
    """Parser ringan untuk membaca meta tag sitasi OJS/HTML (citation_title, citation_pdf_url, dsb.)."""

    def __init__(self):
        super().__init__()
        self.meta = {}
        self.in_title = False
        self.page_title = ""

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        ad = {k.lower(): (v or "").strip() for k, v in attrs}
        if t == "title":
            self.in_title = True
        elif t == "meta":
            name = (ad.get("name") or ad.get("property") or "").lower()
            content = ad.get("content") or ""
            if name and content:
                self.meta.setdefault(name, []).append(content)

    def handle_endtag(self, tag):
        if tag.lower() == "title":
            self.in_title = False

    def handle_data(self, data):
        if self.in_title:
            self.page_title += data


def fetch_html_metadata(url):
    """Membaca meta-tag bibliografi, abstrak asli, dan tautan PDF dari laman artikel HTML terbuka."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            ctype = resp.headers.get("Content-Type", "")
            raw = resp.read(512_000).decode("utf-8", errors="replace")
    except urllib.error.URLError as exc:
        print(f"ERROR gagal membuka URL: {exc}", file=sys.stderr)
        sys.exit(1)

    parser = MetaTagParser()
    parser.feed(raw)
    m = parser.meta
    title = (m.get("citation_title") or m.get("dc.title") or [parser.page_title.strip()])[0]
    authors = m.get("citation_author") or m.get("dc.creator") or []
    journal = (m.get("citation_journal_title") or m.get("dc.source") or [""])[0]
    date = (m.get("citation_publication_date") or m.get("citation_date") or m.get("dc.date") or [""])[0]
    doi = (m.get("citation_doi") or m.get("dc.identifier.doi") or [""])[0]
    pdfs = m.get("citation_pdf_url") or []
    desc = (m.get("dc.description") or m.get("description") or m.get("og:description") or [""])[0]
    desc = re.sub(r"\s+", " ", desc).strip()

    print(f"=== METADATA LAMAN TERBUKA ===")
    print(f"URL          : {url} ({ctype})")
    print(f"Judul Asli   : {title}")
    print(f"Penulis      : {', '.join(authors) if authors else '(periksa halaman)'}")
    print(f"Jurnal/Tahun : {journal} | {date} | DOI={doi}")
    print(f"Abstrak/Desc : {desc[:800] if desc else '(tidak ditemukan di meta tag)'}")
    print(f"Tautan PDF   : {pdfs if pdfs else '(tidak ditemukan di citation_pdf_url)'}")


def verify_doi_crossref(doi_str):
    """Memverifikasi DOI langsung terhadap Crossref REST API untuk menangkap DOI salah cetak/404."""
    clean_doi = re.sub(r"^https?://(?:dx\.)?doi\.org/", "", (doi_str or "").strip(), flags=re.I)
    url = "https://api.crossref.org/works/" + urllib.parse.quote(clean_doi, safe="")
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            msg = json.loads(resp.read().decode("utf-8", errors="replace")).get("message", {})
    except urllib.error.HTTPError as he:
        print(f"DOI TIDAK VALID / HTTP {he.code}: {clean_doi}", file=sys.stderr)
        sys.exit(1)
    except urllib.error.URLError as exc:
        print(f"ERROR koneksi Crossref: {exc}", file=sys.stderr)
        sys.exit(1)

    title = (msg.get("title") or [""])[0]
    journal = (msg.get("container-title") or [""])[0]
    authors = [
        f"{a.get('family', '')}, {a.get('given', '')}".strip(", ")
        for a in msg.get("author", [])
    ]
    issued = ((msg.get("issued") or {}).get("date-parts") or [[""]])[0][0]
    print("=== VERIFIKASI DOI CROSSREF ===")
    print(f"DOI       : {clean_doi}")
    print(f"Judul     : {title}")
    print(f"Penulis   : {'; '.join(authors) if authors else '(tidak tercantum)'}")
    print(f"Jurnal    : {journal} | Tahun={issued} | Vol={msg.get('volume', '')} | No={msg.get('issue', '')} | Hal={msg.get('page', '')}")
    print(f"ISSN      : {msg.get('ISSN', [])} | URL={msg.get('URL', '')}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pencari & pembaca metadata referensi Open-Access gratis (v2.0)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    ps = sub.add_parser("search", help="Cari artikel Open-Access di OpenAlex")
    ps.add_argument("query", help="Kata kunci pencarian")
    ps.add_argument("--lang", default="id", help="Kode bahasa ISO (id, en, ar, atau all)")
    ps.add_argument("--max-age", type=int, default=5, help="Usia maksimal publikasi dalam tahun (default: 5, fallback maks: 10)")
    ps.add_argument("--limit", type=int, default=5, help="Jumlah maksimal hasil")
    ps.add_argument("--base-year", type=int, default=None, help="Tahun acuan (opsional, default tahun sistem)")

    pf = sub.add_parser("fetch-meta", help="Baca meta-tag judul, penulis, abstrak, dan tautan PDF dari laman HTML terbuka")
    pf.add_argument("url", help="URL laman artikel terbuka (OJS/DOAJ/repositori)")

    pd = sub.add_parser("verify-doi", help="Verifikasi DOI resmi langsung ke Crossref REST API")
    pd.add_argument("doi", help="Nilai DOI (mis. 10.59689/incare.v6i5.1318)")

    args = ap.parse_args()
    if args.cmd == "search":
        search_openalex(args.query, lang=args.lang, max_age=args.max_age, limit=args.limit, base_year=args.base_year)
    elif args.cmd == "fetch-meta":
        fetch_html_metadata(args.url)
    elif args.cmd == "verify-doi":
        verify_doi_crossref(args.doi)
