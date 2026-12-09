#!/usr/bin/env python3
"""
validate_plugin_kit.py - Validator Integritas Paket Plugin `indonesian-arabic-academic-research-kit`.

Atribusi Lisensi (MIT):
  Konsep validasi paritas paket, frontmatter, tautan, sintaks Python, dan kebersihan rilis
  diadaptasi dari `humanizer/scripts/validate-package.py` — Copyright (c) 2025 Siqi Chen (MIT)
  serta `avoid-ai-writing/scripts/validate-openai-plugin.py` — Copyright (c) 2026 Conor Bronsdon (MIT).

Pemeriksaan Wajib:
  1. Validitas JSON pada plugin.json dan seluruh examples/**/*.json.
  2. Paritas versi lintas plugin.json <-> README.md <-> CHANGELOG.md <-> rules/AGENTS.md.
  3. Validitas frontmatter & kecocokan nama folder/berkas pada seluruh skills/*/SKILL.md & agents/*.md.
  4. Sinkronisasi daftar seluruh skills dan agents pada README.md.
  5. Integritas seluruh tautan relatif Markdown di README.md, rules/, skills/, agents/, examples/.
  6. Kelulusan kompilasi sintaks (`ast.parse`) seluruh skrip .py di skills/, scripts/, dan tests/.
  7. Penjaga keamanan & privasi: memastikan .gitignore mengecualikan .temp/ & .outer-references/,
     serta tidak ada kebocoran jalur/identitas pribadi atau .env pada berkas publik paket.

Exit Code: 0 = PASS (0 galat), 1 = FAIL.
"""

import ast
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKIP_DIRS = {".git", ".temp", ".outer-references", "__pycache__", "scratch"}
LINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+?)(?:#[^)]+)?\)")
SECRET_TOKEN_RE = re.compile(
    r"(?:ghp_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|AIza[0-9A-Za-z\-_]{35}"
    r"|sk-[A-Za-z0-9]{20,}|BEGIN\s+(?:RSA\s+|OPENSSH\s+|EC\s+)?PRIVATE\s+KEY)"
)
USER_HOME_PATH_RE = re.compile(
    r"(?:[A-Za-z]:[\\/]+Users[\\/]+|/(?:Users|home)/)"
    r"(?!(?:<[^>]+>|user|username|nama|peneliti|researcher|example|yourname|your-name|placeholder)(?:[\\/\s\"'`]|$))"
    r"[A-Za-z0-9._\-]{2,}",
    re.I,
)
PRIVATE_EMAIL_RE = re.compile(
    r"\b[A-Za-z0-9._%+\-]+@"
    r"(?!users\.noreply\.github\.com\b|example\.[A-Za-z]{2,}\b|kampus\.ac\.id\b"
    r"|univ\.ac\.id\b|university\.edu\b|domain\.[A-Za-z]{2,}\b|institusi\.[A-Za-z]{2,}\b"
    r"|email\.[A-Za-z]{2,}\b|placeholder\.[A-Za-z]{2,}\b)"
    r"[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b",
    re.I,
)


def _check_privacy_leaks(text, rel, errors, extra_re=None):
    if SECRET_TOKEN_RE.search(text):
        errors.append(f"Indikasi kebocoran token/kunci rahasia pada {rel}")
    if USER_HOME_PATH_RE.search(text):
        errors.append(f"Indikasi kebocoran jalur direktori pengguna lokal pada {rel}")
    if PRIVATE_EMAIL_RE.search(text):
        errors.append(f"Indikasi alamat email non-placeholder pada {rel}")
    if extra_re is not None and extra_re.search(text):
        errors.append(f"Indikasi kebocoran pola privat (PLUGIN_PRIVATE_PATTERNS) pada {rel}")


def parse_frontmatter(md_text):
    m = re.match(r"^---\r?\n(.*?)\r?\n---", md_text, re.S)
    if not m:
        return None
    block = m.group(1)
    data = {}
    cur_key = None
    for ln in block.splitlines():
        km = re.match(r"^([A-Za-z0-9_\-]+):\s*(.*)$", ln)
        if km:
            cur_key = km.group(1)
            data[cur_key] = km.group(2).strip()
        elif cur_key and ln.startswith((" ", "\t")):
            data[cur_key] = (data[cur_key] + " " + ln.strip()).strip()
    return data


def main():
    errors = []
    warnings = []

    # 1. Cek plugin.json & berkas wajib root
    pjson_path = os.path.join(ROOT, "plugin.json")
    is_git_repo = os.path.isdir(os.path.join(ROOT, ".git"))
    req_files = ["plugin.json", "README.md", "CHANGELOG.md", "LICENSE", "THIRD_PARTY_NOTICES.md", "rules/AGENTS.md"]
    if is_git_repo:
        req_files.append(".gitignore")
    for req in req_files:
        if not os.path.isfile(os.path.join(ROOT, req)):
            errors.append(f"Berkas wajib hilang: {req}")

    with open(pjson_path, encoding="utf-8") as fh:
        pjson = json.load(fh)
    version = pjson.get("version", "")
    for field in ("name", "displayName", "version", "license", "description", "keywords", "suggestedPrompts"):
        if not pjson.get(field):
            errors.append(f"plugin.json kehilangan field wajib: {field}")

    # 2. Paritas versi lintas berkas
    readme_txt = open(os.path.join(ROOT, "README.md"), encoding="utf-8").read()
    changelog_txt = open(os.path.join(ROOT, "CHANGELOG.md"), encoding="utf-8").read()
    agents_rule_txt = open(os.path.join(ROOT, "rules", "AGENTS.md"), encoding="utf-8").read()
    if version not in readme_txt:
        errors.append(f"Versi {version} di plugin.json tidak tercantum di README.md")
    if f"[{version}]" not in changelog_txt:
        errors.append(f"Versi [{version}] tidak ditemukan di CHANGELOG.md")
    if version not in agents_rule_txt:
        warnings.append(f"Versi {version} belum disebut di judul rules/AGENTS.md")

    # 3. Cek .gitignore (pada repo Git) atau pastikan tidak ada artefak privat pada salinan terpasang
    gi_path = os.path.join(ROOT, ".gitignore")
    if os.path.isfile(gi_path):
        gi = open(gi_path, encoding="utf-8").read()
        for pat in (".temp/", ".outer-references/", ".env"):
            if pat not in gi:
                errors.append(f".gitignore wajib memuat aturan pengecualian: {pat}")
    elif not is_git_repo:
        for forbidden_item in (".temp", ".outer-references", ".env", ".env.local"):
            if os.path.exists(os.path.join(ROOT, forbidden_item)):
                errors.append(f"Artefak lokal/privat tidak boleh ada pada instalasi plugin: {forbidden_item}")

    # 4. Cek seluruh skills/*/SKILL.md
    skills_dir = os.path.join(ROOT, "skills")
    skill_names = []
    for d in sorted(os.listdir(skills_dir)):
        sdir = os.path.join(skills_dir, d)
        if not os.path.isdir(sdir):
            continue
        sm = os.path.join(sdir, "SKILL.md")
        if not os.path.isfile(sm):
            errors.append(f"Folder skill tanpa SKILL.md: skills/{d}")
            continue
        fm = parse_frontmatter(open(sm, encoding="utf-8").read())
        if not fm:
            errors.append(f"Frontmatter YAML hilang pada skills/{d}/SKILL.md")
            continue
        sname = fm.get("name", "")
        if sname != d:
            errors.append(f"Nama frontmatter ({sname!r}) != nama folder ({d!r}) pada skills/{d}/SKILL.md")
        if not fm.get("description"):
            errors.append(f"description kosong pada skills/{d}/SKILL.md")
        skill_names.append(sname)
        if sname not in readme_txt:
            errors.append(f"Skill {sname!r} belum tercantum di README.md")

    # 5. Cek seluruh agents/*.md
    agents_dir = os.path.join(ROOT, "agents")
    agent_names = []
    for fn in sorted(os.listdir(agents_dir)):
        if not fn.endswith(".md"):
            continue
        stem = fn[:-3]
        af = os.path.join(agents_dir, fn)
        fm = parse_frontmatter(open(af, encoding="utf-8").read())
        if not fm:
            errors.append(f"Frontmatter YAML hilang pada agents/{fn}")
            continue
        aname = fm.get("name", "")
        if aname != stem:
            errors.append(f"Nama frontmatter ({aname!r}) != nama berkas ({stem!r}) pada agents/{fn}")
        for req_k in ("description", "subagent", "tools"):
            if not fm.get(req_k):
                errors.append(f"Field {req_k!r} hilang pada agents/{fn}")
        agent_names.append(aname)
        if aname not in readme_txt:
            errors.append(f"Agent {aname!r} belum tercantum di README.md")

    # 6. Validasi JSON di examples/, sintaks Python, tautan relatif Markdown, & anti-leak privasi
    py_count = 0
    json_count = 0
    md_count = 0
    link_count = 0
    extra_pat = os.environ.get("PLUGIN_PRIVATE_PATTERNS", "").strip()
    extra_re = re.compile(extra_pat, re.I) if extra_pat else None

    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in sorted(filenames):
            fp = os.path.join(dirpath, fn)
            rel = os.path.relpath(fp, ROOT)
            if os.path.islink(fp):
                errors.append(f"Symlink dilarang pada paket publik: {rel}")
            if fn.startswith(".env"):
                continue  # .env.local diabaikan oleh .gitignore, bukan bagian paket publik
            if fn.endswith(".json"):
                json_count += 1
                try:
                    raw_j = open(fp, encoding="utf-8").read()
                    json.loads(raw_j)
                    _check_privacy_leaks(raw_j, rel, errors, extra_re)
                except Exception as exc:
                    errors.append(f"JSON tidak valid pada {rel}: {exc}")
            elif fn.endswith(".py"):
                py_count += 1
                src = open(fp, encoding="utf-8").read()
                try:
                    ast.parse(src, filename=rel)
                except SyntaxError as exc:
                    errors.append(f"SyntaxError Python pada {rel}: {exc}")
                _check_privacy_leaks(src, rel, errors, extra_re)
            elif fn.endswith(".md"):
                md_count += 1
                txt = open(fp, encoding="utf-8").read()
                _check_privacy_leaks(txt, rel, errors, extra_re)
                # Hapus fenced code blocks sebelum memeriksa tautan relatif
                no_code = re.sub(r"```.*?```", "", txt, flags=re.S)
                for m in LINK_RE.finditer(no_code):
                    tgt = m.group(1).strip()
                    if not tgt or tgt.startswith(("http://", "https://", "mailto:", "file://", "#")):
                        continue
                    link_count += 1
                    resolved = os.path.normpath(os.path.join(dirpath, tgt))
                    if not os.path.exists(resolved):
                        errors.append(f"Tautan putus pada {rel} -> {tgt!r}")

    print("=== VALIDASI PAKET PLUGIN (validate_plugin_kit.py) ===")
    print(f"  Plugin   : {pjson.get('name')} v{version} ({pjson.get('license')})")
    print(f"  Skills   : {len(skill_names)} -> {skill_names}")
    print(f"  Agents   : {len(agent_names)} -> {agent_names}")
    print(f"  Checked  : {py_count} skrip Python | {json_count} JSON | {md_count} Markdown | {link_count} tautan relatif")
    print(f"  Warnings : {len(warnings)}")
    for w in warnings:
        print(f"    [WARN] {w}")
    print(f"  Errors   : {len(errors)}")
    for e in errors:
        print(f"    [FAIL] {e}")
    if not errors:
        print("  STATUS   : PASS (100% integritas paket bersih).")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
