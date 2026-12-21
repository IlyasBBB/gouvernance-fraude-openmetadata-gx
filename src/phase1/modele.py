"""Entraînement, choix du seuil et évaluation des candidats au scoring (cours p. 105, étape 4 « Valider »).

Trois candidats, comparés sur les mêmes périodes :
- le moteur de règles actuel (référence, alerte si score >= 70) ;
- une régression logistique (modèle simple, lisible) ;
- un gradient boosting (scikit-learn, HistGradientBoostingClassifier).

Découpage dans le temps, jamais aléatoire : apprendre sur le passé, tester sur l'avenir.
- entraînement : 18 mois, étiquettes connues à la date de fin d'entraînement (maturité des étiquettes) ;
- validation : 6 mois, pour choisir le seuil ;
- pilote : 6 mois, en parallèle des règles (p. 31), jamais vus avant la décision.
"""
import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, roc_auc_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from commun import config
from variables import VARIABLES

GRAINE = 2027


def periodes(df):
    cal = config("criteres_go.yaml")["calendrier"]
    t = df["horodatage_operation"]
    bornes = {k: pd.Timestamp(v) for k, v in cal.items()}
    return {
        "entrainement": df[(t >= bornes["debut_historique"]) & (t < bornes["fin_entrainement"])].copy(),
        "validation": df[(t >= bornes["fin_entrainement"]) & (t < bornes["debut_pilote"])].copy(),
        "pilote": df[(t >= bornes["debut_pilote"]) & (t < bornes["fin_pilote"])].copy(),
    }, bornes


def etiquette_connue(df, date):
    """Une fraude ne compte que si elle était confirmée à la date donnée (pas d'information du futur)."""
    return (df["fraude"].eq(1) & df["date_confirmation"].lt(date)).astype(int)


def entrainer(train, y, variables=None):
    X = train[variables or VARIABLES]
    logistique = make_pipeline(StandardScaler(), LogisticRegression(max_iter=2000, class_weight="balanced", C=0.5))
    logistique.fit(X, y)
    boosting = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, max_leaf_nodes=31,
                                              min_samples_leaf=40, l2_regularization=1.0, random_state=GRAINE)
    boosting.fit(X, y)
    return {"logistique": logistique, "boosting": boosting}


def scorer(modele, df):
    """Le modèle garde la liste des colonnes vues à l'entraînement (v1.0 : VARIABLES, v1.1 : VARIABLES_V11)."""
    colonnes = list(getattr(modele, "feature_names_in_", VARIABLES))
    return modele.predict_proba(df[colonnes])[:, 1]


def cartes_bloquees_a_tort(df, alerte):
    """Cartes qui ont subi au moins un refus injustifié (alerte sur une opération légitime)."""
    return int(df.loc[alerte & df["fraude"].eq(0), "carte_pseudo"].nunique())


def indicateurs(df, alerte, cout_alerte):
    alerte = np.asarray(alerte, dtype=bool)
    fraude = df["fraude"].to_numpy() == 1
    montant = df["montant"].to_numpy()
    fraude_mad = montant[fraude].sum()
    bloque_mad = montant[fraude & alerte].sum()
    nb_alertes = int(alerte.sum())
    return {
        "operations": len(df),
        "fraudes": int(fraude.sum()),
        "fraude_mad": round(float(fraude_mad), 2),
        "part_fraude_bloquee_montant": round(100 * bloque_mad / fraude_mad, 1),
        "part_fraude_bloquee_nombre": round(100 * (fraude & alerte).sum() / fraude.sum(), 1),
        "pertes_mad": round(float(fraude_mad - bloque_mad), 2),
        "alertes": nb_alertes,
        "precision_alertes": round(100 * (fraude & alerte).sum() / max(nb_alertes, 1), 1),
        "faux_positifs": int((alerte & ~fraude).sum()),
        "cartes_bloquees_a_tort": cartes_bloquees_a_tort(df, alerte),
        "cout_total_mad": round(float(fraude_mad - bloque_mad + cout_alerte * nb_alertes), 2),
    }


def choisir_seuil(df, score, alertes_max, cout_alerte):
    """Seuil qui minimise pertes + coût de traitement des alertes, sans dépasser le budget d'alertes.

    Cours p. 30 : 120 MAD par alerte traitée. Le budget d'alertes vient du tableau de bord (p. 31) :
    les alertes doivent baisser (250 000 -> 210 000 par an, soit -16 %).
    """
    meilleurs = None
    for q in np.unique(np.quantile(score, np.linspace(0.90, 0.9995, 400))):
        alerte = score >= q
        if alerte.sum() > alertes_max:
            continue
        ind = indicateurs(df, alerte, cout_alerte)
        if meilleurs is None or ind["cout_total_mad"] < meilleurs[1]["cout_total_mad"]:
            meilleurs = (float(q), ind)
    return meilleurs


def qualite_classement(y, score):
    return {"auc_roc": round(float(roc_auc_score(y, score)), 3),
            "precision_moyenne": round(float(average_precision_score(y, score)), 3)}
