"""Outils communs aux graphiques Plotly : libellés HTML, nombres, couleurs, flèches, tracés en coordonnées."""

import math
import re

import numpy as np
import plotly.graph_objects as go


class Figure(go.Figure):
    """Figure Plotly qui pose en une fois les formes et annotations ajoutées une à une (add_shape, add_annotation).

    Plotly relit et recopie toute la liste à chaque ajout : un schéma de poutre à 40 formes en coûtait 800 copies.
    Ici elles attendent, dans l'ordre, qu'on lise la mise en page ou la figure ; le résultat est le même.
    """

    def __init__(self, *args, **kwargs):
        self._attente: list[tuple] = []
        super().__init__(*args, **kwargs)

    def _add_annotation_like(self, prop_singular, prop_plural, new_obj, row=None, col=None, **options):
        if row is None and col is None:
            self._attente.append((prop_plural, new_obj))
            return self
        return super()._add_annotation_like(prop_singular, prop_plural, new_obj, row=row, col=col, **options)

    def _poser(self) -> None:
        attente, self._attente = self._attente, []
        for liste in dict.fromkeys(nom for nom, _ in attente):
            self.layout[liste] += tuple(objet for nom, objet in attente if nom == liste)

    def __getitem__(self, cle):
        self._poser()
        return super().__getitem__(cle)

    @property
    def layout(self):
        return self["layout"]

    @layout.setter
    def layout(self, valeur):
        self._poser()
        go.Figure.layout.fset(self, valeur)

    def to_dict(self):
        self._poser()
        return super().to_dict()

    def to_ordered_dict(self, *args, **kwargs):
        self._poser()
        return super().to_ordered_dict(*args, **kwargs)


# Couleurs MATLAB de PlotEngine.m (triplets RVB entre 0 et 1)
_TRIPLETS = {
    "trait": (0.00, 0.00, 0.00),
    "charge": (0.80, 0.10, 0.10),
    "charge_repartie": (0.90, 0.45, 0.00),
    "reaction": (0.10, 0.60, 0.20),
    "positif": (0.00, 0.45, 0.74),
    "negatif": (0.85, 0.15, 0.15),
    "aires": (0.85, 0.33, 0.10),
    "castigliano": (0.47, 0.67, 0.19),
    "castigliano_tranchant": (0.49, 0.18, 0.56),
    "mohr": (0.93, 0.69, 0.13),
    "non_deforme": (0.60, 0.60, 0.60),
    "appui": (0.82, 0.82, 0.82),
}


def rgb(c: tuple[float, float, float], alpha: float = 1.0) -> str:
    """Couleur CSS rgba() d'un triplet MATLAB (composantes entre 0 et 1) ; alpha entre 0 et 1."""
    r, g, b = (round(255 * x) for x in c)
    return f"rgba({r},{g},{b},{alpha:g})"


COULEUR = {nom: rgb(c) for nom, c in _TRIPLETS.items()}


def teinte(nom: str, alpha: float) -> str:
    """Couleur CSS de la teinte nommée (clé de COULEUR) avec une transparence alpha entre 0 et 1."""
    return rgb(_TRIPLETS[nom], alpha)


def label(name: str) -> str:
    """Libellé HTML d'une grandeur : « Mfz » → « M<sub>fz</sub> », « F1 » → « F<sub>1</sub> » ; autre nom inchangé."""
    m = re.fullmatch(r"([A-Za-z])([a-z]{1,2}|\d+)", name)
    return name if m is None else f"{m.group(1)}<sub>{m.group(2)}</sub>"


def comp(name: str, c: str) -> str:
    """Libellé HTML d'une composante : « Mfz » + « y » → « M<sub>fz,y</sub> » ; « F1 » + « x » → « F<sub>1,x</sub> »."""
    base = label(name)
    if base.endswith("</sub>"):
        return f"{base[:-6]},{c}</sub>"
    return f"{base}<sub>{c}</sub>"


def num(v: float) -> str:
    """Nombre à 4 chiffres significatifs, sans -0 ni exposant « e+0 » (comme peNum de PlotEngine.m)."""
    if abs(v) < 1e-12:
        v = 0.0
    s = f"{v:.4g}"
    return s.replace("e+0", "e").replace("e-0", "e-").replace("e+", "e")


def arrow(fig: go.Figure, p1, p2, couleur: str, largeur: float = 2.0) -> None:
    """Flèche de p1 vers p2 (coordonnées de données, p1 ≠ p2) : trait et pointe triangulaire pleine."""
    fig.add_annotation(
        x=p2[0],
        y=p2[1],
        ax=p1[0],
        ay=p1[1],
        xref="x",
        yref="y",
        axref="x",
        ayref="y",
        text="",
        showarrow=True,
        arrowhead=2,
        arrowsize=1.2,
        arrowwidth=largeur,
        arrowcolor=couleur,
    )


def cote(fig: go.Figure, p1, p2, texte: str, ou: str) -> None:
    """Cote entre p1 et p2 (mm) : double flèche et texte au milieu, décalé côté ou (below, above, left ou right)."""
    milieu = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
    arrow(fig, milieu, p1, COULEUR["trait"], 1)
    arrow(fig, milieu, p2, COULEUR["trait"], 1)
    ancrage = {
        "below": dict(xanchor="center", yanchor="top", yshift=-4),
        "above": dict(xanchor="center", yanchor="bottom", yshift=4),
        "left": dict(xanchor="right", yanchor="middle", xshift=-4),
        "right": dict(xanchor="left", yanchor="middle", xshift=4),
    }[ou]
    fig.add_annotation(x=milieu[0], y=milieu[1], text=texte, showarrow=False, font=dict(size=12), **ancrage)


def boite_texte(x: float, y: float, texte: str, k: float, ancrage_y: str = "middle", cote: str = "center") -> tuple:
    """Encombrement approché (x0, x1, y0, y1, en unités du dessin) d'un texte de 12 px ; `k` : unités par pixel."""
    brut = re.sub(r"<[^>]*>", "", texte)
    w, h = 6.0 * len(brut) * k, 15.0 * k
    x0 = x - w / 2 if cote == "center" else x
    y0 = {"bottom": y, "top": y - h}.get(ancrage_y, y - h / 2)
    return (x0, x0 + w, y0, y0 + h)


def libre_vertical(boite: tuple, autres: list, sens: float, pas: float, marge: float) -> float:
    """Décalage vertical (multiple de `pas`, dans le `sens` donné) qui sort `boite` de toutes les `autres`."""
    x0, x1, y0, y1 = boite
    d = 0.0
    for _ in range(12):
        if not any(
            x0 < b[1] + marge and x1 > b[0] - marge and y0 + d < b[3] + marge and y1 + d > b[2] - marge for b in autres
        ):
            break
        d += sens * pas
    return d


def polyShape(
    fig: go.Figure, pts, couleur: str, largeur: float = 1.5, remplissage: str | None = None, ferme=False
) -> None:
    """Trait brisé ou polygone en coordonnées de données ; pts : suite de couples (x, y) ; remplissage : couleur CSS."""
    chemin = "M " + " L ".join(f"{x:.9g},{y:.9g}" for x, y in pts)
    if ferme:
        chemin += " Z"
    fig.add_shape(
        type="path",
        path=chemin,
        line=dict(color=couleur, width=largeur),
        fillcolor=remplissage or "rgba(0,0,0,0)",
    )


def arcArrow(fig: go.Figure, centre, r: float, M: float, couleur: str, largeur: float = 1.8) -> None:
    """Couple : arc fléché de rayon r autour de centre (x, y), sens trigonométrique si M > 0 (unités de données)."""
    th = np.linspace(-math.pi / 3, 4 * math.pi / 3, 60)
    if M <= 0:
        th = th[::-1]
    pts = np.column_stack([centre[0] + r * np.cos(th), centre[1] + r * np.sin(th)])
    polyShape(fig, pts[:-2], couleur, largeur)
    arrow(fig, pts[-4], pts[-1], couleur, largeur)


def legende(fig: go.Figure, nom: str, couleur: str, dash: str | None = None) -> None:
    """Entrée de légende sans donnée (trait épais de la couleur donnée) pour un tracé fait de formes."""
    fig.add_trace(go.Scatter(x=[None], y=[None], mode="lines", name=nom, line=dict(color=couleur, width=3, dash=dash)))


def support(fig: go.Figure, p, typ: str, h: float, phi: float, couleur: str) -> None:
    """Symbole normalisé d'appui, pointe en p, corps tourné de phi (encastrement, appui simple, rotule, pivots)."""
    R = np.array([[math.cos(phi), -math.sin(phi)], [math.sin(phi), math.cos(phi)]])
    origine = np.asarray(p, dtype=float)

    def T(Q):
        return (R @ np.asarray(Q, dtype=float).T).T + origine

    if typ == "encastrement":
        polyShape(fig, T([[-1.1 * h, 0.0], [1.1 * h, 0.0]]), couleur, 3)
        for xi in np.linspace(-1.1 * h, 1.1 * h, 7):
            polyShape(fig, T([[xi, 0.0], [xi - 0.4 * h, -0.4 * h]]), couleur, 1)
        return
    roulant = typ in ("appui_simple", "pivot_glissant")
    polyShape(fig, T([[0.0, 0.0], [-0.6 * h, -h], [0.6 * h, -h]]), couleur, 1.2, COULEUR["appui"], ferme=True)
    if typ != "appui_simple":
        th = np.linspace(0, 2 * math.pi, 40)
        polyShape(fig, T(np.column_stack([0.18 * h * np.cos(th), 0.18 * h * np.sin(th)])), couleur, 1.2, "white", True)
    yg = -h
    if roulant:
        th = np.linspace(0, 2 * math.pi, 30)
        for xc in (-0.33 * h, 0.33 * h):
            cercle = np.column_stack([xc + 0.15 * h * np.cos(th), -1.15 * h + 0.15 * h * np.sin(th)])
            polyShape(fig, T(cercle), couleur, 1, COULEUR["appui"], ferme=True)
        yg = -1.3 * h
    polyShape(fig, T([[-0.9 * h, yg], [0.9 * h, yg]]), couleur, 1.5)
    for xi in np.linspace(-0.8 * h, 0.9 * h, 6):
        polyShape(fig, T([[xi, yg], [xi - 0.25 * h, yg - 0.25 * h]]), couleur, 0.8)
