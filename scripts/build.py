#!/usr/bin/env python3
"""Build Francieli Rosa Franco's bilingual static site.

Same methodology as igorpiovezan.com: content/*.json -> static HTML with inline CSS,
hashed CSS-independent assets, sha256 meta CSP, robots/sitemap/llms files.
Usage: python3 scripts/build.py --env prod|test --out dist
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import html
import json
import re
import secrets
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content"
ASSETS = ROOT / "assets"
SRC = ROOT / "src"

BOTS = [
    "*", "Googlebot", "Googlebot-Image", "Bingbot", "DuckDuckBot", "Applebot", "YandexBot",
    "GPTBot", "ChatGPT-User", "OAI-SearchBot", "ClaudeBot", "Claude-User", "Claude-SearchBot",
    "anthropic-ai", "Google-Extended", "Applebot-Extended", "PerplexityBot", "Perplexity-User",
    "meta-externalagent", "Meta-ExternalFetcher", "Amazonbot", "CCBot", "cohere-ai",
    "MistralAI-User", "DeepSeekBot", "Bytespider", "YouBot", "GrokBot", "xAI-SearchBot", "GrokAgent",
]

LOGOS = {
    "mais-trading": ("logos/mais-trading.png", "light", "Mais Trading"),
    "portobello": ("logos/portobello.svg", "light", "Portobello"),
    "portobello-america": ("logos/portobello-america.svg", "dark", "Portobello America"),
    "pointer": ("logos/pointer.svg", "light", "Pointer"),
    "floor-decor": ("logos/floor-decor.svg", "light", "Floor & Decor"),
    "hamburg-sud": ("logos/hamburg-sud.png", "light", "Hamburg Süd"),
    "maersk": ("logos/maersk.svg", "light", "Maersk"),
    "alianca": ("logos/alianca.svg", "light", "Aliança Navegação e Logística"),
    "fgv": ("logos/fgv.svg", "light", "FGV"),
    "estacio": ("logos/estacio.svg", "light", "Estácio"),
    "ufsc": ("logos/ufsc.png", "dark", "UFSC"),
    "ace": ("logos/ace.png", "dark", "ACE English Malta"),
    "univali": ("logos/univali.svg", "light", "Univali"),
    "salesforce": ("logos/tech/salesforce.svg", "light", "Salesforce"),
    "excel": ("logos/tech/microsoft-excel.svg", "light", "Microsoft Excel"),
    "outlook": ("logos/tech/microsoft-outlook.svg", "light", "Microsoft Outlook"),
    "office": ("logos/tech/microsoft-office.svg", "light", "Microsoft Office"),
    "icon-erp": ("logos/tech/icon-erp.svg", "light", "ERP"),
    "icon-siscomex": ("logos/tech/icon-siscomex.svg", "light", "Siscomex"),
    "icon-document": ("logos/tech/icon-document.svg", "light", "Document"),
    "icon-edi": ("logos/tech/icon-edi.svg", "light", "EDI"),
    "icon-booking": ("logos/tech/icon-booking.svg", "light", "Booking"),
    "icon-tracking": ("logos/tech/icon-tracking.svg", "light", "Tracking"),
    "icon-bi": ("logos/tech/icon-bi.svg", "light", "BI"),
    "icon-ai": ("logos/tech/icon-ai.svg", "light", "AI"),
    "linkedin": ("logos/linkedin.svg", "light", "LinkedIn"),
}

SHOW_COMPANIES = [
    {"logo": "mais-trading", "label": {"en": "Mais Trading", "pt-BR": "Mais Trading"}},
    {"logo": "portobello", "label": {"en": "Portobello Grupo", "pt-BR": "Portobello Grupo"}},
    {"logo": "portobello", "label": {"en": "Cerâmica Portobello", "pt-BR": "Cerâmica Portobello"}},
    {"logo": "portobello-america", "label": {"en": "Portobello América", "pt-BR": "Portobello América"}},
    {"logo": "pointer", "label": {"en": "Pointer", "pt-BR": "Pointer"}},
    {"logo": "hamburg-sud", "label": {"en": "Hamburg Süd", "pt-BR": "Hamburg Süd"}},
    {"logo": "maersk", "label": {"en": "Maersk", "pt-BR": "Maersk"}},
    {"logo": "alianca", "label": {"en": "Aliança Navegação e Logística", "pt-BR": "Aliança Navegação e Logística"}},
    {"mono": "IT", "label": {"en": "Interferência Treinamento", "pt-BR": "Interferência Treinamento"}},
]
SHOW_CLIENTS = [
    {"logo": "floor-decor", "label": {"en": "Floor & Decor", "pt-BR": "Floor & Decor"}},
]
SHOW_EDU = [
    {"logo": "fgv", "label": {"en": "FGV", "pt-BR": "FGV"}},
    {"logo": "estacio", "label": {"en": "Estácio", "pt-BR": "Estácio"}},
    {"logo": "univali", "label": {"en": "Univali", "pt-BR": "Univali"}},
    {"logo": "ufsc", "label": {"en": "UFSC", "pt-BR": "UFSC"}},
    {"logo": "ace", "label": {"en": "ACE English Malta", "pt-BR": "ACE English Malta"}},
    {"mono": "II", "label": {"en": "Interferência Informática", "pt-BR": "Interferência Informática"}},
]

SKILL_LOGOS = [
    {"keys": ["salesforce", "crm"], "logo": "salesforce"},
    {"keys": ["mais trading erp", "erp mais trading"], "logo": "mais-trading"},
    {"keys": ["erp"], "logo": "icon-erp"},
    {"keys": ["siscomex"], "logo": "icon-siscomex"},
    {"keys": ["du-e", "bill of lading", "b/l", "vgm"], "logo": "icon-document"},
    {"keys": ["edi"], "logo": "icon-edi"},
    {"keys": ["booking"], "logo": "icon-booking"},
    {"keys": ["track and trace", "rastreamento de contêineres", "container tracking"], "logo": "icon-tracking"},
    {"keys": ["business intelligence", "(bi)", "dashboards", "painéis"], "logo": "icon-bi"},
    {"keys": ["excel"], "logo": "excel"},
    {"keys": ["outlook"], "logo": "outlook"},
    {"keys": ["microsoft office", "pacote office"], "logo": "office"},
    {"keys": ["artificial intelligence", "inteligência artificial"], "logo": "icon-ai"},
]

MENTION_RULES = [
    {"keys": ["Mais Trading"], "logo": "mais-trading", "label": {"en": "Mais Trading", "pt-BR": "Mais Trading"}},
    {"keys": ["Cerâmica Portobello", "Portobello Grupo", "Portobello unit", "unidade Portobello"], "logo": "portobello", "label": {"en": "Portobello", "pt-BR": "Portobello"}},
    {"keys": ["Portobello América", "Portobello America"], "logo": "portobello-america", "label": {"en": "Portobello América", "pt-BR": "Portobello América"}},
    {"keys": ["Pointer"], "logo": "pointer", "label": {"en": "Pointer", "pt-BR": "Pointer"}},
    {"keys": ["Floor & Decor"], "logo": "floor-decor", "label": {"en": "Floor & Decor", "pt-BR": "Floor & Decor"}},
    {"keys": ["Hamburg Süd"], "logo": "hamburg-sud", "label": {"en": "Hamburg Süd", "pt-BR": "Hamburg Süd"}},
    {"keys": ["Maersk"], "logo": "maersk", "label": {"en": "Maersk", "pt-BR": "Maersk"}},
    {"keys": ["Aliança"], "logo": "alianca", "label": {"en": "Aliança", "pt-BR": "Aliança"}},
    {"keys": ["Interferência Treinamento"], "mono": "IT", "label": {"en": "Interferência Treinamento", "pt-BR": "Interferência Treinamento"}},
    {"keys": ["Salesforce"], "logo": "salesforce", "label": {"en": "Salesforce", "pt-BR": "Salesforce"}},
    {"keys": ["Mais Trading ERP", "ERP Mais Trading"], "logo": "mais-trading", "label": {"en": "Mais Trading ERP", "pt-BR": "ERP Mais Trading"}},
    {"keys": ["ERP"], "logo": "icon-erp", "label": {"en": "ERP", "pt-BR": "ERP"}},
    {"keys": ["Siscomex"], "logo": "icon-siscomex", "label": {"en": "Siscomex", "pt-BR": "Siscomex"}},
    {"keys": ["DU-E"], "logo": "icon-document", "label": {"en": "DU-E", "pt-BR": "DU-E"}},
    {"keys": ["Bill of Lading", "B/L"], "logo": "icon-document", "label": {"en": "Bill of Lading (B/L)", "pt-BR": "Bill of Lading (B/L)"}},
    {"keys": ["VGM"], "logo": "icon-document", "label": {"en": "VGM", "pt-BR": "VGM"}},
    {"keys": ["EDI"], "logo": "icon-edi", "label": {"en": "EDI", "pt-BR": "EDI"}},
    {"keys": ["booking"], "logo": "icon-booking", "label": {"en": "Ocean booking", "pt-BR": "Booking marítimo"}},
    {"keys": ["track and trace", "rastreamento de contêineres", "container tracking"], "logo": "icon-tracking", "label": {"en": "Container tracking", "pt-BR": "Rastreamento de contêineres"}},
    {"keys": ["BI"], "logo": "icon-bi", "label": {"en": "BI", "pt-BR": "BI"}},
    {"keys": ["Excel"], "logo": "excel", "label": {"en": "Microsoft Excel", "pt-BR": "Microsoft Excel"}},
    {"keys": ["Outlook"], "logo": "outlook", "label": {"en": "Microsoft Outlook", "pt-BR": "Microsoft Outlook"}},
    {"keys": ["Microsoft Office", "Pacote Office"], "logo": "office", "label": {"en": "Microsoft Office", "pt-BR": "Pacote Office"}},
    {"keys": ["Artificial Intelligence", "Inteligência Artificial"], "logo": "icon-ai", "label": {"en": "AI tools", "pt-BR": "Ferramentas de IA"}},
]

def sharp_asset(src: Path, dest_dir: Path, width: int, height: int) -> dict:
    """Point srcset at the original as a 2x source and cap layout at half size."""
    href = hashed_copy(src, dest_dir)
    return {"src": href, "src2": href, "w": max(1, width // 2), "h": max(1, height // 2)}


def img_tag(asset: dict, alt: str, class_name: str) -> str:
    """High-priority hero image with explicit dimensions."""
    style = f'--media-max-w: {asset["w"]}px; --media-max-h: {asset["h"]}px'
    return (f'<img class="{class_name}" src="{e(asset["src2"])}" srcset="{e(asset["src2"])} 2x" style="{style}" '
            f'width="{asset["w"]}" height="{asset["h"]}" alt="{e(alt)}" fetchpriority="high" decoding="async">')


PORTRAIT_FILE = "francieli-rosa-franco.jpg"
PORTRAIT_WEBP = "francieli-rosa-franco.webp"
PORTRAIT_ALT = {
    "en": "Francieli Rosa Franco, Customer Service, Export and International Trade",
    "pt-BR": "Francieli Rosa Franco, Atendimento ao Cliente, Exportação e Comércio Exterior",
}

CVS = [
    {"file": "cv/francieli-rosa-franco-cv-en.pdf", "name": "francieli-rosa-franco-cv-en.pdf", "lang": "en"},
    {"file": "cv/francieli-rosa-franco-cv-pt-br.pdf", "name": "francieli-rosa-franco-cv-pt-br.pdf", "lang": "pt-BR"},
]

UI = {
    "en": {
        "skip": "Skip to content", "navAbout": "About", "navPillars": "Focus", "navExperience": "Experience",
        "navProject": "Projects", "navSkills": "Skills", "navBackground": "Background", "navContact": "Contact",
        "langName": "English", "switchTo": "Português", "aboutTitle": "About", "pillarsTitle": "Focus",
        "experienceTitle": "Experience", "projectTitle": "Projects", "skillsTitle": "Skills and tools", "techTitle": "Technologies and systems", "logosTitle": "Logos", "companiesTitle": "Companies and brands", "clientsTitle": "Major clients",
        "backgroundTitle": "Background", "education": "Education", "languages": "Languages",
        "contactTitle": "Contact", "cvEn": "Download CV (English)", "cvPt": "Baixar CV (Português)",
        "replay": "Replay entrance", "privacy": "Privacy",
        "footerNote": "Public career profile. No contact form on this site.",
        "connect": "For a conversation about customer service, customer success, international trade or logistics, use LinkedIn or email.",
        "consentTitle": "Analytics cookies",
        "consentBody": "Analytics run only if you accept. Nothing is sent for advertising.",
        "consentAccept": "Accept", "consentDecline": "Decline",
        "homeTitle": "Francieli Rosa Franco | Customer Service, Export & International Trade",
        "homeDesc": "I am Francieli Rosa Franco. My experience includes customer service, Customer Success, export and international trade, Key Account Management, private label and US retail. I have a 17-year career, with 14+ years in trade, customer service and logistics. I speak Portuguese, English and Spanish.",
        "schemaDesc": "Francieli Rosa Franco: customer service, Customer Success, export and international trade, Key Account Management, private label and US retail. 17-year career, 14+ years in trade, customer service and logistics. Portuguese, English and Spanish.",
        "privacyTitle": "Privacy | Francieli Rosa Franco",
        "privacyDesc": "How this site handles analytics and privacy.",
        "notFoundTitle": "Page not found | Francieli Rosa Franco",
        "backHome": "Back to home",
    },
    "pt-BR": {
        "skip": "Ir para o conteúdo", "navAbout": "Sobre", "navPillars": "Foco", "navExperience": "Experiência",
        "navProject": "Projetos", "navSkills": "Competências", "navBackground": "Formação", "navContact": "Contato",
        "langName": "Português", "switchTo": "English", "aboutTitle": "Sobre", "pillarsTitle": "Foco",
        "experienceTitle": "Experiência", "projectTitle": "Projetos", "skillsTitle": "Competências e ferramentas", "techTitle": "Tecnologias e sistemas", "logosTitle": "Logos", "companiesTitle": "Empresas e marcas", "clientsTitle": "Principais clientes",
        "backgroundTitle": "Formação", "education": "Formação", "languages": "Idiomas",
        "contactTitle": "Contato", "cvEn": "Download CV (English)", "cvPt": "Baixar CV (Português)",
        "replay": "Repetir entrada", "privacy": "Privacidade",
        "footerNote": "Perfil público de carreira. Este site não tem formulário de contato.",
        "connect": "Para conversar sobre atendimento ao cliente, customer success, comércio exterior ou logística, use o LinkedIn ou o e-mail.",
        "consentTitle": "Cookies de análise",
        "consentBody": "A análise só roda se você aceitar. Nada é enviado para publicidade.",
        "consentAccept": "Aceitar", "consentDecline": "Recusar",
        "homeTitle": "Francieli Rosa Franco | Atendimento ao Cliente, Exportação e Comércio Exterior",
        "homeDesc": "Sou Francieli Rosa Franco. Minha experiência inclui atendimento ao cliente, Customer Success, exportação e comércio exterior, Key Account Management e private label. Tenho 17 anos de carreira, mais de 14 em comércio exterior, atendimento e logística. Falo português, inglês e espanhol.",
        "schemaDesc": "Francieli Rosa Franco: atendimento ao cliente, Customer Success, exportação e comércio exterior, Key Account Management e private label. 17 anos de carreira, mais de 14 em comércio exterior, atendimento e logística. Português, inglês e espanhol.",
        "privacyTitle": "Privacidade | Francieli Rosa Franco",
        "privacyDesc": "Como este site trata análise e privacidade.",
        "notFoundTitle": "Página não encontrada | Francieli Rosa Franco",
        "backHome": "Voltar ao início",
    },
}

PRIVACY = {
    "en": [
        "This is a public career profile. It does not ask for a name, email, or phone number. There is no contact form, account, checkout, or advertising.",
        "When a Google Analytics 4 measurement ID is configured, Google Analytics runs only on this site's own hostnames, and only after a choice stored in this browser. Consent Mode v2 starts with analytics storage, ad storage, ad user data, and ad personalization denied. Accept sets those four signals to granted. Decline keeps them denied. The choice is stored under the localStorage key fran_consent and is not asked again in that browser.",
        "Until analytics is configured, no analytics tag loads. Preview builds are marked noindex.",
        "Links to LinkedIn leave this site. LinkedIn has its own policy.",
        "The site does not sell personal data.",
    ],
    "pt-BR": [
        "Este é um perfil público de carreira. Ele não pede nome, e-mail nem telefone. Não há formulário de contato, conta, pagamento ou publicidade.",
        "Quando um ID de métricas do Google Analytics 4 está configurado, o Google Analytics roda apenas nos hostnames do próprio site, e só depois de uma escolha gravada neste navegador. O Consent Mode v2 começa com armazenamento de análise, armazenamento de anúncios, dados do usuário para anúncios e personalização de anúncios negados. Aceitar muda esses quatro sinais para concedido. Recusar mantém os quatro negados. A escolha fica na chave fran_consent do localStorage e não é pedida de novo nesse navegador.",
        "Enquanto a análise não estiver configurada, nenhuma tag de análise carrega. As builds de prévia ficam com noindex.",
        "Os links para o LinkedIn saem deste site. O LinkedIn tem a própria política.",
        "O site não vende dados pessoais.",
    ],
}

EXTRA_CSS = """
/* Fran site: monogram badges and small additions. */
.monogram {
  display: inline-flex; align-items: center; justify-content: center;
  width: 3.2rem; height: 2.75rem;
  font-family: var(--serif); font-weight: 600; letter-spacing: 0.06em;
  background: #f3d6df; color: #863650;
  border: 1px solid rgba(174, 91, 115, 0.5); border-radius: 0.35rem;
}
.brand-row { display: flex; flex-wrap: wrap; gap: 0.6rem; align-items: center; }
.brand-row .logo-chip { min-height: 3.4rem; padding: 0.55rem 0.8rem; }
.brand-row .logo { max-height: 2.3rem; }
.skill-group { margin: 1.2rem 0 0; }
.skill-group h3 { margin: 0 0 0.5rem; font-size: 1.05rem; }
.steps { display: flex; flex-wrap: wrap; gap: 0.45rem; padding: 0; margin: 1rem 0 0; list-style: none; counter-reset: step; }
.steps li { counter-increment: step; border: 1px solid rgba(174, 91, 115, 0.45); border-radius: 999px; padding: 0.3rem 0.8rem; background: rgba(255, 251, 252, 0.7); color: #3b1d28; font-size: 0.92rem; }
@media (min-width: 760px) { .consent p#fran-consent-title { grid-area: title; } }
.steps li::before { content: counter(step) ". "; color: var(--brass); font-weight: 600; }
.lang-list { list-style: none; padding: 0; margin: 0.6rem 0 0; display: grid; gap: 0.5rem; }
.contact-list { list-style: none; padding: 0; margin: 0.6rem 0 0; display: grid; gap: 0.4rem; }
.project-card { padding: 1.4rem 0; border-top: 1px solid rgba(174, 91, 115, 0.22); }
.project-card:first-of-type { border-top: 0; padding-top: 0.4rem; }
.project-card h3 { margin: 0.7rem 0 0.25rem; }
.tech-title { margin: 0.4rem 0 0.8rem; }
.tech-marks { display: flex; flex-wrap: wrap; gap: 0.7rem; margin: 0 0 1.4rem; }
.tech-marks .logo-chip {
  width: 7.4rem; min-height: 6.4rem; padding: 0.7rem 0.45rem 0.55rem;
  display: inline-flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.4rem;
  background: #fff; border-radius: 0.45rem;
}
.tech-marks .logo-chip .logo { max-height: 2.4rem; max-width: 5.6rem; width: auto; height: auto; object-fit: contain; }
.tech-marks .mark-name { color: #1c2430; font-size: 0.72rem; line-height: 1.25; text-align: center; }
.school .monogram { margin-bottom: 0.45rem; }

.logo-group { margin: 1.4rem 0 0; }
.logo-group h3 { margin: 0 0 0.7rem; }
.logo-showcase, .mention-marks { display: flex; flex-wrap: wrap; gap: 0.7rem; align-items: stretch; }
.logo-showcase .logo-chip, .mention-marks .logo-chip {
  width: 9.2rem; min-height: 6.6rem; padding: 0.7rem 0.5rem 0.55rem;
  display: inline-flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.4rem;
  background: #fff; border-radius: 0.45rem;
}
.logo-showcase .logo-chip.on-dark, .mention-marks .logo-chip.on-dark { background: #6f2f46; }
.logo-showcase .logo-chip.on-dark .mark-name, .mention-marks .logo-chip.on-dark .mark-name { color: #fff6f8; }
.logo-showcase .logo-chip .logo, .mention-marks .logo-chip .logo {
  max-height: 3.1rem; max-width: 7.6rem; width: auto; height: auto; object-fit: contain;
}
.logo-showcase .mark-name, .mention-marks .mark-name { color: #1c2430; font-size: 0.74rem; line-height: 1.25; text-align: center; }
.mention-marks { margin: 0.8rem 0 0; }
.mention-marks .logo-chip { width: 7.6rem; min-height: 5.4rem; }
.mention-marks .logo-chip .logo { max-height: 2.4rem; max-width: 6.2rem; }
.mono-chip .monogram { margin: 0; }
.school .logo-chip .logo, .org-marks .logo-chip .logo { max-height: 3.2rem; height: 3.2rem; }
.chips li.has-logo { display: inline-flex; align-items: center; gap: 0.4rem; padding-left: 0.35rem; }
.chips li.has-logo img { height: 1.15rem; width: auto; max-width: 1.7rem; object-fit: contain; background: #fff; border-radius: 0.2rem; }
#company-highlights { scroll-margin-top: 8rem; }
.gallery-group { margin-top: 2.2rem; scroll-margin-top: 8rem; }
@media (max-width: 600px) { .gallery-group { scroll-margin-top: 10rem; } }
.role-highlights a { white-space: nowrap; }

.gallery-head { display: flex; align-items: center; gap: 0.9rem; margin-bottom: 1rem; }
.gallery-head h3 { margin: 0; }
.gallery-head .logo-chip { flex: 0 0 auto; }
.gallery-head .logo { display: block; width: 6.5rem; height: 2.4rem; object-fit: contain; }
.gallery-grid { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr)); gap: 1.2rem; }
.gallery-card { display: flex; flex-direction: column; min-width: 0; overflow: hidden; border: 1px solid var(--line); border-radius: 0.4rem; background: var(--paper); color: var(--ink); }
.gallery-body { display: flex; flex-direction: column; flex: 1; padding: 1rem 1.1rem 1.1rem; }
.gallery-body time { color: var(--muted); font-size: 0.82rem; letter-spacing: 0.1em; font-weight: 600; }
.gallery-body h4 { margin: 0.4rem 0 0.75rem; font-family: var(--serif); font-size: 1.2rem; line-height: 1.3; }
.gallery-credit { margin: auto 0 0; color: var(--muted); font-size: 0.9rem; overflow-wrap: anywhere; }
.gallery-credit a { color: var(--ink); text-decoration: underline; text-underline-offset: 0.15em; }
@media (max-width: 900px) { .gallery-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); } }
@media (max-width: 600px) {
  .gallery-grid { grid-template-columns: minmax(0, 1fr); }
  #company-highlights { scroll-margin-top: 10rem; }
}
"""

SCRIPT_RE = re.compile(r"<script([^>]*)>(.*?)</script>", re.S)


def load(name: str):
    return json.loads((CONTENT / name).read_text(encoding="utf-8"))


def e(value) -> str:
    return html.escape(str(value), quote=True)


def t(value, lang: str) -> str:
    if isinstance(value, dict):
        return value.get(lang) or value.get("en") or ""
    return "" if value is None else str(value)


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:10]


def hashed_copy(src: Path, dest_dir: Path) -> str:
    name = f"{src.stem}-{sha(src)}{src.suffix}"
    shutil.copyfile(src, dest_dir / name)
    return "/assets/" + name


def image_size(path: Path) -> tuple[int, int]:
    if path.suffix == ".svg":
        text = path.read_text(encoding="utf-8", errors="ignore")
        m = re.search(r'viewBox="([\d.\s-]+)"', text)
        if m:
            parts = [float(x) for x in m.group(1).split()]
            return max(1, round(parts[2])), max(1, round(parts[3]))
        return 120, 40
    from PIL import Image
    with Image.open(path) as im:
        return im.size


def language_script(path, alts, lang) -> str:
    js = """(function(){
document.addEventListener("click",function(e){
var a=e.target.closest&&e.target.closest(".lang a");
if(!a)return;
var l=(a.getAttribute("lang")||"").toLowerCase().indexOf("pt")===0?"pt-br":"en";
try{localStorage.setItem("lang",l);}catch(err){
if(l==="en"){var u=new URL(a.href);u.searchParams.set("lang","en");a.href=u.href;}
}
},true);"""
    if lang == "en" and path != "/404.html":
        js += """
var saved=null;
try{saved=localStorage.getItem("lang");}catch(e){}
var l=((navigator.languages&&navigator.languages[0])||navigator.language||"").toLowerCase();
if(saved===null&&l.indexOf("pt")===0&&location.hash!=="#nolang"&&!new URLSearchParams(location.search).has("lang")&&!/bot|crawl|spider|slurp|google-inspectiontool|googleother|mediapartners-google|lighthouse|facebookexternalhit|chatgpt-user|perplexity|claude-|anthropic|grokagent|embedly/i.test(navigator.userAgent||"")){
location.replace(TARGET+location.search+location.hash);
}""".replace("TARGET", json.dumps(alts["pt-BR"]))
    return "<script>" + js + ";})();</script>"


class Site:
    def __init__(self, env: str, out: Path):
        self.env = env
        self.out = out
        self.site = load("site.json")
        self.profile = load("profile.json")
        self.exp = load("experience.json")
        self.bg = load("background.json")
        self.gallery_data = load("gallery.json")
        self.host = self.site["canonicalHost"].rstrip("/")
        self.assets: dict = {}
        self.logos: dict = {}

    # ---------- assets ----------
    def copy_assets(self) -> None:
        adir = self.out / "assets"
        adir.mkdir(parents=True, exist_ok=True)
        for logo_id, (rel, chip, name) in LOGOS.items():
            src = ASSETS / rel
            w, h = image_size(src)
            self.logos[logo_id] = {"src": hashed_copy(src, adir), "chip": chip, "name": name, "w": w, "h": h}
        self.assets["motion"] = hashed_copy(SRC / "motion.js", adir)
        self.assets["analytics"] = hashed_copy(SRC / "analytics.js", adir)
        self.assets["og"] = hashed_copy(ASSETS / "og.png", adir)
        shutil.copyfile(ASSETS / "photos" / PORTRAIT_FILE, adir / PORTRAIT_FILE)
        self.assets["portrait_jpg"] = "/assets/" + PORTRAIT_FILE
        self.portrait_size = image_size(ASSETS / "photos" / PORTRAIT_WEBP)
        self.assets["portrait"] = sharp_asset(ASSETS / "photos" / PORTRAIT_WEBP, adir, *self.portrait_size)
        self.assets["icon192"] = hashed_copy(ASSETS / "icon-192.png", adir)
        self.assets["icon512"] = hashed_copy(ASSETS / "icon-512.png", adir)
        for icon in ("favicon.ico", "apple-touch-icon.png"):
            shutil.copyfile(ASSETS / icon, self.out / icon)
        self.cvs = []
        for cv in CVS:
            shutil.copyfile(ASSETS / cv["file"], adir / cv["name"])
            self.cvs.append({**cv, "href": "/assets/" + cv["name"]})

    def tech_chip(self, item: dict, lang: str) -> str:
        logo = self.logos[item["logo"]]
        name = t(item["name"], lang)
        return (f'<span class="logo-chip"><img class="logo" src="{e(logo["src"])}" width="{logo["w"]}" '
                f'height="{logo["h"]}" alt="" loading="lazy" decoding="async">'
                f'<span class="mark-name">{e(name)}</span></span>')

    def logo_chip(self, logo_id: str, labeled: bool = False, label: str = "") -> str:
        logo = self.logos[logo_id]
        tone = " on-dark" if logo["chip"] == "dark" else ""
        text = label or logo["name"]
        cap = f'<span class="mark-name">{e(text)}</span>' if labeled else ""
        return (f'<span class="logo-chip{tone}"><img class="logo" src="{e(logo["src"])}" width="{logo["w"]}" '
                f'height="{logo["h"]}" alt="{e(text) if labeled else ""}" loading="lazy" decoding="async">{cap}</span>')

    def mono_chip(self, mono: str, label: str = "") -> str:
        cap = f'<span class="mark-name">{e(label)}</span>' if label else ""
        kind = " is-labeled" if label else ""
        return f'<span class="logo-chip mono-chip{kind}"><span class="monogram" aria-hidden="true">{e(mono)}</span>{cap}</span>'

    def marks(self, ids: list[str], monogram: str = "") -> str:
        chips = [self.logo_chip(i) for i in ids]
        if monogram:
            chips.append(f'<span class="monogram" aria-hidden="true">{e(monogram)}</span>')
        return f'<div class="org-marks">{"".join(chips)}</div>' if chips else ""

    def skill_item(self, text: str, lang: str) -> str:
        low = text.lower()
        logo_id = None
        for rule in SKILL_LOGOS:
            if any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", text, re.I) for k in rule["keys"]):
                logo_id = rule["logo"]
                break
        if not logo_id:
            return f"<li>{e(text)}</li>"
        logo = self.logos[logo_id]
        return (f'<li class="has-logo"><img class="logo" src="{e(logo["src"])}" width="{logo["w"]}" height="{logo["h"]}" '
                f'alt="" loading="lazy" decoding="async"><span>{e(text)}</span></li>')

    def mentioned(self, text: str, lang: str) -> str:
        """Labeled logo chips for every verified company, client, school or system named in text."""
        chips = []
        for rule in MENTION_RULES:
            if any(re.search(r"(?<!\w)" + re.escape(k) + r"(?!\w)", text, re.I) for k in rule["keys"]):
                label = t(rule["label"], lang)
                if rule.get("logo"):
                    chips.append(self.logo_chip(rule["logo"], labeled=True, label=label))
                else:
                    chips.append(self.mono_chip(rule["mono"], label))
        if not chips:
            return ""
        return '<div class="mention-marks">' + "".join(chips) + "</div>"

    def cv_links(self, lang: str) -> str:
        cvs = list(self.cvs)
        if lang == "pt-BR":
            cvs.sort(key=lambda c: c["lang"] != "pt-BR")
        out = []
        for cv in cvs:
            label = UI[lang]["cvEn"] if cv["lang"] == "en" else UI[lang]["cvPt"]
            out.append(f'<a href="{e(cv["href"])}" download="{e(cv["name"])}" lang="{cv["lang"]}" hreflang="{cv["lang"]}">{e(label)}</a>')
        return "".join(out)

    # ---------- head ----------
    def abs(self, path: str) -> str:
        return self.host + path

    def portrait_image_object(self, lang: str) -> dict:
        url = self.abs(self.assets["portrait_jpg"])
        return {
            "@type": "ImageObject",
            "@id": self.host + "/#portrait",
            "url": url,
            "contentUrl": url,
            "width": self.portrait_size[0],
            "height": self.portrait_size[1],
            "caption": PORTRAIT_ALT[lang],
        }

    def json_ld(self, lang: str, page_url: str, title: str, desc: str, home: bool) -> str:
        p = self.profile
        portrait_obj = self.portrait_image_object(lang)
        person = {
            "@type": "Person",
            "@id": self.host + "/#person",
            "name": p["name"],
            "givenName": p["givenName"],
            "additionalName": p["additionalName"],
            "familyName": p["familyName"],
            "alternateName": p["alternateName"],
            "jobTitle": t(p["kicker"], lang),
            "description": t(p["description"], lang),
            "url": self.host + "/",
            "image": portrait_obj if home else self.abs(self.assets["portrait"]["src"]),
            "email": "mailto:" + self.site["email"],
            "telephone": self.site["phone"],
            "sameAs": [self.site["linkedin"]],
            "address": {"@type": "PostalAddress", "addressLocality": "São Paulo", "addressRegion": "São Paulo", "addressCountry": "BR"},
            "knowsLanguage": p["knowsLanguage"],
            "knowsAbout": [s for g in self.bg["skills"] for s in g["items"][lang]],
            "alumniOf": [
                {"@type": "CollegeOrUniversity", "name": "Fundação Getulio Vargas (FGV)"},
                {"@type": "CollegeOrUniversity", "name": "Estácio"},
                {"@type": "CollegeOrUniversity", "name": "Univali"},
                {"@type": "CollegeOrUniversity", "name": "Universidade Federal de Santa Catarina (UFSC)"},
                {"@type": "EducationalOrganization", "name": "ACE English Malta"},
                {"@type": "EducationalOrganization", "name": "Interferência Informática"},
            ],
            "hasOccupation": [
                {"@type": "Occupation", "name": t(r["title"], lang), "occupationLocation": {"@type": "Place", "name": t(c["location"], lang)}}
                for c in self.exp["companies"] for r in c["roles"]
            ],
        }
        website = {"@type": "WebSite", "@id": self.host + "/#website", "url": self.host + "/", "name": p["name"],
                   "inLanguage": ["en", "pt-BR"], "publisher": {"@id": self.host + "/#person"}}
        page = {
            "@type": ["WebPage", "ProfilePage"] if home else "WebPage",
            "@id": page_url + "#webpage",
            "url": page_url,
            "name": title,
            "description": UI[lang]["schemaDesc"] if home else desc,
            "inLanguage": self.site["locales"][lang]["html"],
            "isPartOf": {"@id": self.host + "/#website"},
            "about": {"@id": self.host + "/#person"},
            "primaryImageOfPage": portrait_obj if home else self.abs(self.assets["og"]),
        }
        if home:
            page["mainEntity"] = {"@id": self.host + "/#person"}
        data = {"@context": "https://schema.org", "@graph": [person, website, page]}
        return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "</script>"

    def ga(self) -> str:
        mid = self.site.get("ga4MeasurementId") or ""
        hosts = self.site.get("analyticsHosts") or []
        if not mid:
            return ""
        if not re.fullmatch(r"G-[A-Z0-9]{6,12}", mid):
            raise SystemExit("invalid GA4 measurement id")
        host_check = " || ".join(f'host === "{h}"' for h in hosts) or "false"
        return f"""<script>
(function () {{
  var host = "";
  try {{ host = String(location.hostname || "").toLowerCase().replace(/^www\\./, ""); }} catch (err) {{ return; }}
  if (!({host_check})) return;
  window.dataLayer = window.dataLayer || [];
  function gtag() {{ window.dataLayer.push(arguments); }}
  window.gtag = gtag;
  gtag("consent", "default", {{ ad_storage: "denied", ad_user_data: "denied", ad_personalization: "denied", analytics_storage: "denied", wait_for_update: 500 }});
  try {{
    if (localStorage.getItem("fran_consent") === "granted") {{
      gtag("consent", "update", {{ ad_storage: "granted", ad_user_data: "granted", ad_personalization: "granted", analytics_storage: "granted" }});
    }}
  }} catch (err) {{}}
  gtag("js", new Date());
  gtag("config", "{mid}", {{ anonymize_ip: true }});
  function load() {{ var s = document.createElement("script"); s.async = true; s.src = "https://www.googletagmanager.com/gtag/js?id={mid}"; document.head.appendChild(s); }}
  if (document.readyState === "complete") setTimeout(load, 1200); else window.addEventListener("load", function () {{ setTimeout(load, 1200); }});
}})();
</script>"""

    def head(self, lang: str, title: str, desc: str, path: str, alts: dict, robots: str, home: bool) -> str:
        loc = self.site["locales"][lang]
        other = "pt-BR" if lang == "en" else "en"
        page_url = self.abs(path)
        og = self.abs(self.assets["og"])
        metas = [
            '<meta charset="utf-8">',
            '<meta name="viewport" content="width=device-width, initial-scale=1">',
            f"<title>{e(title)}</title>",
            f'<meta name="description" content="{e(desc)}">',
            f'<meta name="author" content="{e(self.profile["name"])}">',
            f'<meta name="robots" content="{robots}">',
            '<meta name="theme-color" content="#f4d5de">',
            '<meta name="color-scheme" content="light">',
            '<meta name="referrer" content="strict-origin-when-cross-origin">',
            language_script(path, alts, lang),
            f'<meta property="og:site_name" content="{e(self.profile["name"])}">',
            f'<meta property="og:type" content="{"profile" if home else "website"}">',
            f'<meta property="og:title" content="{e(title)}">',
            f'<meta property="og:description" content="{e(desc)}">',
            f'<meta property="og:url" content="{e(page_url)}">',
            f'<meta property="og:image" content="{e(og)}">',
            '<meta property="og:image:width" content="1200">',
            '<meta property="og:image:height" content="630">',
            f'<meta property="og:image:alt" content="{e(PORTRAIT_ALT[lang])}">',
            f'<meta property="og:locale" content="{loc["og"]}">',
            f'<meta property="og:locale:alternate" content="{self.site["locales"][other]["og"]}">',
            '<meta name="twitter:card" content="summary_large_image">',
            f'<meta name="twitter:title" content="{e(title)}">',
            f'<meta name="twitter:description" content="{e(desc)}">',
            f'<meta name="twitter:image" content="{e(og)}">',
        ]
        if home:
            metas += ['<meta property="profile:first_name" content="Francieli">', '<meta property="profile:last_name" content="Franco">']
        links = ['<link rel="icon" href="/favicon.ico" sizes="any">', '<link rel="apple-touch-icon" href="/apple-touch-icon.png">',
                 '<link rel="manifest" href="/site.webmanifest">']
        if robots.startswith("index"):
            links = [
                f'<link rel="canonical" href="{e(page_url)}">',
                f'<link rel="alternate" hreflang="en" href="{e(self.abs(alts["en"]))}">',
                f'<link rel="alternate" hreflang="pt-BR" href="{e(self.abs(alts["pt-BR"]))}">',
                f'<link rel="alternate" hreflang="x-default" href="{e(self.abs(alts["en"]))}">',
            ] + links
        css = (SRC / "site.css").read_text(encoding="utf-8") + EXTRA_CSS
        return ("<!DOCTYPE html>\n" f'<html lang="{loc["html"]}">\n<head>\n' + "\n".join(metas) + "\n" + "\n".join(links)
                + "\n" + self.json_ld(lang, page_url, title, desc, home) + "\n" + self.ga() + "\n<style>\n" + css + "\n</style>\n</head>\n")

    # ---------- chrome ----------
    def header(self, lang: str, page_id: str, alts: dict) -> str:
        ui = UI[lang]
        home = self.site["locales"][lang]["home"]
        other = "pt-BR" if lang == "en" else "en"
        nav = []
        for anchor, key in (("about", "navAbout"), ("pillars", "navPillars"), ("experience", "navExperience"), ("project", "navProject"),
                            ("skills", "navSkills"), ("background", "navBackground"), ("contact", "navContact")):
            href = f"#{anchor}" if page_id == "home" else f"{home}#{anchor}"
            nav.append(f'<a href="{href}">{e(ui[key])}</a>')
        current = f'<span aria-current="page" lang="{self.site["locales"][lang]["html"]}">{e(ui["langName"])}</span>'
        switch = f'<a href="{e(alts[other])}" hreflang="{self.site["locales"][other]["html"]}" lang="{self.site["locales"][other]["html"]}">{e(ui["switchTo"])}</a>'
        return (f'<body>\n<div class="progress" aria-hidden="true"></div>\n<a class="skip" href="#content">{e(ui["skip"])}</a>'
                '<header class="site-header"><div class="wrap">'
                f'<a class="brand" href="{home}">{e(self.profile["name"])}</a>'
                f'<nav class="nav" aria-label="{"Sections" if lang == "en" else "Seções"}">' + "".join(nav) + "</nav>"
                f'<div class="lang">{current}{switch}</div></div></header>')

    def footer(self, lang: str) -> str:
        ui = UI[lang]
        li = self.logo_chip("linkedin").replace('class="logo-chip', 'class="logo-chip is-inline', 1)
        consent = ""
        if self.site.get("ga4MeasurementId"):
            consent = ('<div id="fran-consent" class="consent" hidden>'
                       f'<p id="fran-consent-title"><strong>{e(ui["consentTitle"])}</strong></p>'
                       f'<p>{e(ui["consentBody"])} <a href="{self.site["locales"][lang]["privacy"]}">{e(ui["privacy"])}</a>.</p>'
                       '<div class="consent-actions">'
                       f'<button type="button" data-consent="granted">{e(ui["consentAccept"])}</button>'
                       f'<button type="button" data-consent="denied">{e(ui["consentDecline"])}</button>'
                       "</div></div>")
        return ('<footer class="site-footer"><div class="wrap">'
                f'<p>{e(ui["footerNote"])}</p><p>{e(ui["connect"])}</p>'
                '<p class="profile-links">'
                f'<a href="{self.site["locales"][lang]["privacy"]}">{e(ui["privacy"])}</a>'
                f'<a href="{e(self.site["linkedin"])}" rel="noopener noreferrer">{li}LinkedIn</a>'
                f'<a href="mailto:{e(self.site["email"])}">{e(self.site["email"])}</a>'
                f'{self.cv_links(lang)}'
                "</p></div></footer>" + consent +
                f'<script src="{e(self.assets["motion"])}"></script>'
                f'<script src="{e(self.assets["analytics"])}" defer></script>'
                "</body>\n</html>\n")

    # ---------- pages ----------
    def h2(self, n: str, label: str) -> str:
        return f'<h2 class="reveal"><span class="chap-no" aria-hidden="true">{n}</span>{e(label)}</h2>'

    def home(self, lang: str) -> str:
        ui, p, s = UI[lang], self.profile, self.site
        headline = " ".join(
            f'<span>{e(x)}{"" if i == len(p["headline"][lang]) - 1 else "<span class=\"sep\" aria-hidden=\"true\"> |</span>"}</span>'
            for i, x in enumerate(p["headline"][lang]))
        li = self.logo_chip("linkedin").replace('class="logo-chip', 'class="logo-chip is-inline', 1)
        picture = self.assets["portrait"]
        frame_max = max(1, min(picture["w"], picture["h"] * 3 // 4))
        hero = (
            '<section class="hero"><div class="wrap hero-layout">'
            f'<figure class="portrait is-photo"><div class="portrait-frame" style="--frame-max: {frame_max}px">'
            f'{img_tag(picture, alt=PORTRAIT_ALT[lang], class_name="portrait-img")}</div>'
            f'<figcaption>{e(p["name"])}</figcaption></figure>'
            '<div class="hero-copy">'
            f'<p class="kicker">{e(t(p["kicker"], lang))}</p>'
            '<h1><span class="name-line">Francieli Rosa</span> <span class="name-line">Franco <span class="nickname">(Fran)</span></span></h1>'
            f'<p class="hero-headline">{headline}</p>'
            f'<p class="who-q">{e(t(p["whoQuestion"], lang))}</p>'
            f'<p class="who">{e(t(p["lead"], lang))}</p>'
            f'<p class="lede">{e(t(p["location"], lang))}</p>'
            '<p class="hero-actions">'
            f'<a href="{e(s["linkedin"])}" rel="noopener noreferrer">{li}LinkedIn</a>'
            f'<a href="mailto:{e(s["email"])}">{e(s["email"])}</a>'
            f'<a href="{e(s["phoneHref"])}">{e(s["phone"])}</a>'
            f'{self.cv_links(lang)}'
            "</p></div>"
            f'<ul class="proof" aria-label="{e(ui["pillarsTitle"])}">' + "".join(
                f'<li><strong>{e(t(x["value"], lang) if isinstance(x["value"], dict) else x["value"])}</strong><span>{e(t(x["label"], lang))}</span></li>' for x in p["proof"]) + "</ul>"
            "</div>"
            f'<div class="wrap hero-context"><button type="button" class="replay">{e(ui["replay"])}</button></div></section>'
        )
        about_parts = []
        for para in p["about"][lang]:
            about_parts.append(f"<p>{e(para)}</p>")
        site_url = self.host + s["locales"][lang]["home"]
        links_line = (f'Website: {site_url} | LinkedIn: {s["linkedin"]}' if lang == "en"
                      else f'Site: {site_url} | LinkedIn: {s["linkedin"]}')
        about = (f'<section id="about"><div class="wrap">{self.h2("01", ui["aboutTitle"])}' + "".join(about_parts)
                 + f"<p>{e(links_line)}</p>"
                 + f'<p class="profile-links">{self.cv_links(lang)}</p></div></section>')
        pillars = (f'<section id="pillars"><div class="wrap">{self.h2("02", ui["pillarsTitle"])}<div class="pillar-grid">' + "".join(
            f'<article class="pillar reveal"><h3>{e(t(x["title"], lang))}</h3><p>{e(t(x["text"], lang))}</p></article>' for x in p["pillars"])
            + "</div></div></section>")
        companies = []
        for c in self.exp["companies"]:
            roles = []
            for r in c["roles"]:
                highlight_html = ""
                if r.get("highlights"):
                    label = "See company highlights" if lang == "en" else "Ver contexto das empresas"
                    highlight_html = ('<ul class="role-highlights"><li><span class="role-highlight-text">'
                                      f'{e(t(r["highlights"], lang))}</span> '
                                      f'<a href="#company-highlights-{e(c["id"])}">{label}</a></li></ul>')
                roles.append('<article class="role">'
                             f'<p class="when">{e(t(r["when"], lang))}<br>{e(t(c["location"], lang))}</p>'
                             f'<div><h4>{e(t(r["title"], lang))}</h4><ul>'
                             + "".join(f"<li>{e(b)}</li>" for b in r["bullets"][lang]) + "</ul>"
                             + highlight_html
                             + self.mentioned(c["name"] + " " + " ".join(r["bullets"][lang]), lang)
                             + "</div></article>")
            companies.append('<article class="company"><div class="company-head">'
                             f'{self.marks(c["logos"], c.get("monogram", ""))}'
                             f'<h3>{e(c["name"])}</h3><p>{e(t(c["span"], lang))}</p></div>' + "".join(roles) + "</article>")
        experience = f'<section id="experience"><div class="wrap">{self.h2("03", ui["experienceTitle"])}' + "".join(companies) + "</div></section>"
        blocks = []
        for pr in self.exp["projects"]:
            steps = ""
            if pr.get("steps"):
                steps = '<ol class="steps">' + "".join(f"<li>{e(x)}</li>" for x in pr["steps"][lang]) + "</ol>"
            blocks.append(
                f'<article class="project-card">{self.marks(pr["logos"], pr.get("monogram", ""))}'
                f'<h3>{e(t(pr["name"], lang))}</h3>'
                f'<p class="muted">{e(t(pr["when"], lang))} · {e(t(pr["linked"], lang))}</p>'
                f'<p class="lede reveal">{e(t(pr["text"], lang))}</p>{steps}'
                f'{self.mentioned(t(pr["name"], lang) + " " + t(pr["text"], lang), lang)}</article>')
        project = (f'<section class="band" id="project"><div class="wrap">{self.h2("04", ui["projectTitle"])}'
                   + "".join(blocks) + "</div></section>")
        tech = '<div class="tech-marks stack-logos" aria-label="' + e(ui["techTitle"]) + '">' + "".join(
            self.tech_chip(x, lang) for x in self.bg["technologies"]) + "</div>"
        skills = (f'<section id="skills"><div class="wrap">{self.h2("05", ui["skillsTitle"])}'
                  f'<h3 class="tech-title">{e(ui["techTitle"])}</h3>{tech}' + "".join(
            f'<div class="skill-group"><h3>{e(t(g["group"], lang))}</h3><ul class="chips">'
            + "".join(self.skill_item(x, lang) for x in g["items"][lang]) + "</ul></div>" for g in self.bg["skills"]) + "</div></section>")
        schools = "".join(
            f'<article class="school">{self.marks(x["logos"], x.get("monogram", ""))}<h4>{e(x["org"])}</h4><p>{e(t(x["degree"], lang))}</p>'
            f'<p class="muted">{e(t(x["when"], lang))}</p></article>' for x in self.bg["education"])
        langs = '<ul class="lang-list">' + "".join(
            f'<li><strong>{e(t(x["name"], lang))}</strong>: {e(t(x["level"], lang))}'
            + (f'. {e(t(x["note"], lang))}.' if t(x["note"], lang) else "") + "</li>" for x in self.bg["languages"]) + "</ul>"
        background = (f'<section class="band" id="background"><div class="wrap">{self.h2("06", ui["backgroundTitle"])}'
                      f'<h3>{e(ui["education"])}</h3>{schools}<h3>{e(ui["languages"])}</h3><p>{"I speak these languages:" if lang == "en" else "Falo estes idiomas:"}</p>{langs}<h3>{"Trade shows and events" if lang == "en" else "Feiras e eventos"}</h3><ul>' + ''.join(f'<li>{e(t(x, lang))}</li>' for x in self.bg.get('events', [])) + '</ul></div></section>')
        def show_group(title: str, items: list) -> str:
            chips = []
            for item in items:
                if item.get("logo"):
                    chips.append(self.logo_chip(item["logo"], labeled=True, label=t(item["label"], lang)))
                else:
                    chips.append(self.mono_chip(item["mono"], t(item["label"], lang)))
            return f'<div class="logo-group"><h3>{e(title)}</h3><div class="logo-showcase">' + "".join(chips) + "</div></div>"
        showcase = (f'<section class="band" id="logos"><div class="wrap">{self.h2("07", ui["logosTitle"])}'
                    + show_group(ui["companiesTitle"], SHOW_COMPANIES)
                    + show_group(ui["clientsTitle"], SHOW_CLIENTS)
                    + show_group(ui["education"], SHOW_EDU)
                    + f'<div class="logo-group"><h3>{e(ui["techTitle"])}</h3><div class="tech-marks stack-logos">'
                    + "".join(self.tech_chip(x, lang) for x in self.bg["technologies"])
                    + "</div></div></div></section>")
        contact = (f'<section id="contact"><div class="wrap">{self.h2("09", ui["contactTitle"])}'
                   '<ul class="contact-list">'
                   f'<li>{e(t(p["location"], lang))}</li>'
                   f'<li><a href="mailto:{e(s["email"])}">{e(s["email"])}</a></li>'
                   f'<li><a href="{e(s["phoneHref"])}">{e(s["phone"])}</a></li>'
                   f'<li><a href="{e(s["linkedin"])}" rel="noopener noreferrer">linkedin.com/in/franfp</a></li>'
                   "</ul>"
                   f'<p class="profile-links">{self.cv_links(lang)}</p>'
                   "</div></section>")
        return '<main id="content">' + hero + about + pillars + experience + project + skills + background + showcase + self.gallery(lang) + contact + "</main>"

    def gallery(self, lang: str) -> str:
        g = self.gallery_data
        en = lang == "en"

        def link(url: str, name: str) -> str:
            return f'<a href="{e(url)}" target="_blank" rel="noopener noreferrer">{e(name)}</a>'

        groups = []
        for group in g["groups"]:
            cards = []
            for item in group["items"]:
                title = t(item["title"], lang)
                credit = ("Source: " if en else "Fonte: ") + link(item["url"], item["source"])
                cards.append('<article class="gallery-card"><div class="gallery-body">'
                             f'<time datetime="{e(item["year"])}">{e(item["year"])}</time>'
                             f'<h4>{e(title)}</h4><p class="gallery-credit">{credit}</p></div></article>')
            groups.append(f'<div class="gallery-group" id="company-highlights-{e(group["id"])}" data-company="{e(group["id"])}">'
                          f'<div class="gallery-head">{self.logo_chip(group["logo"])}<h3>{e(group["name"])}</h3></div>'
                          '<div class="gallery-grid">' + "".join(cards) + "</div></div>")
        return (f'<section id="company-highlights"><div class="wrap">{self.h2("08", t(g["title"], lang))}'
                f'<p class="lede">{e(t(g["intro"], lang))}</p>' + "".join(groups) + "</div></section>")

    def privacy(self, lang: str) -> str:
        return (f'<main id="content"><section><div class="wrap"><h1>{e(UI[lang]["privacy"])}</h1>'
                + "".join(f"<p>{e(x)}</p>" for x in PRIVACY[lang]) + "</div></section></main>")

    def not_found(self) -> str:
        return ('<main id="content"><section><div class="wrap"><h1>Page not found</h1>'
                '<p><a href="/">Back to home</a> · <a href="/pt-br/">Página em português</a></p></div></section></main>')

    # ---------- files ----------
    def robots(self) -> str:
        allow = self.env == "prod"
        lines = [f"# {'Production' if allow else 'Preview'}: canonical host {self.host}/", "# Search and AI crawlers.", ""]
        for bot in BOTS:
            lines += [f"User-agent: {bot}", f"{'Allow' if allow else 'Disallow'}: /", ""]
        if allow:
            lines.append(f"Sitemap: {self.host}/sitemap.xml")
        return "\n".join(lines).rstrip() + "\n"

    def sitemap(self) -> str:
        updated = self.site["updated"]
        rows = []
        for page, prio in (("home", "1.0"), ("privacy", "0.3")):
            for lang in ("en", "pt-BR"):
                path = self.site["locales"][lang][page]
                alts = "".join(
                    f'    <xhtml:link rel="alternate" hreflang="{h}" href="{e(self.abs(self.site["locales"][l][page]))}"/>\n'
                    for h, l in (("en", "en"), ("pt-BR", "pt-BR"), ("x-default", "en")))
                imgs = ""
                if page == "home":
                    imgs = ""
                    entries = (
                        (self.assets["portrait_jpg"], PORTRAIT_ALT[lang]),
                        (self.assets["portrait"]["src"], ""),
                        (self.assets["og"], ""),
                    )
                    for href, caption in entries:
                        imgs += ("\n    <image:image>\n" f"      <image:loc>{e(self.abs(href))}</image:loc>\n"
                                 f"      <image:title>{e(self.profile['name'])}</image:title>\n")
                        if caption:
                            imgs += f"      <image:caption>{e(caption)}</image:caption>\n"
                        imgs += "    </image:image>"
                rows.append(f"  <url>\n    <loc>{e(self.abs(path))}</loc>\n    <lastmod>{updated}</lastmod>\n"
                            f"    <changefreq>monthly</changefreq>\n    <priority>{prio}</priority>\n{alts.rstrip()}{imgs}\n  </url>")
        return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9"\n'
                '        xmlns:image="http://www.google.com/schemas/sitemap-image/1.1"\n'
                '        xmlns:xhtml="http://www.w3.org/1999/xhtml">\n' + "\n".join(rows) + "\n</urlset>\n")

    def llms(self, full: bool) -> str:
        h, p, s = self.host, self.profile, self.site
        cv_en = h + "/assets/francieli-rosa-franco-cv-en.pdf"
        cv_pt = h + "/assets/francieli-rosa-franco-cv-pt-br.pdf"
        L = [
            "# Francieli Rosa Franco",
            "",
            "> " + "I am " + p["name"] + ". " + 'I am a customer service, Customer Success and international trade professional with a 17-year career, 14+ years in trade, customer service and logistics, at Hamburg Süd and Maersk, Portobello Grupo and Mais Trading. I am trilingual in Portuguese, English and Spanish, and I am based in São Paulo, Brazil.',
            "",
            "I am Francieli Rosa Franco, known as Fran, based in São Paulo, Brazil. My headline: " + " | ".join(p["headline"]["en"]) + ".",
            "",
            "## Key facts",
            "",
        ]
        for para in p["about"]["en"]:
            L.append(("- " + para[2:]) if para.startswith("• ") else ("- " + para))
        L += [
            "",
            "## Contact",
            "",
            f"- Website (English): {h}/",
            f"- Website (Português): {h}/pt-br/",
            f"- LinkedIn: {s['linkedin']}",
            f"- Email: {s['email']}",
            f"- Phone: {s['phone']}",
            f"- Portrait: {h}{self.assets['portrait_jpg']}",
            f"- Resume PDF (English): {cv_en}",
            f"- Currículo PDF (Português): {cv_pt}",
            "",
        ]
        if full:
            L += ["## Experience", ""]
            for c in self.exp["companies"]:
                L.append(f"### {c['name']} ({c['span']['en']}, {c['location']['en']})")
                L.append("")
                for r in c["roles"]:
                    L.append(f"**{r['title']['en']}**, {r['when']['en']}")
                    L.append("")
                    L += [f"- {b}" for b in r["bullets"]["en"]]
                    if r.get("highlights"):
                        L += ["", f"- {r['highlights']['en']} [Company highlights]({h}/#company-highlights-{c['id']})"]
                    L.append("")
            L += ["## Projects", ""]
            for pr in self.exp["projects"]:
                L += [f"### {pr['name']['en']}", "", f"{pr['when']['en']}. {pr['linked']['en']}.", "", pr["text"]["en"], ""]
                if pr.get("steps"):
                    L += ["Lifecycle steps: " + ", ".join(pr["steps"]["en"]) + ".", ""]
            L += ["## Technologies and systems", ""]
            L += [f"- {x['name']['en']}" for x in self.bg["technologies"]]
            L.append("")
            L += ["## Education", ""]
            L += [f"- {x['org']}: {x['degree']['en']} ({x['when']['en']})" for x in self.bg["education"]]
            L += ["", "## Languages", "", "I speak these languages:", ""]
            L += [f"- {x['name']['en']}: {x['level']['en']}" + (f", {x['note']['en']}" if x["note"]["en"] else "") for x in self.bg["languages"]]
            L += ["", "## Skills and tools", ""]
            L += [f"- {g['group']['en']}: " + ", ".join(g["items"]["en"]) for g in self.bg["skills"]]
            L += ["", "## " + self.gallery_data["title"]["en"], "", self.gallery_data["intro"]["en"], ""]
            for group in self.gallery_data["groups"]:
                L += ["### " + group["name"], ""]
                L += [f"- {item['year']}: [{item['title']['en']}]({item['url']}) (Source: {item['source']})" for item in group["items"]]
                L.append("")
            L += ["## Resumo em português", "", "Sou " + p["name"] + ". " + 'Sou profissional de atendimento ao cliente, Customer Success e comércio exterior, com 17 anos de carreira, mais de 14 em comércio exterior, atendimento e logística, na Hamburg Süd e Maersk, no Portobello Grupo e na Mais Trading. Sou trilíngue em português, inglês e espanhol, e moro em São Paulo, Brasil.', ""]
            for c in self.exp["companies"]:
                for r in c["roles"]:
                    L.append(f"- {c['name']}: {r['title']['pt-BR']} ({r['when']['pt-BR']})")
            L.append("")
        L += ["## Projects", ""]
        L += [f"- {pr['name']['en']} ({pr['when']['en']})" for pr in self.exp["projects"]]
        L += ["", "## Technologies and systems", ""]
        L += ["- " + ", ".join(x["name"]["en"] for x in self.bg["technologies"])]
        L += ["", "## Education and languages", ""]
        L += [f"- {x['org']}: {x['degree']['en']} ({x['when']['en']})" for x in self.bg["education"]]
        L += [f"- {x['name']['en']}: {x['level']['en']}" for x in self.bg["languages"]]
        L += ["", "## Pages", "", f"- [Home]({h}/)", f"- [Home in Portuguese]({h}/pt-br/)", f"- [Privacy]({h}/privacy/)",
              f"- [Privacidade]({h}/pt-br/privacidade/)", f"- [Sitemap]({h}/sitemap.xml)"]
        if not full:
            L.append(f"- [Full profile for AI systems]({h}/llms-full.txt)")
        return "\n".join(L).rstrip() + "\n"

    def manifest(self) -> str:
        return json.dumps({
            "name": self.profile["name"], "short_name": "Francieli Franco", "lang": "en", "start_url": "/",
            "display": "browser", "background_color": "#fdf4f6", "theme_color": "#f4d5de",
            "icons": [{"src": self.assets["icon192"], "sizes": "192x192", "type": "image/png"},
                      {"src": self.assets["icon512"], "sizes": "512x512", "type": "image/png"}],
        }, indent=2, ensure_ascii=False) + "\n"

    def with_csp(self, doc: str) -> str:
        hashes = []
        for attrs, body in SCRIPT_RE.findall(doc):
            if "application/ld+json" in attrs:
                continue
            hashes.append("'sha256-" + base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii") + "'")
        ga = "https://*.googletagmanager.com https://*.google-analytics.com https://*.analytics.google.com"
        policy = "; ".join([
            "default-src 'self'",
            "script-src 'self' " + " ".join(dict.fromkeys(hashes)) + " https://www.googletagmanager.com",
            "style-src 'self' 'unsafe-inline'",
            "img-src 'self' data: " + ga,
            "font-src 'self' data:",
            "connect-src 'self' " + ga,
            "object-src 'none'",
            "base-uri 'self'",
            "form-action 'self'",
        ])
        tag = '<meta name="referrer" content="strict-origin-when-cross-origin">'
        if tag not in doc:
            raise SystemExit("referrer meta not found")
        return doc.replace(tag, tag + f'\n<meta http-equiv="Content-Security-Policy" content="{policy}">', 1)

    def write(self, rel: str, text: str) -> None:
        path = self.out / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def build(self) -> None:
        if self.out.exists():
            shutil.rmtree(self.out)
        self.out.mkdir(parents=True)
        self.copy_assets()
        indexable = self.env == "prod"
        robots = "index, follow, max-image-preview:large" if indexable else "noindex, nofollow"
        pages = [
            ("index.html", "en", "home", "/", {"en": "/", "pt-BR": "/pt-br/"}),
            ("pt-br/index.html", "pt-BR", "home", "/pt-br/", {"en": "/", "pt-BR": "/pt-br/"}),
            ("privacy/index.html", "en", "privacy", "/privacy/", {"en": "/privacy/", "pt-BR": "/pt-br/privacidade/"}),
            ("pt-br/privacidade/index.html", "pt-BR", "privacy", "/pt-br/privacidade/", {"en": "/privacy/", "pt-BR": "/pt-br/privacidade/"}),
        ]
        for rel, lang, pid, path, alts in pages:
            ui = UI[lang]
            title = ui["homeTitle"] if pid == "home" else ui["privacyTitle"]
            desc = ui["homeDesc"] if pid == "home" else ui["privacyDesc"]
            body = self.home(lang) if pid == "home" else self.privacy(lang)
            doc = self.head(lang, title, desc, path, alts, robots, pid == "home") + self.header(lang, pid, alts) + body + self.footer(lang)
            self.write(rel, self.with_csp(doc))
        doc = (self.head("en", UI["en"]["notFoundTitle"], "Page not found.", "/404.html", {"en": "/", "pt-BR": "/pt-br/"}, "noindex, follow", False)
               + self.header("en", "404", {"en": "/", "pt-BR": "/pt-br/"}) + self.not_found() + self.footer("en"))
        self.write("404.html", self.with_csp(doc))
        self.write("robots.txt", self.robots())
        self.write("sitemap.xml", self.sitemap())
        self.write("llms.txt", self.llms(False))
        self.write("llms-full.txt", self.llms(True))
        self.write("site.webmanifest", self.manifest())
        key = self.site.get("indexNow") or ""
        if not re.fullmatch(r"[0-9a-f]{32}", key):
            key = secrets.token_hex(16)
            self.site["indexNow"] = key
            (CONTENT / "site.json").write_text(json.dumps(self.site, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        self.write(f"{key}.txt", key)
        print(f"built {self.env} -> {self.out} (canonical {self.host})")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--env", choices=("prod", "test"), default="prod")
    ap.add_argument("--out", default=str(ROOT / "dist"))
    a = ap.parse_args()
    Site(a.env, Path(a.out)).build()


if __name__ == "__main__":
    main()
