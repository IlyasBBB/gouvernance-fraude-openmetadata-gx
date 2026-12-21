"""Mise en page LaTeX du rapport de projet : même contenu que la version HTML, compilé avec XeLaTeX.

Le texte du rapport est écrit dans rapport_projet.py et rapport_phase2.py avec quelques balises simples (<p>, <b>,
<code>, listes, tableaux par Document.tableau). Ce module fournit un Document qui produit du LaTeX (chapitres, sections,
longtable, figures, renvois \\ref) et convertit les balises du texte. La numérotation, le sommaire, les listes des figures
et des tableaux, les en-têtes et les renvois sont faits par LaTeX lui-même.
"""
import re
import shutil
import subprocess
from html import unescape
from pathlib import Path

ICI = Path(__file__).resolve().parent

SPECIAUX = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#", "_": r"\_",
            "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}",
            "\xa0": "~", "\u202f": "\\,", "≥": r"$\geq$", "≤": r"$\leq$", "→": r"$\rightarrow$", "×": r"$\times$",
            "≈": r"$\approx$", "−": r"\textminus{}", "✓": r"$\checkmark$"}


def echapper(texte):
    return "".join(SPECIAUX.get(c, c) for c in texte)


class Latex:
    """Convertit les fragments HTML du rapport en LaTeX ; les blocs déjà en LaTeX sont protégés par un marqueur."""

    def __init__(self):
        self.bruts = {}

    def brut(self, tex):
        cle = f"\x00{len(self.bruts)}\x00"
        self.bruts[cle] = tex
        return cle

    def convertir(self, html):
        # blocs à traiter d'un seul tenant
        html = re.sub(r"<pre>(.*?)</pre>", lambda m: self.brut("\\begin{verbatim}\n" + unescape(m.group(1)).strip("\n") + "\n\\end{verbatim}"),
                      html, flags=re.S)
        html = re.sub(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>",
                      lambda m: self.brut("\\item[" + self.convertir(m.group(1)) + "] " + self.convertir(m.group(2)) + "\n"), html, flags=re.S)
        html = re.sub(r"<h2>(.*?)</h2>", lambda m: self.brut(
            f"\\section*{{{self.convertir(m.group(1))}}}\\addcontentsline{{toc}}{{section}}{{{self.convertir(m.group(1))}}}\n"), html, flags=re.S)
        html = re.sub(r'<a href="([^"]+)">(.*?)</a>', lambda m: self.brut(f"\\href{{{m.group(1)}}}{{{self.convertir(m.group(2))}}}"), html, flags=re.S)
        sortie, pile = [], []
        for morceau in re.split(r"(<[^>]+>|\x00\d+\x00)", html):
            if not morceau:
                continue
            if morceau in self.bruts:
                sortie.append(self.bruts[morceau])
                continue
            m = re.match(r"<(/?)([a-z0-9]+)([^>]*)>", morceau)
            if not m:
                sortie.append(echapper(unescape(morceau)))
                continue
            ferme, balise, attributs = m.groups()
            ouvre = {"b": "\\textbf{", "strong": "\\textbf{", "i": "\\emph{", "em": "\\emph{", "sup": "\\textsuperscript{",
                     "code": "\\texttt{", "ul": "\n\\begin{itemize}\n", "ol": "\n\\begin{enumerate}\n", "li": "\\item ",
                     "dl": "\n\\begin{description}[style=nextline,font=\\normalfont\\bfseries]\n", "p": "\n\n"}
            fin = {"b": "}", "strong": "}", "i": "}", "em": "}", "sup": "}", "code": "}", "ul": "\n\\end{itemize}\n",
                   "ol": "\n\\end{enumerate}\n", "li": "\n", "dl": "\n\\end{description}\n", "p": "\n\n"}
            if balise == "br":
                sortie.append("\\newline ")
            elif balise == "span" and "id" in attributs and not ferme:
                sortie.append("\\quad\\textmd{\\small ")
                pile.append("span-id")
            elif balise == "span" and ferme and pile and pile[-1] == "span-id":
                pile.pop()
                sortie.append("}")
            elif ferme:
                sortie.append(fin.get(balise, ""))
            else:
                sortie.append(ouvre.get(balise, ""))
        tex = "".join(sortie)
        # \texttt : coupures permises après _ / . (identifiants longs)
        tex = re.sub(r"\\texttt\{((?:[^{}]|\{[^{}]*\})*)\}",
                     lambda m: "\\texttt{" + m.group(1).replace("\\_", "\\_\\allowbreak{}").replace("/", "/\\allowbreak{}").replace(".", ".\\allowbreak{}") + "}", tex)
        return tex


class Document:
    """Même interface que mise_en_page.Document, en LaTeX."""

    def __init__(self, refs=None, images=None):
        self.L = Latex()
        self.refs = {}
        self.chap = self.sec = self.fig = self.tab = 0
        self.figures, self.tableaux = [], []
        self.images = images if images is not None else []
        self.auto = 0

    def _label(self, cle):
        if not cle:
            self.auto += 1
            cle = f"auto{self.auto}"
        self.refs[cle] = cle
        return f"\\label{{{cle}}}"

    def chapitre(self, titre, cle=None):
        self.chap += 1
        return self.L.brut(f"\n\\chapter{{{self.L.convertir(titre)}}}{self._label(cle)}\n")

    def non_numerote(self, titre, ident):
        t = self.L.convertir(titre)
        return self.L.brut(f"\n\\chapter*{{{t}}}\\addcontentsline{{toc}}{{chapter}}{{{t}}}\\markboth{{{t}}}{{{t}}}\n")

    def section(self, titre, cle=None):
        return self.L.brut(f"\n\\section{{{self.L.convertir(titre)}}}{self._label(cle)}\n")

    def partie(self, numero, titre, texte):
        return self.L.brut(f"\n\\partie{{{self.L.convertir(titre)}}}{{{self.L.convertir(texte).strip()}}}\n")

    def tableau(self, entetes, lignes, legende, largeurs=None, gauche=None, classe="", cle=None):
        n = len(entetes)
        largeurs = largeurs or [100 / n] * n
        total = sum(largeurs)
        cols = []
        for i, w in enumerate(largeurs):
            align = "\\raggedleft" if gauche is not None and i >= gauche else "\\raggedright"
            cols.append(f">{{{align}\\arraybackslash}}p{{\\dimexpr{w / total:.4f}\\linewidth-2\\tabcolsep\\relax}}")
        c = self.L.convertir
        tete = " & ".join(f"\\textbf{{{c(h)}}}" for h in entetes) + " \\\\"
        corps = "\n".join(" & ".join(c(str(x)) for x in l) + " \\\\" for l in lignes)
        taille = "\\footnotesize" if "petit" in classe else "\\small"
        if len(lignes) <= 22:   # tableau court : jamais coupé entre deux pages
            return self.L.brut(
                f"\n\\begin{{table}}[H]{taille}\\caption{{{c(legende)}}}{self._label(cle)}\n"
                f"\\begin{{tabular}}{{@{{}}{''.join(cols)}@{{}}}}\n\\toprule\n{tete}\n\\midrule\n{corps}\n\\bottomrule\n\\end{{tabular}}\\end{{table}}\n")
        return self.L.brut(
            f"\n\\begingroup{taille}\\setlength{{\\LTpre}}{{6pt}}\\setlength{{\\LTpost}}{{8pt}}\n"
            f"\\begin{{longtable}}{{@{{}}{''.join(cols)}@{{}}}}\n"
            f"\\caption{{{c(legende)}}}{self._label(cle)}\\\\\n\\toprule\n{tete}\n\\midrule\n\\endfirsthead\n"
            f"\\multicolumn{{{n}}}{{@{{}}l}}{{\\footnotesize\\itshape Suite du tableau \\thetable}}\\\\\n\\toprule\n{tete}\n\\midrule\n\\endhead\n"
            f"\\bottomrule\n\\endlastfoot\n{corps}\n\\end{{longtable}}\\endgroup\n")

    def figure(self, chemin, legende, largeur=100, cle=None):
        self.images.append(Path(chemin))
        nom = f"img{len(self.images)}{Path(chemin).suffix}"
        return self.L.brut(
            f"\n\\begin{{figure}}[H]\\centering\\includegraphics[width={largeur / 100:.2f}\\linewidth]{{images/{nom}}}"
            f"\\caption{{{self.L.convertir(legende)}}}{self._label(cle)}\\end{{figure}}\n")

    def figure_tikz(self, tikz, legende, cle=None):
        return self.L.brut(f"\n\\begin{{figure}}[H]\\centering\n{tikz}\n\\caption{{{self.L.convertir(legende)}}}{self._label(cle)}\\end{{figure}}\n")

    def figure_svg(self, svg, legende, cle=None):     # le schéma SVG est redessiné en TikZ (voir schema_tikz)
        return self.figure_tikz(svg, legende, cle)

    def ref(self, cle):
        return self.L.brut(f"\\ref{{{cle}}}")


def schema_tikz(boites, fleches):
    """Le schéma de la chaîne de traitement, en TikZ, à partir des mêmes coordonnées que la version SVG (720 x 300)."""
    k = 0.0222   # cm par unité du viewBox : 720 unités -> 16 cm
    l = ["\\begin{tikzpicture}[x=" + f"{k}cm" + ",y=-" + f"{k}cm" + ",font=\\sffamily,>=Stealth]"]
    for x1, y1, x2, y2 in fleches:
        l.append(f"\\draw[->,gray!70!black,line width=0.5pt] ({x1},{y1}) -- ({x2},{y2});")
    for x, y, t, l1, l2, p1 in boites:
        remplissage = "gray!14" if p1 else "white"
        l.append(f"\\filldraw[fill={remplissage},draw=black!60,line width=0.5pt] ({x},{y}) rectangle ({x + 150},{y + 56});")
        l.append(f"\\node[anchor=north west,inner sep=0pt,align=left,text width={150 * k - 0.3:.2f}cm] at ({x + 7},{y + 7})"
                 f" {{\\scriptsize\\bfseries {echapper(t)}\\\\[1pt]\\tiny {echapper(l1)}\\\\\\tiny {echapper(l2)}}};")
    l.append("\\end{tikzpicture}")
    return "\n".join(l)


PREAMBULE = r"""\documentclass[11pt,a4paper,oneside]{report}
\usepackage{fontspec}
\usepackage[french]{babel}
\usepackage[a4paper,top=2.6cm,bottom=2.6cm,left=2.7cm,right=2.5cm,headheight=14pt]{geometry}
\usepackage{microtype,graphicx,float,booktabs,longtable,array,enumitem,xcolor,tikz,amssymb,textcomp}
\usetikzlibrary{arrows.meta}
\usepackage{fancyhdr,titlesec,caption,tocloft}
\usepackage[hidelinks,pdfauthor={AUTEUR},pdftitle={TITRE},pdfcreator={AUTEUR},pdfproducer={AUTEUR}]{hyperref}
\setmainfont{Latin Modern Roman}
\setsansfont{Latin Modern Sans}
\setmonofont{Latin Modern Mono}[Scale=0.95]
\linespread{1.08}
\setlength{\parindent}{0pt}
\setlength{\parskip}{0.55em}
\definecolor{titre}{HTML}{1A2A3A}
\captionsetup{font=small,labelfont=bf,labelsep=endash,justification=raggedright,singlelinecheck=false}
\captionsetup[longtable]{position=top,skip=4pt}
\captionsetup[table]{position=top,skip=4pt}
\renewcommand{\thetable}{\ifnum\value{chapter}=0 R.\arabic{table}\else\thechapter.\arabic{table}\fi}
\addto\captionsfrench{\renewcommand{\tablename}{Tableau}\renewcommand{\listtablename}{Liste des tableaux}
  \renewcommand{\listfigurename}{Liste des figures}\renewcommand{\contentsname}{Sommaire}}
% chapitres : numéro et titre sur une ligne, filet dessous
\titleformat{\chapter}[hang]{\normalfont\huge\bfseries\color{titre}}{\thechapter}{0.6em}{}[\vspace{2pt}{\color{black!50}\titlerule[0.6pt]}]
\titleformat{name=\chapter,numberless}[hang]{\normalfont\huge\bfseries\color{titre}}{}{0pt}{}[\vspace{2pt}{\color{black!50}\titlerule[0.6pt]}]
\titlespacing*{\chapter}{0pt}{0pt}{22pt}
\titleformat{\section}{\normalfont\Large\bfseries\color{titre}}{\thesection}{0.7em}{}
\titleformat{\subsection}{\normalfont\large\bfseries}{\thesubsection}{0.7em}{}
\titlespacing*{\section}{0pt}{16pt}{6pt}
\setcounter{tocdepth}{1}
\renewcommand{\cftchapleader}{\cftdotfill{\cftdotsep}}
\renewcommand{\cftpartleader}{\cftdotfill{\cftdotsep}}
\setlength{\cftbeforechapskip}{4pt}
% en-têtes : chapitre courant à gauche, titre court à droite, numéro de page centré en pied
\pagestyle{fancy}
\fancyhf{}
\renewcommand{\chaptermark}[1]{\markboth{\thechapter.\ #1}{}}
\fancyhead[L]{\footnotesize\itshape\nouppercase{\leftmark}}
\fancyhead[R]{\footnotesize\itshape Rapport de projet}
\fancyfoot[C]{\small\thepage}
\renewcommand{\headrulewidth}{0.4pt}
\fancypagestyle{plain}{\fancyhf{}\fancyfoot[C]{\small\thepage}\renewcommand{\headrulewidth}{0pt}}
\setlist{itemsep=2pt,topsep=4pt}
\renewcommand{\arraystretch}{1.25}
% page de partie : numéro, titre et texte d'introduction
\newcommand{\partie}[2]{\clearpage\thispagestyle{empty}\refstepcounter{part}%
  \addcontentsline{toc}{part}{Partie \thepart\quad #1}\markboth{Partie \thepart}{}%
  \vspace*{0.28\textheight}{\large\scshape Partie \thepart}\par\vspace{6pt}%
  {\color{titre}\rule{\linewidth}{0.8pt}}\par\vspace{10pt}%
  {\LARGE\bfseries\color{titre} #1\par}\vspace{14pt}%
  \begin{minipage}{0.86\linewidth}\normalsize #2\end{minipage}\clearpage}
\renewcommand{\thepart}{\Roman{part}}
\hyphenation{Open-Meta-da-ta pseu-do-ny-mi-sa-tion}
"""


def page_de_garde(auteur, date, depot, outils, donnees):
    return rf"""
\begin{{titlepage}}
\centering
{{\large\scshape École Centrale Casablanca}}\par\vspace{{3pt}}
{{\small Option S2D, sciences des données\quad·\quad Stratégie et gouvernance de la data et de l'IA}}\par
\vspace{{0.2\textheight}}
{{\scshape Rapport de projet}}\par\vspace{{14pt}}
{{\color{{titre}}\rule{{0.8\linewidth}}{{0.8pt}}}}\par\vspace{{16pt}}
{{\huge\bfseries\color{{titre}} Gouvernance des données et de l'IA\\[4pt] pour la détection de la fraude\\[4pt] aux paiements\par}}
\vspace{{16pt}}{{\color{{titre}}\rule{{0.8\linewidth}}{{0.8pt}}}}\par\vspace{{18pt}}
\begin{{minipage}}{{0.78\linewidth}}\centering\normalsize\itshape
Des prérequis data au déploiement sur tous les canaux : catalogue OpenMetadata, contrôles Great Expectations,
classification et pseudonymisation, score qualité, modèles gouvernés, levée des silos et décisions du comité IA
\end{{minipage}}
\vfill
\begin{{tabular}}{{@{{}}r@{{\quad}}p{{0.72\linewidth}}@{{}}}}
\textbf{{Auteur}} & {echapper(auteur)} \\
\textbf{{Date}} & {echapper(date)} \\
\textbf{{Dépôt}} & \texttt{{{echapper(depot)}}} \\
\textbf{{Outils}} & {echapper(outils)} \\
\textbf{{Données}} & {echapper(donnees)} \\
\end{{tabular}}
\end{{titlepage}}
"""


def compiler(source_tex, images, sortie_pdf, dossier):
    """Copie les images, compile deux fois avec XeLaTeX (renvois et sommaire), puis une troisième pour les numéros de page."""
    dossier = Path(dossier)
    (dossier / "images").mkdir(parents=True, exist_ok=True)
    for i, chemin in enumerate(images, 1):
        shutil.copy(chemin, dossier / "images" / f"img{i}{Path(chemin).suffix}")
    (dossier / "rapport.tex").write_text(source_tex, encoding="utf-8")
    for _ in range(3):
        r = subprocess.run(["xelatex", "-interaction=nonstopmode", "-halt-on-error", "rapport.tex"], cwd=dossier,
                           capture_output=True, text=True, encoding="utf-8", errors="replace")
        if r.returncode != 0:
            journal = (dossier / "rapport.log").read_text(encoding="utf-8", errors="replace")
            erreur = journal[journal.find("\n!"):][:2000] if "\n!" in journal else r.stdout[-2000:]
            raise SystemExit("Échec de XeLaTeX :\n" + erreur)
    shutil.copy(dossier / "rapport.pdf", sortie_pdf)
    journal = (dossier / "rapport.log").read_text(encoding="utf-8", errors="replace")
    return [l for l in journal.splitlines() if "Missing character" in l]
