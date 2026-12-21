"""Figures de la phase 2, à partir de livrables/phase2/resultats_deploiement.json.

Même direction visuelle et même palette que la phase 1 (src/phase1/figures.py) : règles actuelles = brique,
déploiement = pétrole ; ocre pour le modèle sans les variables croisées.
"""
import json
import sys
from pathlib import Path

RACINE = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(RACINE / "src" / "phase1"))
import figures as f1  # noqa: E402
from figures import ENCRE, ENCRE_2, FOND, LOGISTIQUE, MODELE, REGLES, fr, plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

SORTIE = RACINE / "livrables" / "phase2"
f1.DOSSIER = SORTIE / "figures"
VARIABLES_CROISEES = {"log_min_depuis_nouvel_appareil_enrole", "log_min_depuis_ajout_beneficiaire", "log_min_depuis_changement_plafond",
                      "log_min_depuis_changement_telephone", "log_min_depuis_echec_connexion",
                      "log_min_depuis_fraude_carte_confirmee", "log_min_depuis_alerte_carte", "beneficiaire_mule_connu"}


def _barres_groupees(ax, noms, a, b, la, lb):
    import numpy as np
    y = np.arange(len(noms))
    h = 0.36
    for dec, vals, coul, lab in ((-h / 2, a, REGLES, la), (h / 2, b, MODELE, lb)):
        barres = ax.barh(y + dec, vals, height=h, color=coul, edgecolor=FOND, linewidth=1.5, label=lab)
        for bar, v in zip(barres, vals):
            ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, "  " + fr(v) + " %", va="center", fontsize=8.5, color=ENCRE)
    ax.set_yticks(y, noms)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)


def tous_canaux(r):
    pt = {t["canal"]: t for t in r["pilote_canaux"]["par_type"]}
    c = r["pilote_cartes_v1_1"]
    noms = ["Cartes", "Virements instantanés", "Paiements mobiles", "Tous canaux"]
    regles = [c["regles"]["part_fraude_bloquee_montant"], pt["VIREMENT_INSTANTANE"]["regles"]["part_fraude_bloquee_montant"],
              pt["PAIEMENT_MOBILE"]["regles"]["part_fraude_bloquee_montant"], r["tous_canaux"]["part_bloquee_regles"]]
    dep = [c["modele"]["part_fraude_bloquee_montant"], pt["VIREMENT_INSTANTANE"]["modele"]["part_fraude_bloquee_montant"],
           pt["PAIEMENT_MOBILE"]["modele"]["part_fraude_bloquee_montant"], r["tous_canaux"]["part_bloquee_deploiement"]]
    fig, ax = plt.subplots(figsize=(9.2, 3.6))
    _barres_groupees(ax, noms, regles, dep, "Règles actuelles", "Déploiement (cartes v1.1 + modèle des nouveaux canaux)")
    ax.axvline(60, color=ENCRE_2, linestyle="--", linewidth=1)
    ax.text(61, -0.52, "go/no go : 60 %", color=ENCRE_2, fontsize=8)
    ax.set_xlim(0, 112)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fr(v, 0)))
    ax.set_title("Fraude bloquée avant la perte, six mois rejoués (% du montant fraudé)", loc="left", fontsize=10.5, color=ENCRE)
    ax.set_ylim(3.5, -0.7)
    ax.legend(loc="upper center", bbox_to_anchor=(0.45, -0.1), ncol=2, frameon=False, fontsize=8.5)
    fig.tight_layout()
    f1._sauver(fig, "p2_tous_canaux.png")


def silos(r):
    a, b = r["pilote_canaux"]["sans_silos"], r["pilote_canaux"]["modele"]
    systemes = [("Sans les variables croisées", a, LOGISTIQUE), ("Avec les variables croisées", b, MODELE)]
    fig, axes = plt.subplots(1, 3, figsize=(9.2, 2.6))
    for ax, cle, titre, fmt in ((axes[0], "part_fraude_bloquee_montant", "Fraude retenue (% du montant)", lambda v: fr(v) + " %"),
                                (axes[1], "precision_alertes", "Précision des alertes (%)", lambda v: fr(v) + " %"),
                                (axes[2], "pertes_mad", "Pertes en 6 mois (MAD)", lambda v: fr(v, 0))):
        vals = [s[1][cle] for s in systemes]
        barres = ax.barh([s[0] for s in systemes], vals, color=[s[2] for s in systemes], height=0.55, edgecolor=FOND, linewidth=2)
        for bar, v in zip(barres, vals):
            ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, "  " + fmt(v), va="center", fontsize=8.5, color=ENCRE)
        ax.set_title(titre, loc="left", fontsize=10, color=ENCRE)
        ax.invert_yaxis()
        ax.grid(axis="y", visible=False)
        ax.set_xlim(0, max(vals) * 1.45)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fr(v, 0)))
        if ax is not axes[0]:
            ax.set_yticklabels([])
    fig.tight_layout()
    f1._sauver(fig, "p2_silos.png")


def importance(r):
    imp = r["importance_variables"][:12][::-1]
    fig, ax = plt.subplots(figsize=(9.2, 4.0))
    couleurs = [MODELE if v["variable"] in VARIABLES_CROISEES else "#9AA3AD" for v in imp]
    ax.barh([v["libelle"] for v in imp], [v["importance"] for v in imp], color=couleurs, height=0.6, edgecolor=FOND)
    ax.set_title("Importance des variables (baisse de la précision moyenne si on brouille la variable)", loc="left", fontsize=10.5, color=ENCRE)
    ax.grid(axis="y", visible=False)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _: fr(v, 2)))
    ax.tick_params(axis="y", labelsize=8.5)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=MODELE, label="variable croisée (autre silo)"), Patch(color="#9AA3AD", label="variable du canal")],
              loc="lower right", frameon=False, fontsize=8.5)
    fig.tight_layout()
    f1._sauver(fig, "p2_importance.png")


def robustesse(r):
    tests = r["robustesse"]
    fig, ax = plt.subplots(figsize=(9.2, 2.9))
    noms = [t["test"].replace(" (pire cas)", "\n(pire cas)") for t in tests]
    vals = [t["bloquee_montant"] for t in tests]
    couleurs = [MODELE if t["test"].startswith(("T0", "T5", "T6", "T7")) else LOGISTIQUE for t in tests]
    barres = ax.barh(noms, vals, color=couleurs, height=0.55, edgecolor=FOND)
    for bar, v in zip(barres, vals):
        ax.text(bar.get_width(), bar.get_y() + bar.get_height() / 2, "  " + fr(v) + " %", va="center", fontsize=8.5, color=ENCRE)
    ax.invert_yaxis()
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, 112)
    ax.axvline(60, color=ENCRE_2, linestyle="--", linewidth=1)
    ax.tick_params(axis="y", labelsize=8.5)
    ax.set_title("Fraude retenue sous attaque simulée (% du montant, nouveaux canaux)", loc="left", fontsize=10.5, color=ENCRE)
    fig.tight_layout()
    f1._sauver(fig, "p2_robustesse.png")


if __name__ == "__main__":
    r = json.load(open(SORTIE / "resultats_deploiement.json", encoding="utf-8"))
    for f in (tous_canaux, silos, importance, robustesse):
        f(r)
    print("4 figures dans", f1.DOSSIER)
