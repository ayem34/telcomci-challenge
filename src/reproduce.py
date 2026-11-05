"""Vérifie que CHAQUE version soumise se régénère à l'identique.

Usage (depuis la racine du projet) :
    python -m src.reproduce            # toutes les versions
    python -m src.reproduce v05 v08    # seulement certaines

Pour chaque version : on la recalcule dans un dossier temporaire (sans toucher
au journal ni aux fichiers soumis), puis on compare, ligne par ligne, avec le
fichier enregistré dans le journal. Même fichier = même score sur la plateforme.
"""
import hashlib
import sys
import tempfile

import pandas as pd

from src.train import main
from src.versions import VERSIONS


def empreinte(path: str) -> str:
    """Empreinte du contenu (id + prédiction), insensible à l'ordre des lignes."""
    df = pd.read_csv(path).sort_values("id")
    return hashlib.md5(df.to_csv(index=False, lineterminator="\n").encode()).hexdigest()[:12]


def verifier(versions):
    journal = pd.read_csv("journal_soumissions.csv").drop_duplicates("version", keep="last").set_index("version")
    resultats = []
    with tempfile.TemporaryDirectory() as tmp:
        for v in versions:
            nouveau = main(v, out_dir=tmp, journal=False)
            ancien = journal.loc[v, "fichier"]
            a, b = pd.read_csv(ancien).sort_values("id"), pd.read_csv(nouveau).sort_values("id")
            diff = int((a["prediction"].to_numpy() != b["prediction"].to_numpy()).sum())
            resultats.append({"version": v, "fichier soumis": ancien, "empreinte soumise": empreinte(ancien),
                              "empreinte régénérée": empreinte(nouveau), "lignes différentes": diff,
                              "identique": diff == 0, "F1 public": journal.loc[v, "f1_public"]})
    out = pd.DataFrame(resultats)
    print("\n" + out.to_string(index=False))
    print("\nToutes les versions sont identiques." if out["identique"].all()
          else "\nATTENTION : au moins une version ne se reproduit pas à l'identique.")
    return out


if __name__ == "__main__":
    verifier(sys.argv[1:] or list(VERSIONS))
