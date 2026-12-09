#!/usr/bin/env python3
"""
ai_context_bundler.py - Pemaket Referensi <= 20 Berkas untuk Batas Unggah/Audit Asisten AI.

Menyelesaikan kendala nyata peneliti yang memiliki 30-60+ berkas referensi fisik (termasuk
kamus/kitab raksasa 500-3.000 halaman >30 MB) sementara platform asisten AI membatasi unggahan
maksimal 20 berkas dan ~25-50 MB per berkas:
  1. TIER 1 (Standalone) : buku teori & metodologi inti (tetap utuh 1 berkas per buku).
  2. TIER 2 (Merged PDF) : artikel jurnal pendek (<= max_article_pages) digabung ke bundel
                           ber-bookmark agar tidak melebihi batas ukuran MB per bundel.
  3. TIER 3 (Dossier)    : kitab/kamus raksasa (> giant_pages halaman atau > max_mb MB) ditandai
                           untuk dibuatkan dosir halaman lema sasaran saja (zero token waste).

Penggunaan CLI:
  python ai_context_bundler.py plan "path/references" --max-slots 16 --max-mb 22
  python ai_context_bundler.py build "path/references" --out-dir "path/paket_ai_20" --max-mb 22
"""

import argparse
import math
import os
import sys


def inspect_folder(ref_dir, article_max_pages=45, giant_pages=400, giant_mb=25.0):
    try:
        import pymupdf
    except ImportError:
        pymupdf = None

    items = []
    for fn in sorted(os.listdir(ref_dir)):
        full = os.path.join(ref_dir, fn)
        if not os.path.isfile(full) or fn.startswith("~$"):
            continue
        ext = os.path.splitext(fn)[1].lower()
        if ext in (".bak", ".tmp"):
            continue
        mb = os.path.getsize(full) / (1024 * 1024)
        pages = None
        if ext == ".pdf" and pymupdf is not None:
            try:
                doc = pymupdf.open(full)
                pages = len(doc)
                doc.close()
            except Exception:
                pages = -1
        if ext in (".ris", ".bib"):
            tier = "METADATA"
        elif ext == ".pdf" and ((pages is not None and pages > giant_pages) or mb > giant_mb):
            tier = "GIANT_LEXICON_DOSSIER"
        elif ext == ".pdf" and pages is not None and 0 < pages <= article_max_pages and mb <= 12.0:
            tier = "MERGE_ARTICLE"
        else:
            tier = "STANDALONE"
        items.append({"name": fn, "path": full, "ext": ext, "mb": mb, "pages": pages, "tier": tier})
    return items


def group_merge_bundles(articles, max_mb=22.0, max_pages_per_bundle=250):
    bundles = []
    cur, cur_mb, cur_p = [], 0.0, 0
    for it in articles:
        p = it["pages"] or 15
        if cur and (cur_mb + it["mb"] > max_mb or cur_p + p > max_pages_per_bundle):
            bundles.append(cur)
            cur, cur_mb, cur_p = [], 0.0, 0
        cur.append(it)
        cur_mb += it["mb"]
        cur_p += p
    if cur:
        bundles.append(cur)
    return bundles


def cmd_plan(ref_dir, max_slots=16, max_mb=22.0):
    items = inspect_folder(ref_dir)
    standalone = [i for i in items if i["tier"] == "STANDALONE"]
    articles = [i for i in items if i["tier"] == "MERGE_ARTICLE"]
    giants = [i for i in items if i["tier"] == "GIANT_LEXICON_DOSSIER"]
    meta = [i for i in items if i["tier"] == "METADATA"]
    bundles = group_merge_bundles(articles, max_mb=max_mb)

    total_slots = len(standalone) + len(bundles) + (1 if giants else 0) + (1 if meta else 0)
    print(f"=== RENCANA KEMASAN KONTEKS AI (<= {max_slots} SLOT): {ref_dir} ===")
    print(f"  Total berkas sumber      : {len(items)}")
    print(f"  1. Standalone (buku inti): {len(standalone)} slot")
    for it in standalone:
        print(f"     - {it['name']} ({it['mb']:.1f} MB, p={it['pages']})")
    print(f"  2. Artikel di-merge      : {len(articles)} PDF -> {len(bundles)} bundel (maks {max_mb} MB/bundel)")
    for idx, grp in enumerate(bundles, 1):
        tot_mb = sum(x["mb"] for x in grp)
        tot_p = sum(x["pages"] or 0 for x in grp)
        print(f"     - BUNDLE_ARTIKEL_{idx:02d}.pdf ({len(grp)} artikel, {tot_p} hlm, {tot_mb:.1f} MB)")
    print(f"  3. Kitab/Kamus Raksasa   : {len(giants)} berkas -> sarankan 1 DOSIR lema sasaran")
    for it in giants:
        print(f"     - {it['name']} ({it['mb']:.1f} MB, p={it['pages']})")
    print(f"  4. Master Metadata       : {[m['name'] for m in meta]} (1 slot .bib)")
    print(f"  ESTIMASI TOTAL SLOT      : {total_slots} berkas ({'LOLOS' if total_slots <= max_slots else 'PERLU PENGGABUNGAN TAMBAHAN'})")


def cmd_build(ref_dir, out_dir, max_mb=22.0):
    try:
        import pymupdf
    except ImportError:
        print("ERROR: Subperintah build memerlukan pymupdf (pip install pymupdf).", file=sys.stderr)
        sys.exit(2)

    os.makedirs(out_dir, exist_ok=True)
    items = inspect_folder(ref_dir)
    articles = [i for i in items if i["tier"] == "MERGE_ARTICLE"]
    bundles = group_merge_bundles(articles, max_mb=max_mb)
    manifest_lines = ["# MANIFEST PAKET KONTEKS AI\n"]

    for idx, grp in enumerate(bundles, 1):
        out_pdf = os.path.join(out_dir, f"BUNDLE_ARTIKEL_{idx:02d}.pdf")
        merged = pymupdf.open()
        toc = []
        cur_page = 1
        manifest_lines.append(f"## BUNDLE_ARTIKEL_{idx:02d}.pdf\n")
        for it in grp:
            src = pymupdf.open(it["path"])
            toc.append([1, it["name"], cur_page])
            merged.insert_pdf(src)
            manifest_lines.append(f"- hlm. {cur_page}-{cur_page + len(src) - 1}: {it['name']}\n")
            cur_page += len(src)
            src.close()
        merged.set_toc(toc)
        merged.save(out_pdf, deflate=True, garbage=3)
        merged.close()
        print(f"  Dibuat: {out_pdf} ({len(grp)} artikel, {cur_page - 1} hlm)")

    manifest_path = os.path.join(out_dir, "MANIFEST_BUNDLES.md")
    with open(manifest_path, "w", encoding="utf-8") as fh:
        fh.writelines(manifest_lines)
    print(f"  Manifest disimpan ke: {manifest_path}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Pemaket referensi <=20 berkas untuk asisten AI")
    sub = ap.add_subparsers(dest="cmd", required=True)

    pp = sub.add_parser("plan", help="Rencanakan pembagian slot standalone / merge / dossier")
    pp.add_argument("ref_dir")
    pp.add_argument("--max-slots", type=int, default=16)
    pp.add_argument("--max-mb", type=float, default=22.0)

    pb = sub.add_parser("build", help="Gabungkan bundel PDF artikel ber-bookmark + manifest")
    pb.add_argument("ref_dir")
    pb.add_argument("--out-dir", required=True)
    pb.add_argument("--max-mb", type=float, default=22.0)

    args = ap.parse_args()
    if args.cmd == "plan":
        cmd_plan(args.ref_dir, max_slots=args.max_slots, max_mb=args.max_mb)
    elif args.cmd == "build":
        cmd_build(args.ref_dir, args.out_dir, max_mb=args.max_mb)
