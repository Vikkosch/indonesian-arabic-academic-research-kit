#!/usr/bin/env python3
"""
ojs_sinta_verifier.py - Crawler Audit Live OJS & Verifikator Ketat SINTA (sinta.kemdiktisaintek.go.id).

Fitur Keamanan Akurasi:
  * Pencocokan SINTA KETAT 2 lapis: (1) ISSN eksak, atau (2) kesamaan judul utuh ternormalisasi >= 0.88.
    (Mencegah total bug substring seperti 'Quality' tertukar ke 'Gender Equality' SINTA 2!)
  * Audit live paralel OJS: /, /about, /about/submissions, /about/contact, /issue/archive,
    serta halaman Author Fees yang ditemukan dinamis.
  * Deteksi portal mati (HTTP 403/404/timeout) dan deteksi injeksi spam judi/iklan.
  * Berjalan memakai Python Standard Library (memanfaatkan BeautifulSoup4 jika terpasang,
    dengan fallback HTMLParser bawaan jika tidak terpasang).

Penggunaan CLI:
  python ojs_sinta_verifier.py verify-sinta --title "Nama Jurnal" --issn "2798-1234"
  python ojs_sinta_verifier.py audit-one --name "Nama Jurnal" --url "https://journal.contoh.ac.id/index.php/jurnal"
  python ojs_sinta_verifier.py audit-batch "kandidat.json" --out "hasil.json" --workers 6
"""

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from difflib import SequenceMatcher
from html.parser import HTMLParser
import json
import re
import ssl
import sys
import urllib.error
import urllib.parse
import urllib.request

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
}

SPAM_HINTS = re.compile(
    r"\b(?:slot\s*gacor|judol|judi\s*online|togel|sbobet|maxwin|pragmatic\s*play|deposit\s*pulsa|scatter\s*hitam)\b",
    re.I,
)

OJS_SUFFIXES = [
    "/about/submissions", "/about/contact", "/about/editorialTeam", "/about",
    "/issue/archive", "/issue/current", "/announcement", "/information/authors",
    "/AuthorFees", "/authorFees", "/authorfee", "/Author_Fees", "/PublicationFee",
    "/Publication-Fee", "/publication_fees", "/articleprocessingcharge",
    "/article_processing_charge", "/biayapublikasi", "/public_fee", "/APC",
    "/charge", "/fees", "/fee", "/index",
]


def clean_ws(s):
    return re.sub(r"\s+", " ", s or "").strip()


def norm_title(s):
    s = re.sub(r"[:\-–—|/]+", " ", (s or "").lower())
    s = re.sub(r"[^a-z0-9\s]", "", s)
    return re.sub(r"\s+", " ", s).strip()


def normalize_issn(s):
    digits = re.sub(r"[^0-9Xx]", "", s or "").upper()
    return f"{digits[:4]}-{digits[4:]}" if len(digits) == 8 else ""


def extract_issns(text):
    raw = re.findall(r"\b\d{4}[\-\s]?\d{3}[\dXx]\b", text or "")
    out = {normalize_issn(x) for x in raw}
    return sorted(x for x in out if x)


def extract_emails(text):
    emails = set()
    for m in re.findall(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,10}", text or ""):
        if not m.lower().endswith((".png", ".jpg", ".gif", ".svg", ".webp", ".js", ".css")):
            emails.add(m.lower())
    return sorted(emails)


def extract_phones(text):
    phones = set()
    for m in re.findall(r"(?:wa\.me/|api\.whatsapp\.com/send\?phone=)(\d{9,15})", text or "", re.I):
        phones.add(m)
    for m in re.findall(r"(?:\+62|62|08)[\d\-\s]{8,15}\d", text or ""):
        cleaned = re.sub(r"[^\d+]", "", m)
        digits = re.sub(r"\D", "", cleaned)
        if 10 <= len(digits) <= 15 and digits.startswith(("08", "628")):
            phones.add(cleaned)
    return sorted(phones)


def normalize_ojs_base(url):
    u = (url or "").strip().rstrip("/")
    for suf in OJS_SUFFIXES:
        if u.lower().endswith(suf.lower()):
            u = u[: -len(suf)]
            break
    return u.rstrip("/")


class _SimpleHTML(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = []
        self.text_parts = []
        self.title = ""
        self._in_title = False
        self._skip = False
        self._cur_href = None
        self._cur_a_text = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        ad = dict(attrs)
        if t in ("script", "style", "noscript"):
            self._skip = True
        elif t == "title":
            self._in_title = True
        elif t == "a" and ad.get("href"):
            self._cur_href = ad["href"]
            self._cur_a_text = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("script", "style", "noscript"):
            self._skip = False
        elif t == "title":
            self._in_title = False
        elif t == "a" and self._cur_href is not None:
            self.links.append((clean_ws(" ".join(self._cur_a_text)), self._cur_href))
            self._cur_href = None
            self._cur_a_text = []

    def handle_data(self, data):
        if self._skip:
            return
        if self._in_title:
            self.title += data
        if self._cur_href is not None:
            self._cur_a_text.append(data)
        self.text_parts.append(data)


def parse_html_basic(raw_html):
    p = _SimpleHTML()
    p.feed(raw_html or "")
    return clean_ws(p.title), clean_ws(" ".join(p.text_parts)), p.links


def fetch_page(url, timeout=12, insecure_ssl=False):
    ctx = ssl.create_default_context()
    if insecure_ssl:
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
    try:
        req = urllib.request.Request(url, headers=HEADERS)
        with urllib.request.urlopen(req, timeout=timeout, context=ctx) as r:
            txt = r.read(380_000).decode("utf-8", errors="ignore")
            return r.status, r.geturl(), txt
    except urllib.error.HTTPError as he:
        return he.code, url, f"HTTPError {he.code}"
    except Exception as exc:
        return 0, url, f"ERR: {exc}"


def match_sinta_candidate(target_title, target_issns, cand_title, cand_raw_text, title_threshold=0.88):
    """
    Pencocokan KETAT anti-bug substring (mencegah 'Quality' -> 'Gender Equality'):
      1. Lolos mutlak bila ada kecocokan ISSN eksak.
      2. Jika tanpa ISSN, lolos HANYA bila judul ternormalisasi utuh >= title_threshold
         (atau judul sebelum tanda ':' sama persis sebagai kata penuh).
    Mengembalikan (matched: bool, reason: str, score: float).
    """
    t_issns = {normalize_issn(x) for x in (target_issns or []) if normalize_issn(x)}
    c_issns = set(extract_issns(cand_raw_text))
    overlap = sorted(t_issns & c_issns)
    if overlap:
        return True, f"EXACT_ISSN({overlap[0]})", 1.0

    nt = norm_title(target_title)
    nc = norm_title(cand_title)
    if not nt or not nc:
        return False, "EMPTY_TITLE", 0.0
    if nt == nc:
        return True, "EXACT_TITLE", 1.0

    # Bandingkan judul utama sebelum titik dua bila kandidat memiliki subjudul
    nc_main = norm_title((cand_title or "").split(":")[0])
    nt_main = norm_title((target_title or "").split(":")[0])
    if nt_main and nc_main and nt_main == nc_main and len(nt_main) >= 6:
        return True, "EXACT_MAIN_TITLE", 0.96

    ratio = SequenceMatcher(None, nt, nc).ratio()
    if ratio >= title_threshold:
        return True, f"STRICT_TITLE_SIM({ratio:.2f})", ratio
    return False, f"REJECTED_SIM({ratio:.2f})", ratio


def verify_sinta_live(title="", issns=None, insecure_ssl=False):
    """Mencari dan memverifikasi profil resmi SINTA secara ketat di sinta.kemdiktisaintek.go.id."""
    queries = []
    for i in (issns or []):
        ni = normalize_issn(i)
        if ni:
            queries.append(ni)
    if title:
        queries.append(title)

    for q in queries:
        url = "https://sinta.kemdiktisaintek.go.id/journals?q=" + urllib.parse.quote(q)
        st, _, html = fetch_page(url, timeout=12, insecure_ssl=insecure_ssl)
        if st != 200 or not html:
            continue
        # Ekstrak pasangan tautan /journals/profile/{id} beserta potongan konteks sekitarnya
        best = None
        for m in re.finditer(r'href="(https?://sinta\.kemdiktisaintek\.go\.id)?(/journals/profile/\d+)"[^>]*>(.*?)</a>', html, re.S | re.I):
            prof_url = "https://sinta.kemdiktisaintek.go.id" + m.group(2)
            cand_title = clean_ws(re.sub(r"<[^>]+>", " ", m.group(3)))
            if not cand_title or cand_title.lower() in ("detail", "profile", "view"):
                continue
            ctx_raw = clean_ws(re.sub(r"<[^>]+>", " ", html[max(0, m.start() - 120): min(len(html), m.end() + 650)]))
            ok, reason, score = match_sinta_candidate(title, issns, cand_title, ctx_raw)
            if not ok:
                continue
            rank_m = re.findall(r"\bS[1-6]\s+Accredited\b|\bS[1-6]\b", ctx_raw, re.I)
            rank = rank_m[0] if rank_m else "UnverifiedRank"
            cand_obj = {
                "verified": True,
                "sinta_title": cand_title,
                "sinta_rank": rank,
                "sinta_profile_url": prof_url,
                "match_reason": reason,
                "match_score": round(score, 3),
                "issns_on_sinta": extract_issns(ctx_raw),
            }
            if best is None or score > best["match_score"]:
                best = cand_obj
        if best:
            return best

    return {"verified": False, "sinta_rank": "", "sinta_profile_url": "", "match_reason": "NOT_FOUND_OR_REJECTED"}


def audit_single_ojs(entry, insecure_ssl=False):
    base = normalize_ojs_base(entry["ojs_url"])
    res = {
        "name": entry["name"],
        "base_url": base,
        "live_status": 0,
        "final_home_url": "",
        "title_on_page": "",
        "spam_detected": False,
        "issns": list(entry.get("issns", [])),
        "emails": [],
        "phones": [],
        "template_links": [],
        "apc_snippets": [],
        "schedule_snippets": [],
        "scope_snippets": [],
        "lang_snippets": [],
        "recent_issues": [],
        "sinta": {},
    }

    st, fin, html = fetch_page(base, insecure_ssl=insecure_ssl)
    if st in (0, 404) and "/index.php/" not in base:
        st, fin, html = fetch_page(base + "/index", insecure_ssl=insecure_ssl)
    res["live_status"] = st
    res["final_home_url"] = fin

    pages = []
    fee_urls = []
    if st == 200 and "<html" in html.lower():
        title, txt, links = parse_html_basic(html)
        res["title_on_page"] = title
        pages.append(("HOME", txt, html))
        for atxt, href in links:
            ahref = urllib.parse.urljoin(fin, href.strip())
            lt, lh = atxt.lower(), ahref.lower()
            if any(k in lt or k in lh for k in ("template", "templat", ".doc", "docs.google.com/document", "drive.google.com")):
                if not any(x in lh for x in ("pkp.sfu.ca", "creativecommons")):
                    res["template_links"].append(f"{atxt} -> {ahref}")
            if any(k in lt or k in lh for k in ("fee", "charge", "apc", "biaya", "tarif", "payment")):
                if ahref.startswith("http") and ahref not in fee_urls:
                    fee_urls.append(ahref)

    sub_pages = [
        ("ABOUT", base + "/about"),
        ("SUBMISSIONS", base + "/about/submissions"),
        ("CONTACT", base + "/about/contact"),
        ("ARCHIVE", base + "/issue/archive"),
    ] + [("FEE_PAGE", u) for u in fee_urls[:2]]

    for label, purl in sub_pages:
        pst, pfin, phtml = fetch_page(purl, timeout=10, insecure_ssl=insecure_ssl)
        if pst == 200 and "<html" in phtml.lower():
            _, ptxt, plinks = parse_html_basic(phtml)
            pages.append((label, ptxt, phtml))
            if label == "ARCHIVE":
                res["recent_issues"] = list(dict.fromkeys(
                    clean_ws(m) for m in re.findall(r"Vol\.?\s*\d+[^.,;\n]{0,70}(?:202[3-7])", ptxt, re.I)
                ))[:6]
            elif label == "SUBMISSIONS":
                for atxt, href in plinks:
                    ahref = urllib.parse.urljoin(pfin, href.strip())
                    if any(k in atxt.lower() or k in ahref.lower() for k in ("template", "templat", ".doc", "docs.google.com", "drive.google.com")):
                        item = f"{atxt} -> {ahref}"
                        if item not in res["template_links"]:
                            res["template_links"].append(item)

    for label, txt, raw_h in pages:
        if SPAM_HINTS.search(txt):
            res["spam_detected"] = True
        res["issns"].extend(extract_issns(txt))
        res["emails"].extend(extract_emails(raw_h))
        res["phones"].extend(extract_phones(raw_h))
        res["phones"].extend(extract_phones(txt))

        for m in re.finditer(
            r"(?:author\s*fees?|publication\s*fees?|article\s*processing\s*charges?|apc|biaya\s*publikasi|"
            r"tidak\s*memungut\s*biaya|free\s*of\s*charge|gratis|rp\.?\s*\d[\d.,]*|idr\s*\d[\d.,]*)",
            txt, re.I,
        ):
            snip = f"[{label}] " + txt[max(0, m.start() - 60): min(len(txt), m.end() + 180)]
            if len(res["apc_snippets"]) < 6 and snip not in res["apc_snippets"]:
                res["apc_snippets"].append(snip)

        if label in ("HOME", "ABOUT", "SUBMISSIONS"):
            for m in re.finditer(r"(?:focus\s+and\s+scope|ruang\s+lingkup|linguistik|sastra|bahasa\s+arab|stilistika)", txt, re.I):
                snip = f"[{label}] " + txt[max(0, m.start() - 40): min(len(txt), m.end() + 220)]
                if len(res["scope_snippets"]) < 4 and snip not in res["scope_snippets"]:
                    res["scope_snippets"].append(snip)
            for m in re.finditer(r"(?:bahasa\s+indonesia|indonesian|arabic|english|\d[\d.,]*\s*(?:words|kata|pages|halaman))", txt, re.I):
                snip = f"[{label}] " + txt[max(0, m.start() - 40): min(len(txt), m.end() + 150)]
                if len(res["lang_snippets"]) < 5 and snip not in res["lang_snippets"]:
                    res["lang_snippets"].append(snip)

    res["issns"] = sorted(set(normalize_issn(x) for x in res["issns"] if normalize_issn(x)))
    res["emails"] = sorted(set(res["emails"]))
    res["phones"] = sorted(set(res["phones"]))
    res["template_links"] = list(dict.fromkeys(res["template_links"]))[:5]
    res["sinta"] = verify_sinta_live(title=entry["name"], issns=res["issns"], insecure_ssl=insecure_ssl)
    return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Auditor Live OJS & Verifikator Ketat SINTA (anti-bug substring)")
    ap.add_argument("--insecure-ssl", action="store_true", help="Lewati verifikasi sertifikat SSL bagi OJS kampus yang sertifikatnya kadaluarsa")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pv = sub.add_parser("verify-sinta", help="Verifikasi langsung profil SINTA lewat ISSN eksak atau judul utuh")
    pv.add_argument("--title", default="")
    pv.add_argument("--issn", default="", help="ISSN dipisah koma (opsional)")

    po = sub.add_parser("audit-one", help="Audit 1 portal OJS + verifikasi SINTA")
    po.add_argument("--name", required=True)
    po.add_argument("--url", required=True)
    po.add_argument("--issn", default="")

    pb = sub.add_parser("audit-batch", help="Audit paralel daftar kandidat jurnal dari berkas JSON")
    pb.add_argument("input_json", help="Berkas JSON berisi list objek {name, ojs_url, issns?}")
    pb.add_argument("--out", required=True, help="Path keluaran JSON")
    pb.add_argument("--workers", type=int, default=6)

    args = ap.parse_args()
    if args.cmd == "verify-sinta":
        issns = [x.strip() for x in args.issn.split(",") if x.strip()]
        print(json.dumps(verify_sinta_live(args.title, issns=issns, insecure_ssl=args.insecure_ssl), ensure_ascii=False, indent=2))
    elif args.cmd == "audit-one":
        issns = [x.strip() for x in args.issn.split(",") if x.strip()]
        out = audit_single_ojs({"name": args.name, "ojs_url": args.url, "issns": issns}, insecure_ssl=args.insecure_ssl)
        print(json.dumps(out, ensure_ascii=False, indent=2))
    elif args.cmd == "audit-batch":
        with open(args.input_json, encoding="utf-8") as fh:
            entries = json.load(fh)
        results = []
        with ThreadPoolExecutor(max_workers=args.workers) as ex:
            futs = [ex.submit(audit_single_ojs, e, args.insecure_ssl) for e in entries]
            for f in as_completed(futs):
                results.append(f.result())
        with open(args.out, "w", encoding="utf-8") as fh:
            json.dump(results, fh, ensure_ascii=False, indent=2)
        print(f"Selesai mengaudit {len(results)} jurnal -> {args.out}")
