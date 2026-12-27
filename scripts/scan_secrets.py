#!/usr/bin/env python3
"""Reject credentials and private paths. Fran's public contact email and phone are allowed
because they are printed on her public CV PDFs and on the site, as requested."""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PUBLIC_EMAILS = {"francieli.francoo@gmail.com"}

PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}")),
    ("private-key", re.compile(r"-----BEGIN (?:RSA |OPENSSH |EC )?PRIVATE KEY-----")),
    ("aws-access-key", re.compile(r"\bAKIA[0-9A-Z]{16}\b")),
    ("github-token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b|\bghp_[A-Za-z0-9]{20,}\b")),
    ("herenow-key", re.compile(r"\bhnk_[A-Za-z0-9_\-]{8,}\b")),
    ("generic-secret", re.compile(r"(?i)(api[_-]?key|secret|token|password)\s*[:=]\s*['\"][A-Za-z0-9_\-]{12,}")),
    ("internal-path", re.compile(r"/workspace/|/home/box|/cursor/stores")),
]
SKIP_DIRS = {".git", "dist", "__pycache__"}
BINARY = {".png", ".webp", ".ico", ".pdf", ".jpg", ".jpeg"}


def main() -> None:
    failures = []
    for path in sorted(ROOT.rglob("*")):
        if not path.is_file() or any(p in SKIP_DIRS for p in path.relative_to(ROOT).parts):
            continue
        rel = path.relative_to(ROOT).as_posix()
        if path.name.startswith(".env") or path.suffix in {".key", ".pem"}:
            failures.append(f"{rel}: secret file")
            continue
        if path.suffix.lower() in BINARY:
            continue
        text = path.read_text(encoding="utf-8", errors="ignore")
        for label, pattern in PATTERNS:
            if label == "internal-path" and rel == "scripts/scan_secrets.py":
                continue
            for m in pattern.finditer(text):
                if label == "email" and m.group(0) in PUBLIC_EMAILS:
                    continue
                shown = m.group(0)[:40] if label in ("email", "internal-path") else ""
                failures.append(f"{rel}: {label} {shown}".rstrip())
    if failures:
        print("\n".join(failures), file=sys.stderr)
        raise SystemExit(f"{len(failures)} secret or private hit(s)")
    print("secret scan passed")


if __name__ == "__main__":
    main()
