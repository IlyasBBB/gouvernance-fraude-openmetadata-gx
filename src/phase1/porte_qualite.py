"""Porte qualité de la phase 1 : les règles GX tournent sur l'historique cartes avant tout entraînement.

Cours p. 105 (étape 3 « Préparer les données ») : « Un modèle n'est jamais plus fiable que les données qui
l'ont entraîné. » On reprend la méthode de la phase 0 : mêmes outils (Great Expectations, publication dans
OpenMetadata), même score pondéré et même seuil de 98 % (config/qualite/score.yaml).
"""
import os
import sys
import warnings
from pathlib import Path

os.environ["TQDM_DISABLE"] = "1"
os.environ["GX_ANALYTICS_ENABLED"] = "False"
warnings.filterwarnings("ignore")

import great_expectations as gx  # noqa: E402
import pandas as pd  # noqa: E402
from great_expectations.checkpoint import UpdateDataDocsAction  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parent))
from commun import RACINE, config, env, lire  # noqa: E402

sys.path.insert(0, str(RACINE / "src" / "qualite"))
import score  # noqa: E402

PERIMETRES = {
    # nom : (schéma et vue des opérations, schéma et vue des étiquettes)
    "brut": (("depot", "v_operations_cartes_typees"), ("depot", "v_etiquettes_cartes_brutes")),
    "corrige": (("operations", "v_operations_cartes_controle"), ("fraude", "v_etiquettes_cartes_controle")),
}


def _expectation(r):
    meta = {k: r[k] for k in ("id", "dimension", "criticite")}
    commun = dict(meta=meta, description=f"{r['id']} : {r['justification']}")
    e = r["expectation"]
    if e == "ExpectColumnValuesToNotBeNull":
        return gx.expectations.ExpectColumnValuesToNotBeNull(column=r["colonne"], **commun)
    if e == "ExpectColumnValuesToMatchRegex":
        return gx.expectations.ExpectColumnValuesToMatchRegex(column=r["colonne"], regex=r["regex"], **commun)
    if e == "ExpectColumnValuesToBeUnique":
        return gx.expectations.ExpectColumnValuesToBeUnique(column=r["colonne"], **commun)
    if e == "ExpectColumnValuesToBeInSet":
        return gx.expectations.ExpectColumnValuesToBeInSet(column=r["colonne"], value_set=r["valeurs"], **commun)
    raise ValueError(e)


class Controleur:
    def __init__(self, publier=True):
        env()
        self.publier = publier
        self.ctx = gx.get_context(mode="file", project_root_dir=str(RACINE))
        try:   # pas de barres de progression dans les sorties du notebook (réglage en mémoire, non enregistré)
            from great_expectations.data_context.types.base import ProgressBarsConfig
            self.ctx.variables.progress_bars = ProgressBarsConfig(globally=False, metric_calculations=False)
        except Exception:
            pass
        try:
            self.source = self.ctx.data_sources.get("fraude_db")
        except (KeyError, ValueError):
            self.source = self.ctx.data_sources.add_postgres(name="fraude_db", connection_string="${FRAUDE_DB_URL}")

    def _lot(self, schema, vue):
        nom = f"{schema}.{vue}"
        try:
            actif = self.source.get_asset(nom)
        except LookupError:
            actif = self.source.add_table_asset(name=nom, schema_name=schema, table_name=vue)
        try:
            return actif.get_batch_definition("toute_la_table")
        except KeyError:
            return actif.add_batch_definition_whole_table("toute_la_table")

    def executer(self, nom, schema, vue, regles):
        suite = gx.ExpectationSuite(name=nom)
        for r in regles:
            suite.add_expectation(_expectation(r))
        suite = self.ctx.suites.add_or_update(suite)
        definition = self.ctx.validation_definitions.add_or_update(
            gx.ValidationDefinition(name=nom, data=self._lot(schema, vue), suite=suite))
        actions = [UpdateDataDocsAction(name="data_docs")]
        if self.publier:
            from metadata.great_expectations.action import OpenMetadataValidationAction
            actions.append(OpenMetadataValidationAction(
                config_file_path=Path(os.path.relpath(RACINE / "gx" / "openmetadata")).as_posix(),
                database_service_name="banque_fraude_pg", database_name="banque_fraude",
                schema_name=schema, table_name=vue))
        point = self.ctx.checkpoints.add_or_update(gx.Checkpoint(
            name=nom, validation_definitions=[definition], actions=actions,
            result_format={"result_format": "COMPLETE", "unexpected_index_column_names": ["id_operation"],
                           "partial_unexpected_count": 100000}))
        return list(point.run().run_results.values())[0]


def _tableau(resultat, regles):
    par_id = {r["id"]: r for r in regles}
    lignes = []
    for res in resultat.results:
        rid = res.expectation_config.meta["id"]
        r = par_id[rid]
        idx = res.result.get("unexpected_index_list") or []
        lignes.append({"id": rid, "dimension": r["dimension"], "criticite": r["criticite"],
                       "lignes_controlees": int(res.result.get("element_count", 0)),
                       "lignes_non_conformes": int(res.result.get("unexpected_count", 0)),
                       "ids_signales": {x["id_operation"] for x in idx}})
    return lignes


def completude(schema, vue, champs):
    expr = " + ".join(f"count(nullif(trim({c}::text), ''))" for c in champs)
    r = lire(f"SELECT count(*) AS n, {expr} AS remplis FROM {schema}.{vue}").iloc[0]
    return 100 * float(r.remplis) / (float(r.n) * len(champs))


def mois_historique():
    """Nombre de mois de l'historique (avant le pilote) qui contiennent au moins une fraude confirmée."""
    pilote = config("criteres_go.yaml")["calendrier"]["debut_pilote"]
    r = lire("SELECT count(DISTINCT date_trunc('month', o.horodatage_operation)) AS mois "
             "FROM fraude.fraudes_cartes f JOIN operations.operations_cartes o USING (id_operation) "
             "WHERE o.horodatage_operation < :p", p=pilote).iloc[0]
    return int(r.mois)


def controler(publier=True):
    """Lance la porte qualité avant et après correction. Renvoie un dict prêt pour le JSON."""
    regles = config("regles_qualite_cartes.yaml")
    ctl = Controleur(publier=publier)
    manifeste = pd.read_csv(RACINE / "data" / "raw" / "phase1" / "manifeste_defauts_phase1.csv", dtype=str)
    mois = mois_historique()
    sortie = {}
    for perimetre, ((s_op, v_op), (s_et, v_et)) in PERIMETRES.items():
        r_op = ctl.executer(f"phase1_operations_{perimetre}", s_op, v_op, regles["operations"])
        r_et = ctl.executer(f"phase1_etiquettes_{perimetre}", s_et, v_et, regles["etiquettes"])
        lignes = _tableau(r_op, regles["operations"]) + _tableau(r_et, regles["etiquettes"])
        doublons = next(l["lignes_non_conformes"] for l in lignes if l["id"] == "Q8")
        comp = completude(s_op, v_op, regles["champs_cles"])
        resultat = score.calculer([{k: v for k, v in l.items() if k != "ids_signales"} for l in lignes],
                                  comp, doublons, mois)
        # taux de détection de chaque défaut injecté (avant correction seulement)
        if perimetre == "brut":
            signales = set().union(*(l["ids_signales"] for l in lignes))
            resultat["detection_defauts"] = {
                code: round(100 * len(set(g["id_operation"]) & signales) / len(set(g["id_operation"])), 1)
                for code, g in manifeste.groupby("code_defaut")}
        sortie[perimetre] = resultat
    return sortie


if __name__ == "__main__":
    import json
    res = controler(publier="--sans-om" not in sys.argv)
    for p, r in res.items():
        print(p, r["score_global"], r["decision"], r["raisons"], r.get("detection_defauts", ""))
    print(json.dumps({p: r["scores_par_dimension"] for p, r in res.items()}, ensure_ascii=False))
