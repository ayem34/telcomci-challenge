"""Style graphique commun aux notebooks.

Un seul endroit pour les couleurs et le style : tous les graphiques du projet
(notebooks, rapport, présentation) se ressemblent, sans dupliquer de code.
Règles : une couleur principale (bleu) pour les quantités, une couleur
d'accent (orange) seulement pour ce qu'on veut faire remarquer.
"""
import matplotlib.pyplot as plt

BLEU = "#2a78d6"        # couleur principale
ORANGE = "#eb6834"      # accent : ce qu'il faut remarquer
VERT_EAU = "#1baf7a"    # 3e série si besoin
GRIS = "#52514e"        # texte secondaire, lignes de référence
FOND = "#fcfcfb"


def set_style():
    plt.rcParams.update({
        "figure.facecolor": FOND, "axes.facecolor": FOND,
        "axes.edgecolor": "#c3c2b7", "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#e6e5e0", "grid.linewidth": 0.8,
        "axes.axisbelow": True, "axes.titleweight": "bold", "axes.titlesize": 12,
        "axes.titlelocation": "left", "axes.labelcolor": GRIS,
        "xtick.color": GRIS, "ytick.color": GRIS, "font.size": 10,
        "figure.dpi": 110, "figure.figsize": (8, 4),
    })


def ref_line(ax, value, label, horizontal=True):
    """Ligne de référence (ex. taux de départ moyen), discrète et étiquetée."""
    if horizontal:
        ax.axhline(value, color=GRIS, linestyle="--", linewidth=1)
        ax.annotate(label, xy=(1, value), xycoords=("axes fraction", "data"),
                    xytext=(-4, 4), textcoords="offset points", ha="right", color=GRIS, fontsize=9)
    else:
        ax.axvline(value, color=GRIS, linestyle="--", linewidth=1)
        ax.annotate(label, xy=(value, 0), xycoords=("data", "axes fraction"),
                    xytext=(4, 4), textcoords="offset points", color=GRIS, fontsize=9)


def rate_by_bins(df, col, target="target", bins=8):
    """Taux de départ par tranche (quantiles) d'une variable numérique."""
    import pandas as pd
    q = pd.qcut(df[col], bins, duplicates="drop")
    out = df.groupby(q, observed=True)[target].agg(["mean", "size"]).reset_index()
    out["milieu"] = out[col].apply(lambda iv: iv.mid).astype(float)
    return out
