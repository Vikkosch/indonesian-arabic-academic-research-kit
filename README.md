# Indonesian–Arabic Academic Research & Manuscript Kit

End-to-end research, Arabic philology, natural Indonesian academic writing (EYD V), open-access literature discovery, Mendeley Cite v3 `.docx` automation, `.ris`/`.bib` auditing, and multi-agent verification plugin.

## Architecture

- **Global Rules (`rules/AGENTS.md`)** — Stage-0 reference reading, anti-hallucination/anti-overclaim/anti-false-argument rules, default non-diacritic profile (with PDF-verified bibliographic exception), structured bold & natural prose rules, `.docx` layout defaults, and explicit technical limitations.
- **Unified Orchestrator + 4 Read-Only Auditors (`agents/*.md`):**
  - `academic-research-orchestrator` — Reads references, proposes qualitative/quantitative/mixed-methods structures, drafts full or section-by-section, and coordinates audits.
  - `primary-theory-verifier` — Verifies PDF monographs per chapter/printed page and conceptual attributions.
  - `arabic-corpus-grammar-auditor` — Audits verbatim Arabic corpora, *sarf/nahwu/i'rab*, translations, and internal consistency.
  - `reference-mendeley-auditor` — Audits `.ris`/`.bib` vs. local PDFs, Mendeley Cite v3 `<w:sdt>` & `MENDELEY_BIBLIOGRAPHY`, and external metadata.
  - `academic-prose-validator` — Final check for structure, EYD V, natural sentence variation, `.docx` layout, metadata hygiene, and Word COM page count.
- **5 Operational Skills (`skills/*/SKILL.md`):**
  - `arabic-academic-article-pipeline` — 7-phase drafting, `.docx` layout standard, metadata sanitizer (`check-meta` / `clean-meta`), and Word COM audit.
  - `open-access-reference-finder` — Legal open-access search (`PDF`/`TXT`/`EPUB`/`DOCX`/`HTML`, 5–10 year window, Indonesian → English → Arabic priority) with verified original abstracts.
  - `third-party-critique-fact-checker` — Multi-source reviewer/AI critique verification and conflict resolution.
  - `mendeley-cite-docx-injector` — Mendeley Cite v3 `<w:sdt>` inspection, institutional author & `suppress-author` fixes, and injection.
  - `bib-ris-reference-auditor` — 1-to-1 file parity, URL pollution removal, CMap visual check protocol, and `.ris`/`.bib`/`.docx` cross-audit.

## Quick Setup

Copy or symlink this folder into your Antigravity plugins directory (`~/.gemini/config/plugins/indonesian-arabic-academic-research-kit`) and enable it in **Customizations**.

Python utilities require `python-docx`, `lxml`, and optionally `pymupdf` (for PDF page/CMap inspection).
