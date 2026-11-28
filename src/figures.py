"""Exporte les graphiques des notebooks vers reports/figures/ (pour le rapport et la présentation).

Usage (depuis la racine du projet) :
    python -m src.figures

Principe : les graphiques sont déjà enregistrés DANS les notebooks exécutés
(chaque sortie d'une cellule). Ce script les lit et les écrit en PNG, avec un
nom parlant. Il ne relance aucun calcul : il faut donc avoir exécuté les
notebooks avant (Jupyter : « Run All », puis enregistrer).
"""
import base64
import json
from pathlib import Path

# Nom de chaque graphique, dans l'ordre où il apparaît dans le notebook.
NOMS = {
    "01_exploration": ["observations_par_date", "taux_depart_par_date", "valeurs_manquantes",
                       "salaires_x10", "derive_taille_departement"],
    "02_analyse_rh": ["effectif_dans_le_temps", "effectif_departements_grades", "masse_salariale",
                      "masse_salariale_par_departement", "ecart_salaire_grade", "absenteisme_dans_le_temps",
                      "absenteisme_par_departement", "performance_engagement", "turnover_departements_postes",
                     "facteurs_engagement_salaire", "cumul_engagement_salaire", "cdd", "contagion", "hypotheses_rh"],
    "03_modelisation": ["comparaison_modeles", "seuil_f1", "importance_themes", "shap"],
    "05_investigation_v08": ["coefficients_v08", "stabilite_coefficients", "f1_selon_taux", "budget_alertes"],
}


def exporter(dossier_nb: str = "notebooks", dossier_out: str = "reports/figures") -> None:
    out = Path(dossier_out)
    out.mkdir(parents=True, exist_ok=True)
    for nb_nom, noms in NOMS.items():
        nb = json.loads((Path(dossier_nb) / f"{nb_nom}.ipynb").read_text(encoding="utf-8"))
        images = [o["data"]["image/png"] for c in nb["cells"] for o in c.get("outputs", [])
                  if "image/png" in o.get("data", {})]
        if not images:
            print(f"{nb_nom} : aucun graphique trouvé -> exécute le notebook (Run All) et enregistre-le.")
            continue
        if len(images) != len(noms):
            print(f"ATTENTION {nb_nom} : {len(images)} graphiques trouvés, {len(noms)} noms prévus "
                  f"(mettre à jour NOMS dans src/figures.py).")
        prefixe = nb_nom[:2]
        for k, img in enumerate(images, start=1):
            nom = noms[k - 1] if k <= len(noms) else "figure"
            chemin = out / f"{prefixe}_{k:02d}_{nom}.png"
            chemin.write_bytes(base64.b64decode(img))
        print(f"{nb_nom} : {len(images)} graphiques exportés")


if __name__ == "__main__":
    exporter()