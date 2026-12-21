"""Figures de la phase 1, à partir de livrables/phase1/resultats_pilote.json.

Direction visuelle des livrables du projet : papier crème, encre sombre, filets discrets.
Couleurs (palette validée : clarté, chroma, daltonisme, contraste sur le fond crème) :
règles actuelles = brique, modèle retenu = pétrole, régression logistique = ocre.
"""
import json
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import SORTIE  # noqa: E402

FOND, ENCRE, FILET, ENCRE_2 = "#FFFFFF", "#1C1F24", "#C8C8C8", "#5A5F66"
REGLES, MODELE, LOGISTIQUE = "#B04432", "#0E7C9E", "#A87616"
DOSSIER = SORTIE / "figures"
VIRGULE = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))
REGIONS_COURTES = {"Béni Mellal-Khénifra": "Béni Mellal", "Casablanca-Settat": "Casablanca", "Fès-Meknès": "Fès",
                   "Laâyoune-Sakia El Hamra": "Laâyoune", "Marrakech-Safi": "Marrakech", "Oriental": "Oriental",
                   "Rabat-Salé-Kénitra": "Rabat", "Souss-Massa": "Souss-Massa", "Tanger-Tétouan-Al Hoceïma": "Tanger"}


def fr(v, decimales=1):
    return f"{v:,.{decimales}f}".replace(",", " ").replace(".", ",")

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": FILET, "axes.labelcolor": ENCRE_2,
    "xtick.color": ENCRE_2, "ytick.color": ENCRE_2, "text.color": ENCRE, "axes.facecolor": FOND,
    "figure.facecolor": FOND, "savefig.facecolor": FOND, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": FILET, "grid.linewidth": 0.5, "grid.alpha": 0.6, "axes.axisbelow": True,
})


def _sauver(fig, nom):
    DOSSIER.mkdir(parents=True, exist_ok=True)
    fig.savefig(DOSSIER / nom, dpi=200, bbox_inches="tight")
    plt.close(fig)


def comparaison(r):
    """Pilote : part de la fraude bloquée et alertes, pour chaque système. Deux graphiques, pas de double axe."""
    p = r["pilote"]
    autre = "logistique" if r["modele_retenu"] == "boosting" else "boosting"
    systemes = [("Règles actuelles", p["regles"], REGLES),
                (f"{'Régression logistique' if autre == 'logistique' else 'Gradient boosting'}", p["autres_candidats"][autre], LOGISTIQUE),
                (f"Modèle retenu ({'gradient boosting' if r['modele_retenu'] == 'boosting' else 'logistique'})", p["modele"], MODELE)]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4))
    for ax, cle, titre, fmt in ((axes[0], "part_fraude_bloquee_montant", "Fraude bloquée (% du montant)", lambda v: fr(v) + " %"),
                                (axes[1], "alertes", "Alertes en 6 mois", lambda v: fr(v, 0))):
        noms = [s[0] for s in systemes]
        valeurs = [s[1][cle] for s in systemes]
        barres = ax.barh(noms, valeurs, color=[s[2] for s in systemes], height=0.55, edgecolor=FOND, linewidth=2)
        for b, v in zip(barres, valeurs):
            ax.text(b.get_width(), b.get_y() + b.get_height() / 2, "  " + fmt(v),
                    va="center", color=ENCRE, fontsize=9)
        ax.set_title(titre, loc="left", fontsize=10.5, color=ENCRE)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(valeurs) * 1.25)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fr(v, 0)))
        if cle == "part_fraude_bloquee_montant":
            ax.axvline(50, color=ENCRE_2, linestyle="--", linewidth=1)
            ax.text(51, 0.5, "seuil de go : 50 %", color=ENCRE_2, fontsize=8, va="center")
        else:
            ax.set_yticklabels([])
    fig.tight_layout()
    _sauver(fig, "p1_comparaison_pilote.png")


def suivi(r):
    mois = [m["mois"] for m in r["suivi_mensuel"]]
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.3), gridspec_kw={"width_ratios": [1.4, 1]})
    ax = axes[0]
    ax.plot(mois, [m["bloquee_regles_montant"] for m in r["suivi_mensuel"]], color=REGLES, lw=2, marker="o", ms=5, label="Règles actuelles")
    ax.plot(mois, [m["bloquee_modele_montant"] for m in r["suivi_mensuel"]], color=MODELE, lw=2, marker="o", ms=5, label="Modèle retenu")
    ax.axhline(50, color=ENCRE_2, linestyle="--", linewidth=1)
    ax.set_ylim(0, 100)
    ax.set_title("Fraude bloquée par mois du pilote (% du montant)", loc="left", fontsize=10.5)
    ax.legend(frameon=False, fontsize=8.5, loc="lower left")
    ax.tick_params(axis="x", labelrotation=0, labelsize=8)
    ax = axes[1]
    psi = [m["psi_max"] for m in r["suivi_mensuel"]]
    ax.bar(mois, psi, color=MODELE, width=0.6, edgecolor=FOND, linewidth=2)
    ax.axhline(0.10, color=LOGISTIQUE, linestyle="--", linewidth=1)
    ax.axhline(0.25, color=REGLES, linestyle="--", linewidth=1)
    ax.text(-0.45, 0.103, "seuil d'analyse 0,10", color=ENCRE_2, fontsize=7.5, ha="left", va="bottom")
    ax.text(-0.45, 0.253, "seuil d'arrêt 0,25", color=ENCRE_2, fontsize=7.5, ha="left", va="bottom")
    ax.set_ylim(0, 0.32)
    ax.yaxis.set_major_formatter(VIRGULE)
    ax.set_title("Dérive des variables (PSI le plus élevé)", loc="left", fontsize=10.5)
    ax.tick_params(axis="x", labelsize=7, labelrotation=45)
    fig.tight_layout()
    _sauver(fig, "p1_suivi_mensuel.png")


def importance(r):
    t = r["importance_variables"][:10][::-1]
    fig, ax = plt.subplots(figsize=(8.2, 3.6))
    ax.barh([x["libelle"] for x in t], [x["importance"] for x in t], color=MODELE, height=0.6, edgecolor=FOND, linewidth=2)
    ax.set_title("Les 10 variables les plus utiles au modèle", loc="left", fontsize=10.5)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_xlabel("baisse de la précision moyenne quand on brouille la variable", fontsize=8.5)
    ax.xaxis.set_major_formatter(VIRGULE)
    fig.tight_layout()
    _sauver(fig, "p1_importance_variables.png")


def equite(r):
    fig, axes = plt.subplots(1, 2, figsize=(9.2, 3.4), gridspec_kw={"width_ratios": [1, 1.6]})
    for ax, axe, titre in ((axes[0], "tranche_age", "Par tranche d'âge"), (axes[1], "region", "Par région")):
        lignes = r["equite"][axe]
        groupes = [l["groupe"] for l in lignes if l["systeme"] == "modele"]
        import numpy as np
        x = np.arange(len(groupes))
        for k, (sys_, couleur, nom) in enumerate((("regles", REGLES, "Règles actuelles"), ("modele", MODELE, "Modèle retenu"))):
            v = [next(l["taux_pct"] for l in lignes if l["systeme"] == sys_ and l["groupe"] == g) for g in groupes]
            ax.bar(x + (k - 0.5) * 0.38, v, width=0.36, color=couleur, label=nom, edgecolor=FOND, linewidth=1.5)
        ax.set_xticks(x)
        ax.set_xticklabels([REGIONS_COURTES.get(g, g) for g in groupes],
                           fontsize=7.5 if axe == "region" else 8.5, rotation=35 if axe == "region" else 0,
                           ha="right" if axe == "region" else "center")
        ax.yaxis.set_major_formatter(VIRGULE)
        ax.set_title(f"Cartes bloquées à tort (%) · {titre.lower()}", loc="left", fontsize=10)
        ax.grid(axis="x", visible=False)
    axes[0].legend(frameon=False, fontsize=8, loc="upper left", bbox_to_anchor=(0, -0.12), ncol=2)
    fig.tight_layout()
    _sauver(fig, "p1_equite.png")


def robustesse(r):
    t = r["robustesse"]
    fig, ax = plt.subplots(figsize=(8.2, 2.9))
    noms = [x["test"] for x in t][::-1]
    valeurs = [x["bloquee_montant"] for x in t][::-1]
    couleurs = [MODELE if x.startswith("T0") else ENCRE_2 for x in noms]
    barres = ax.barh(noms, valeurs, color=couleurs, height=0.55, edgecolor=FOND, linewidth=2)
    for b, v in zip(barres, valeurs):
        ax.text(b.get_width(), b.get_y() + b.get_height() / 2, "  " + fr(v) + " %", va="center", fontsize=9,
                bbox=dict(facecolor=FOND, edgecolor="none", pad=0.5))
    ax.axvline(50, color=ENCRE_2, linestyle="--", linewidth=1)
    ax.set_xlim(0, 100)
    ax.set_title("Fraude bloquée (% du montant) quand le fraudeur s'adapte", loc="left", fontsize=10.5)
    ax.grid(axis="y", visible=False)
    ax.tick_params(axis="y", labelsize=8.5)
    fig.tight_layout()
    _sauver(fig, "p1_robustesse.png")


def tout():
    r = json.load(open(SORTIE / "resultats_pilote.json", encoding="utf-8"))
    for f in (comparaison, suivi, importance, equite, robustesse):
        f(r)
    return sorted(p.name for p in DOSSIER.glob("p1_*.png"))


if __name__ == "__main__":
    print(tout())
