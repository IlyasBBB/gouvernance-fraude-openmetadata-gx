"""Mise en page du rapport de projet : style « rapport d'ingénieur », imprimé en PDF avec Paged.js.

- chapitres numérotés (1, 2…), sections (1.1, 1.2…), figures et tableaux numérotés par chapitre (Figure 4.2) ;
- en-tête de page avec le chapitre courant, numéro de page centré en pied ;
- sommaire, liste des figures et liste des tableaux avec points de conduite et numéros de page (Paged.js) ;
- renvois croisés : ref("cle") donne le numéro d'une figure, d'un tableau ou d'un chapitre (deux passes).

Paged.js (MIT) est installé par npm dans src/restitution/node_modules ; l'impression passe par Chromium (Playwright).
"""
import base64
import tempfile
from html import escape
from pathlib import Path

from playwright.sync_api import sync_playwright

ICI = Path(__file__).resolve().parent
POLICES = ICI / "polices"
PAGED = ICI / "node_modules" / "pagedjs" / "dist" / "paged.polyfill.js"


def police(fichier):
    return base64.b64encode((POLICES / fichier).read_bytes()).decode()


class Document:
    def __init__(self, refs=None):
        self.refs_connues = refs or {}
        self.refs = {}
        self.chap = self.sec = self.fig = self.tab = 0
        self.toc, self.figures, self.tableaux = [], [], []

    # ---------------------------------------------------------------- titres
    def chapitre(self, titre, cle=None):
        self.chap += 1
        self.sec = self.fig = self.tab = 0
        ident = f"c{self.chap}"
        self.toc.append((1, str(self.chap), titre, ident))
        if cle:
            self.refs[cle] = str(self.chap)
        return (f'<h1 class="chap" id="{ident}"><span class="num">{self.chap}</span>'
                f'<span class="titre">{escape(titre)}</span></h1><div class="rh">{self.chap}. {escape(titre)}</div>')

    def non_numerote(self, titre, ident):
        self.toc.append((1, "", titre, ident))
        return f'<h1 class="chap sans-num" id="{ident}"><span class="titre">{escape(titre)}</span></h1><div class="rh">{escape(titre)}</div>'

    def section(self, titre, cle=None):
        self.sec += 1
        num = f"{self.chap}.{self.sec}" if self.chap else ""
        ident = f"s{self.chap}-{self.sec}"
        self.toc.append((2, num, titre, ident))
        if cle:
            self.refs[cle] = num
        return f'<h2 id="{ident}"><span class="num">{num}</span>{escape(titre)}</h2>'

    def partie(self, numero, titre, texte):
        ident = f"partie{numero}"
        self.toc.append((0, f"Partie {numero}", titre, ident))
        return (f'<section class="partie" id="{ident}"><div class="rh">Partie {numero} · {escape(titre)}</div><p class="partie-num">Partie {numero}</p>'
                f'<h1 class="partie-titre">{escape(titre)}</h1><div class="partie-texte">{texte}</div></section>')

    # ---------------------------------------------------------------- figures et tableaux
    def tableau(self, entetes, lignes, legende, largeurs=None, gauche=None, classe="", cle=None):
        self.tab += 1
        num = f"{self.chap}.{self.tab}" if self.chap else f"A.{self.tab}"
        ident = f"t{num.replace('.', '-')}"
        self.tableaux.append((num, legende, ident))
        if cle:
            self.refs[cle] = num
        col = "".join(f'<col style="width:{w}%">' for w in largeurs) if largeurs else ""
        al = lambda i: ' class="d"' if gauche is not None and i >= gauche else ""
        tete = "".join(f"<th{al(i)}>{h}</th>" for i, h in enumerate(entetes))
        corps = "".join("<tr>" + "".join(f"<td{al(i)}>{c}</td>" for i, c in enumerate(l)) + "</tr>" for l in lignes)
        if len(lignes) <= 14:
            classe += " garder"
        return (f'<table class="{classe}" id="{ident}"><caption><span class="lab">Tableau {num}</span> – {legende}</caption>'
                f"<colgroup>{col}</colgroup><thead><tr>{tete}</tr></thead><tbody>{corps}</tbody></table>")

    def figure(self, chemin, legende, largeur=100, cle=None):
        self.fig += 1
        num = f"{self.chap}.{self.fig}"
        ident = f"f{num.replace('.', '-')}"
        self.figures.append((num, legende, ident))
        if cle:
            self.refs[cle] = num
        return (f'<figure id="{ident}"><img src="{Path(chemin).resolve().as_uri()}" style="width:{largeur}%" '
                f'alt="{escape(legende)}"><figcaption><span class="lab">Figure {num}</span> – {legende}</figcaption></figure>')

    def figure_svg(self, svg, legende, cle=None):
        self.fig += 1
        num = f"{self.chap}.{self.fig}"
        ident = f"f{num.replace('.', '-')}"
        self.figures.append((num, legende, ident))
        if cle:
            self.refs[cle] = num
        return (f'<figure id="{ident}">{svg}<figcaption><span class="lab">Figure {num}</span> – {legende}</figcaption></figure>')

    def ref(self, cle):
        return self.refs_connues.get(cle, "?")

    # ---------------------------------------------------------------- tables des matières
    def sommaire(self):
        lignes = []
        for niveau, num, titre, ident in self.toc:
            if ident in ("sommaire",):
                continue
            lignes.append(f'<li class="n{niveau}"><a href="#{ident}"><span class="tn">{num}</span>'
                          f'<span class="tt">{escape(titre)}</span><span class="pts"></span></a></li>')
        return f'<ul class="toc">{"".join(lignes)}</ul>'

    def liste(self, elements, mot):
        lignes = "".join(f'<li class="n2"><a href="#{i}"><span class="tn">{mot} {n}</span>'
                         f'<span class="tt">{l}</span><span class="pts"></span></a></li>' for n, l, i in elements)
        return f'<ul class="toc liste">{lignes}</ul>'


def code(x):
    return f"<code>{escape(x)}</code>"


def styles(titre_court):
    return f"""
@font-face {{ font-family: "EB Garamond"; src: url(data:font/woff2;base64,{police('eb-garamond-latin.woff2')}) format("woff2"); font-weight: 400 800; }}
@font-face {{ font-family: "Public Sans"; src: url(data:font/woff2;base64,{police('public-sans-latin.woff2')}) format("woff2"); font-weight: 100 900; }}
:root {{ --encre: #1A1A1A; --gris: #4D4D4D; --filet: #9A9A9A; --bleu: #1F3A5F; }}
@page {{
  size: A4; margin: 26mm 21mm 22mm 23mm;
  @top-left {{ content: element(entete); font: 8.5pt "Public Sans", sans-serif; color: var(--gris);
              border-bottom: 0.5pt solid var(--filet); padding-bottom: 2mm; vertical-align: bottom; }}
  @top-right {{ content: "{titre_court}"; font: 8.5pt "Public Sans", sans-serif; color: var(--gris);
               border-bottom: 0.5pt solid var(--filet); padding-bottom: 2mm; vertical-align: bottom; }}
  @bottom-center {{ content: counter(page); font: 9.5pt "EB Garamond", serif; color: var(--encre); }}
}}
@page couverture {{ margin: 0; @top-left {{ content: none; border: 0; }} @top-right {{ content: none; border: 0; }}
                    @bottom-center {{ content: none; }} }}
@page partie {{ @top-left {{ content: none; border: 0; }} @top-right {{ content: none; border: 0; }}
                @bottom-center {{ content: none; }} }}
html {{ -webkit-print-color-adjust: exact; print-color-adjust: exact; }}
body {{ margin: 0; font-family: "EB Garamond", Georgia, serif; font-size: 11.5pt; line-height: 1.42; color: var(--encre);
       text-align: justify; hyphens: auto; font-variant-numeric: lining-nums; }}
p {{ margin: 0 0 2.4mm; orphans: 3; widows: 3; }}
p + p {{ text-indent: 0; }}
a {{ color: inherit; text-decoration: none; }}
h1.chap {{ break-before: page; font-family: "Public Sans", sans-serif; font-weight: 700;
          font-size: 19pt; color: var(--bleu); margin: 0 0 8mm; padding-bottom: 3mm; border-bottom: 1.2pt solid var(--bleu);
          text-align: left; hyphens: none; }}
h1.chap .num {{ display: inline-block; min-width: 11mm; }}
.rh {{ position: running(entete); font: 8.5pt "Public Sans", sans-serif; color: var(--gris); text-align: left; }}
th, td {{ text-align: left !important; text-align-last: left !important; hyphens: none; }}
td.d, th.d {{ text-align: right !important; text-align-last: right !important; }}
h1, h2, h3, caption, figcaption, .toc, .couverture, .partie {{ text-align: left !important; text-align-last: left !important; }}
p, li, dd {{ text-align-last: left !important; }}
dt {{ text-align: left !important; text-align-last: left !important; }}
h2 {{ font-family: "Public Sans", sans-serif; font-weight: 600; font-size: 12.5pt; color: var(--bleu); margin: 6mm 0 2.4mm;
     break-after: avoid; text-align: left; hyphens: none; }}
h2 .num {{ display: inline-block; min-width: 11mm; }}
h3 {{ font-family: "Public Sans", sans-serif; font-weight: 600; font-size: 10.5pt; margin: 4mm 0 1.5mm; break-after: avoid; }}
ul, ol {{ margin: 0 0 2.6mm; padding-left: 6mm; }}
li {{ margin-bottom: 1.2mm; }}
code {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 9pt; color: #2B2B2B; hyphens: none; }}
pre {{ font-family: Consolas, "Cascadia Mono", monospace; font-size: 8.6pt; line-height: 1.35; border: 0.5pt solid var(--filet);
      padding: 3mm 4mm; white-space: pre-wrap; break-inside: avoid; text-align: left !important; text-align-last: left !important; }}
table {{ width: 100%; border-collapse: collapse; margin: 3mm 0 5mm; font-family: "Public Sans", sans-serif; font-size: 8.4pt;
        line-height: 1.35; text-align: left; hyphens: manual; }}
table.garder {{ break-inside: avoid; }}
caption {{ caption-side: top; text-align: left; font-family: "EB Garamond", serif; font-size: 10pt; padding-bottom: 1.8mm; }}
caption .lab, figcaption .lab {{ font-weight: 700; }}
thead th {{ font-weight: 600; border-top: 1pt solid var(--encre); border-bottom: 0.6pt solid var(--encre); padding: 1.5mm 2mm;
           vertical-align: bottom; }}
td {{ padding: 1.3mm 2mm; vertical-align: top; overflow-wrap: anywhere; }}
tbody tr:last-child td {{ border-bottom: 1pt solid var(--encre); }}
tr {{ break-inside: avoid; }}
td.d, th.d {{ text-align: right; font-variant-numeric: tabular-nums; }}
table.petit {{ font-size: 7.8pt; }}
td code {{ font-size: 7.8pt; }}
figure {{ margin: 4mm 0 5mm; break-inside: avoid; text-align: center; }}
figure img {{ display: block; margin: 0 auto; border: 0.4pt solid #C8C8C8; }}
figcaption {{ font-size: 10pt; margin-top: 2mm; text-align: center; padding: 0 6mm; }}
figure svg {{ width: 100%; height: auto; }}
.encadre {{ border-left: 2pt solid var(--bleu); padding: 1mm 0 1mm 4mm; margin: 3mm 0 4mm; }}
/* couverture */
section.couverture {{ height: 297mm; overflow: hidden; box-sizing: border-box; padding: 30mm 25mm 25mm 28mm; display: flex;
                     flex-direction: column; text-align: left; }}
.couverture .ecole {{ font-family: "Public Sans", sans-serif; font-size: 11pt; font-weight: 600; letter-spacing: .03em; color: var(--bleu); }}
.couverture .option {{ font-family: "Public Sans", sans-serif; font-size: 9.5pt; color: var(--gris); margin-top: 1mm; }}
.couverture .type {{ margin-top: 60mm; font-family: "Public Sans", sans-serif; font-size: 10pt; letter-spacing: .12em;
                    text-transform: uppercase; color: var(--gris); }}
.couverture h1 {{ font-family: "EB Garamond", serif; font-weight: 600; font-size: 30pt; line-height: 1.12; margin: 4mm 0 5mm;
                 color: var(--encre); hyphens: none; text-align: left; }}
.couverture .sous-titre {{ font-size: 13.5pt; line-height: 1.4; color: var(--gris); max-width: 150mm; text-align: left; hyphens: none; }}
.couverture .trait {{ width: 40mm; border-top: 2pt solid var(--bleu); margin: 8mm 0; }}
.couverture .bas {{ margin-top: auto; font-family: "Public Sans", sans-serif; font-size: 9.5pt; line-height: 1.6; }}
.couverture .bas b {{ display: inline-block; min-width: 30mm; font-weight: 600; }}
/* parties */
section.partie {{ break-before: page; padding-top: 70mm; text-align: left; }}
.partie-num {{ font-family: "Public Sans", sans-serif; font-size: 11pt; letter-spacing: .12em; text-transform: uppercase; color: var(--gris); }}
h1.partie-titre {{ font-family: "EB Garamond", serif; font-weight: 600; font-size: 26pt;
                  color: var(--bleu); margin: 3mm 0 8mm; hyphens: none; }}
.partie-texte {{ max-width: 135mm; font-size: 12pt; }}
/* sommaire et listes */
ul.toc {{ list-style: none; padding: 0; margin: 0 0 6mm; font-family: "Public Sans", sans-serif; font-size: 9.6pt; text-align: left; }}
ul.toc li {{ margin: 0; }}
ul.toc a {{ display: flex; align-items: baseline; }}
ul.toc a::after {{ content: target-counter(attr(href url), page); min-width: 8mm; text-align: right; }}
ul.toc .tt {{ flex: 0 1 auto; }}
ul.toc .pts {{ flex: 1 1 auto; border-bottom: 0.8pt dotted #8A8A8A; margin: 0 1.5mm; transform: translateY(-0.8mm); min-width: 6mm; }}
ul.toc li.n0 {{ margin-top: 4mm; font-weight: 700; color: var(--bleu); text-transform: uppercase; font-size: 8.8pt; letter-spacing: .05em; }}
ul.toc li.n0 .tn {{ min-width: 18mm; }}
ul.toc li.n1 {{ margin-top: 2.2mm; font-weight: 600; }}
ul.toc li.n2 {{ padding-left: 11mm; font-size: 9pt; color: #2B2B2B; }}
ul.toc .tn {{ display: inline-block; min-width: 11mm; }}
ul.toc.liste li.n2 {{ padding-left: 0; margin-bottom: 1mm; }}
ul.toc.liste .tn {{ min-width: 23mm; }}
dl.glossaire {{ margin: 0; font-size: 10.5pt; }}
dl.glossaire dt {{ font-weight: 600; margin-top: 2.4mm; break-after: avoid; font-family: "Public Sans", sans-serif; font-size: 9.5pt; }}
dl.glossaire dt .id {{ font-weight: 400; color: var(--gris); margin-left: 1.5mm; }}
dl.glossaire dd {{ margin: 0.6mm 0 0 0; }}
svg .boite {{ fill: #FFFFFF; stroke: var(--bleu); stroke-width: 1; }}
svg .boite.p1 {{ fill: #EEF2F7; }}
svg .t1 {{ font-family: "Public Sans", sans-serif; font-size: 10.5px; font-weight: 600; fill: var(--encre); }}
svg .t2 {{ font-family: "Public Sans", sans-serif; font-size: 8.6px; fill: var(--gris); }}
svg .fl {{ stroke: #555; stroke-width: 1; }}
"""


def html_complet(corps, titre, titre_court, auteur):
    import re
    corps = re.sub(r"\b(p\.|art\.) (\d)", r"\1&nbsp;\2", corps)   # « p. 66 » jamais coupé en fin de ligne
    return (f'<!doctype html><html lang="fr"><head><meta charset="utf-8"><meta name="author" content="{auteur}">'
            f"<title>{escape(titre)}</title><style>{styles(titre_court)}</style>"
            f'<script src="{PAGED.as_uri()}"></script></head><body>{corps}</body></html>')


def imprimer(html, chemin_pdf):
    """Laisse Paged.js paginer, puis imprime avec Chromium. Renvoie le nombre de pages."""
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        fichier = Path(tmp) / "rapport.html"
        fichier.write_text(html, encoding="utf-8")
        navigateur = p.chromium.launch()
        page = navigateur.new_page()
        page.goto(fichier.as_uri(), wait_until="load")
        page.wait_for_function("document.querySelectorAll('.pagedjs_page').length > 0", timeout=120000)
        # attendre que le nombre de pages se stabilise
        avant = -1
        for _ in range(60):
            n = page.evaluate("document.querySelectorAll('.pagedjs_page').length")
            if n == avant:
                break
            avant = n
            page.wait_for_timeout(1500)
        page.pdf(path=str(chemin_pdf), prefer_css_page_size=True, print_background=True)
        navigateur.close()
        return avant


def imprimer_simple(html, chemin_pdf):
    """Impression directe par Chromium, sans Paged.js (page de couverture)."""
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        fichier = Path(tmp) / "couverture.html"
        fichier.write_text(html.replace(f'<script src="{PAGED.as_uri()}"></script>', ""), encoding="utf-8")
        navigateur = p.chromium.launch()
        page = navigateur.new_page()
        page.goto(fichier.as_uri(), wait_until="load")
        page.wait_for_timeout(300)
        page.pdf(path=str(chemin_pdf), format="A4", print_background=True, margin={"top": "0", "right": "0", "bottom": "0", "left": "0"})
        navigateur.close()
