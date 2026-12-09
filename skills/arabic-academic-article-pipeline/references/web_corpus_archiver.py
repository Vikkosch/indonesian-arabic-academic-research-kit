#!/usr/bin/env python3
"""
web_corpus_archiver.py - Utilitas Pengarsipan Legal Sumber Korpus Web
(HTML Mentah + SHA-256 + HTML Arsip Bersih RTL/LTR + PDF Luring via Edge/Chrome Headless
+ Verifikasi Paritas 3-Arah: web/archive == txt == docx).

Catatan Kepatuhan Etika:
  Skrip ini HANYA mengarsipkan laman web publik yang dapat diakses legal (HTTP 200).
  Skrip TIDAK membobol paywall, WAF, Cloudflare, atau CAPTCHA. Jika akses ditolak
  (HTTP 403/429/503), laporkan secara jujur dan cari arsip terbuka sah lainnya.

Penggunaan CLI:
  python web_corpus_archiver.py archive "https://example.org/artikel" --out-dir "arsip" --slug "KOR-01" --lang ar
  python web_corpus_archiver.py parity --txt "korpus.txt" --docx "korpus.docx" --archive-html "arsip/KOR-01_clean.html"
"""

import argparse
import datetime
import hashlib
import html
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request

USER_AGENT = "IndonesianArabicAcademicResearchKit/2.0 (Legal Web Corpus Archiver)"
EDGE_CANDIDATES = [
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
]


def find_browser():
    for p in EDGE_CANDIDATES:
        if os.path.isfile(p):
            return p
    for name in ("msedge", "google-chrome", "chromium", "chromium-browser"):
        found = shutil.which(name)
        if found:
            return found
    return None


def strip_html_to_paragraphs(raw_html):
    cleaned = re.sub(r"(?is)<(script|style|nav|header|footer|aside|noscript)[^>]*>.*?</\1>", " ", raw_html)
    paras = re.findall(r"(?is)<p[^>]*>(.*?)</p>", cleaned)
    out = []
    for p in paras:
        txt = html.unescape(re.sub(r"<[^>]+>", " ", p))
        txt = re.sub(r"\s+", " ", txt).strip()
        if len(txt) >= 15:
            out.append(txt)
    return out


def archive_url(url, out_dir, slug, lang="ar", render_pdf=True):
    os.makedirs(out_dir, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "text/html,application/xhtml+xml"})
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            status = resp.status
            raw_bytes = resp.read(2_500_000)
    except urllib.error.HTTPError as he:
        print(f"BLOCKED/HTTP_ERROR: {he.code} pada {url} (tidak dibypass; gunakan sumber terbuka lain).", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"ERROR koneksi pada {url}: {exc}", file=sys.stderr)
        return 2

    sha256 = hashlib.sha256(raw_bytes).hexdigest()
    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()
    raw_path = os.path.join(out_dir, f"{slug}_raw.html")
    with open(raw_path, "wb") as fh:
        fh.write(raw_bytes)

    raw_text = raw_bytes.decode("utf-8", errors="replace")
    paras = strip_html_to_paragraphs(raw_text)
    txt_path = os.path.join(out_dir, f"{slug}_extracted.txt")
    with open(txt_path, "w", encoding="utf-8") as fh:
        fh.write("\n\n".join(paras))

    direction = "rtl" if lang.lower().startswith("ar") else "ltr"
    clean_html = (
        f'<!DOCTYPE html><html lang="{html.escape(lang)}" dir="{direction}"><head><meta charset="utf-8">'
        f"<title>{html.escape(slug)}</title>"
        "<style>body{font-family:'Times New Roman',serif;max-width:760px;margin:24px auto;line-height:1.7;color:#000}"
        ".meta{border:1px solid #000;padding:10px;font-size:12px;direction:ltr;margin-bottom:18px;background:#f8f8f8}</style>"
        "</head><body>"
        f'<div class="meta"><strong>Archive ID:</strong> {html.escape(slug)}<br>'
        f"<strong>Source URL:</strong> {html.escape(url)}<br>"
        f"<strong>Fetched UTC:</strong> {html.escape(now_iso)}<br>"
        f"<strong>Raw HTML SHA-256:</strong> {sha256}</div>"
        + "".join(f"<p>{html.escape(p)}</p>" for p in paras)
        + "</body></html>"
    )
    clean_path = os.path.join(out_dir, f"{slug}_clean.html")
    with open(clean_path, "w", encoding="utf-8") as fh:
        fh.write(clean_html)

    pdf_path = ""
    if render_pdf:
        browser = find_browser()
        if browser:
            pdf_path = os.path.abspath(os.path.join(out_dir, f"{slug}_archive.pdf"))
            file_uri = "file:///" + os.path.abspath(clean_path).replace("\\", "/")
            subprocess.run(
                [browser, "--headless=new", "--disable-gpu", f"--print-to-pdf={pdf_path}", file_uri],
                capture_output=True,
                timeout=45,
            )

    print(f"=== ARSIP KORPUS WEB SELESAI ({slug}) ===")
    print(f"  HTTP={status} | SHA-256={sha256[:16]}... | Paragraf diekstrak={len(paras)}")
    print(f"  Raw HTML   : {raw_path}")
    print(f"  Clean HTML : {clean_path}")
    print(f"  Plain TXT  : {txt_path}")
    print(f"  Offline PDF: {pdf_path if pdf_path and os.path.isfile(pdf_path) else '(browser headless tidak ditemukan / dilewati)'}")
    return 0


def check_parity(txt_path, docx_path=None, archive_html=None):
    def _norm(s):
        return re.sub(r"\s+", " ", s or "").strip()

    with open(txt_path, encoding="utf-8") as fh:
        txt_paras = [_norm(p) for p in fh.read().splitlines() if _norm(p)]

    print("=== VERIFIKASI PARITAS KORPUS (TXT vs ARCHIVE vs DOCX) ===")
    print(f"  TXT ({txt_path}): {len(txt_paras)} paragraf non-kosong")
    ok = True

    if archive_html:
        with open(archive_html, encoding="utf-8") as fh:
            arch_paras = [_norm(p) for p in strip_html_to_paragraphs(fh.read())]
        missing_arch = [i + 1 for i, p in enumerate(txt_paras) if p not in arch_paras]
        print(f"  Archive HTML ({archive_html}): {len(arch_paras)} paragraf | TXT tak ditemukan di HTML={len(missing_arch)}")
        if missing_arch:
            ok = False

    if docx_path:
        from docx import Document
        from docx.oxml.ns import qn

        doc = Document(docx_path)
        docx_paras = [_norm("".join(t.text or "" for t in p._p.iter(qn("w:t")))) for p in doc.paragraphs]
        docx_set = {p for p in docx_paras if p}
        missing_docx = [i + 1 for i, p in enumerate(txt_paras) if p not in docx_set]
        print(f"  DOCX ({docx_path}): {len(docx_set)} paragraf unik | TXT tak ditemukan di DOCX={len(missing_docx)}")
        if missing_docx:
            ok = False

    print(f"  HASIL PARITAS: {'PASS' if ok else 'FAIL'}")
    return 0 if ok else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pengarsip korpus web legal (HTML + SHA-256 + PDF luring + cek paritas)")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pa = sub.add_parser("archive", help="Arsipkan satu URL terbuka legal")
    pa.add_argument("url")
    pa.add_argument("--out-dir", required=True)
    pa.add_argument("--slug", required=True)
    pa.add_argument("--lang", default="ar")
    pa.add_argument("--no-pdf", action="store_true")

    pp = sub.add_parser("parity", help="Verifikasi paritas paragraf TXT vs Archive HTML vs DOCX")
    pp.add_argument("--txt", required=True)
    pp.add_argument("--docx", default=None)
    pp.add_argument("--archive-html", default=None)

    args = ap.parse_args()
    if args.cmd == "archive":
        sys.exit(archive_url(args.url, args.out_dir, args.slug, lang=args.lang, render_pdf=not args.no_pdf))
    elif args.cmd == "parity":
        sys.exit(check_parity(args.txt, docx_path=args.docx, archive_html=args.archive_html))
