#!/usr/bin/env python3
"""Check the SEO, AI-indexing, security and content contract of the built site."""
from __future__ import annotations

import hashlib
import base64
import json
import re
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = json.loads((ROOT / "content" / "site.json").read_text(encoding="utf-8"))
HOST = SITE["canonicalHost"].rstrip("/")
PROBLEMS: list[str] = []


def bad(msg: str) -> None:
    PROBLEMS.append(msg)


def build(env: str, out: Path) -> None:
    subprocess.check_call([sys.executable, str(ROOT / "scripts" / "build.py"), "--env", env, "--out", str(out)], cwd=ROOT)


def check_prod(out: Path) -> None:
    for f in ("index.html", "pt-br/index.html", "privacy/index.html", "pt-br/privacidade/index.html", "404.html",
              "robots.txt", "sitemap.xml", "llms.txt", "llms-full.txt", "favicon.ico", "apple-touch-icon.png",
              "assets/francieli-rosa-franco-cv-en.pdf", "assets/francieli-rosa-franco-cv-pt-br.pdf"):
        if not (out / f).is_file():
            bad(f"missing {f}")
    robots = (out / "robots.txt").read_text(encoding="utf-8")
    if "Disallow: /" in robots:
        bad("prod robots.txt disallows crawling")
    if f"Sitemap: {HOST}/sitemap.xml" not in robots:
        bad("robots.txt missing Sitemap line")
    for bot in ("Googlebot", "Bingbot", "GPTBot", "OAI-SearchBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "CCBot", "GrokBot", "xAI-SearchBot", "GrokAgent"):
        if f"User-agent: {bot}\nAllow: /" not in robots:
            bad(f"robots.txt missing allow for {bot}")
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9", "xhtml": "http://www.w3.org/1999/xhtml"}
    tree = ET.parse(out / "sitemap.xml")
    locs = [u.find("sm:loc", ns).text for u in tree.findall("sm:url", ns)]
    for p in ("/", "/pt-br/", "/privacy/", "/pt-br/privacidade/"):
        if HOST + p not in locs:
            bad(f"sitemap missing {p}")
    for u in tree.findall("sm:url", ns):
        if u.find("sm:lastmod", ns).text != SITE["updated"]:
            bad("sitemap lastmod mismatch")
        if len(u.findall("xhtml:link", ns)) != 3:
            bad("sitemap hreflang alternates incomplete")
    for name in ("llms.txt", "llms-full.txt"):
        txt = (out / name).read_text(encoding="utf-8")
        for needle in (HOST + "/assets/francieli-rosa-franco-cv-en.pdf", HOST + "/assets/francieli-rosa-franco-cv-pt-br.pdf",
                       "https://www.linkedin.com/in/franfp", "Floor & Decor", "ACE English Malta"):
            if needle not in txt:
                bad(f"{name} missing {needle}")
    for pdf, src in (("francieli-rosa-franco-cv-en.pdf", "cv/francieli-rosa-franco-cv-en.pdf"),
                     ("francieli-rosa-franco-cv-pt-br.pdf", "cv/francieli-rosa-franco-cv-pt-br.pdf")):
        if (out / "assets" / pdf).read_bytes() != (ROOT / "assets" / src).read_bytes():
            bad(f"{pdf} differs from source")
    for page in sorted(out.rglob("*.html")):
        rel = page.relative_to(out).as_posix()
        h = page.read_text(encoding="utf-8")
        m = re.search(r'<meta http-equiv="Content-Security-Policy" content="([^"]+)">', h)
        if not m:
            bad(f"{rel}: no CSP")
        else:
            for attrs, body in re.findall(r"<script([^>]*)>(.*?)</script>", h, re.S):
                if "application/ld+json" in attrs or "src=" in attrs:
                    continue
                digest = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii")
                if f"'sha256-{digest}'" not in m.group(1):
                    bad(f"{rel}: inline script hash missing from CSP")
        for a in re.findall(r'<a\s[^>]*href="https?://[^"]*"[^>]*>', h):
            if 'rel="noopener noreferrer"' not in a:
                bad(f"{rel}: external link without noopener noreferrer: {a[:90]}")
        ld = re.search(r'<script type="application/ld\+json">(.*?)</script>', h, re.S)
        if not ld:
            bad(f"{rel}: no JSON-LD")
        else:
            types = [n.get("@type") for n in json.loads(ld.group(1))["@graph"]]
            if "Person" not in types or "WebSite" not in types:
                bad(f"{rel}: JSON-LD missing Person/WebSite")
        if rel in ("index.html", "pt-br/index.html"):
            if "ProfilePage" not in h:
                bad(f"{rel}: no ProfilePage")
            for lang in ("en", "pt-BR", "x-default"):
                if f'hreflang="{lang}"' not in h:
                    bad(f"{rel}: missing hreflang {lang}")
            if f'<link rel="canonical" href="{HOST}' not in h:
                bad(f"{rel}: canonical not on {HOST}")
            for pdf in ("francieli-rosa-franco-cv-en.pdf", "francieli-rosa-franco-cv-pt-br.pdf"):
                if h.count("/assets/" + pdf) < 2:
                    bad(f"{rel}: CV link {pdf} missing in hero or footer")
            if 'property="og:image"' not in h or 'name="twitter:card"' not in h:
                bad(f"{rel}: missing OG/Twitter tags")
        if 'content="noindex' not in h and rel == "404.html":
            bad("404.html must be noindex")
    for f in sorted(out.rglob("*")):
        if f.suffix.lower() in {".html", ".txt", ".xml", ".webmanifest"}:
            txt = f.read_text(encoding="utf-8")
            if "\u2014" in txt or "—" in txt or "&mdash;" in txt:
                bad(f"{f.relative_to(out)}: em dash")
            if re.search(r"pausa na carreira|career break", txt, re.I):
                bad(f"{f.relative_to(out)}: career break text")
            if re.search(r"\bexpired\b|expirad", txt, re.I):
                bad(f"{f.relative_to(out)}: negative expiry label")
            if "fran-site.example" in txt:
                bad(f"{f.relative_to(out)}: placeholder host")
            if "igorpiovezan" in txt.lower():
                bad(f"{f.relative_to(out)}: reference to igorpiovezan")


def check_preview(out: Path) -> None:
    robots = (out / "robots.txt").read_text(encoding="utf-8")
    if "Disallow: /" not in robots:
        bad("preview robots.txt must disallow")
    if 'content="noindex' not in (out / "index.html").read_text(encoding="utf-8"):
        bad("preview home must be noindex")


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        prod, prev = Path(tmp) / "prod", Path(tmp) / "test"
        build("prod", prod)
        check_prod(prod)
        build("test", prev)
        check_preview(prev)
    if PROBLEMS:
        print("\n".join(PROBLEMS), file=sys.stderr)
        raise SystemExit(f"{len(PROBLEMS)} problem(s)")
    print("site checks passed")


if __name__ == "__main__":
    main()
