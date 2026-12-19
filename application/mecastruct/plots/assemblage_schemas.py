"""Schémas de la page « Filetage et sertissage », dessinés d'après la saisie (bloc « Représentation » du site).

Coupe axiale, axe horizontal, cotes en mm : vis et taraudage avec les deux cylindres cisaillés des filets (onglets
Filetage et Effort voulu), poinçonnement de la pièce sous la tête selon l'EN 1993-1-8 ou vis comprimée (Arrachage),
emmanchement serré avec la pression de contact p (Sertissage). Les grandeurs viennent de core/axial_joints ; ici,
seulement du dessin (profil de base ISO 68-1 : sommets de P/8 au diamètre d, fonds de P/4 au diamètre D1, flancs à 60°).
"""

import math

import numpy as np
import plotly.graph_objects as go

from mecastruct.core import axial_joints as aj
from mecastruct.core.errors import MecaStructError
from mecastruct.plots._common import COULEUR, arrow, cote, num, teinte

_ID = "MecaStruct:Schema:invalidInput"
_PAS_MAX = 120  # au-delà, filets trop serrés pour être lus : profil dessiné sur 120 pas au plus


def _profil(g: dict, x0: float, x1: float) -> tuple[np.ndarray, np.ndarray]:
    """Profil de base ISO 68-1 de x0 à x1 (demi-coupe du haut) : y entre D1/2 (fond du taraudage) et d/2 (sommet de la vis)."""
    P, r, r1 = g["P"], g["d"] / 2, g["D1"] / 2
    n = int(math.ceil((x1 - x0) / P))
    if n > _PAS_MAX:  # pas dessiné plus grand que le vrai : même forme, moins de traits
        P = (x1 - x0) / _PAS_MAX
        n = _PAS_MAX
    xs, ys = [x0], [r]
    for k in range(n):
        a = x0 + k * P
        xs += [a + P / 8, a + P / 8 + 0.3125 * P, a + P / 8 + 0.3125 * P + P / 4, a + P]
        ys += [r, r1, r1, r]
    xs, ys = np.array(xs), np.array(ys)
    garde = xs <= x1
    return np.r_[xs[garde], x1], np.r_[ys[garde], np.interp(x1, xs, ys)]


def _poly(fig: go.Figure, x, y, couleur: str, nom: str, alpha: float = 0.35, legende: bool = False) -> None:
    for signe in (1, -1):  # coupe complète : moitié haute et son symétrique
        fig.add_scatter(x=list(x) + [x[0]], y=[signe * v for v in y] + [signe * y[0]], mode="lines", fill="toself",
                        fillcolor=teinte(couleur, alpha), line={"color": COULEUR["trait"], "width": 1.2}, name=nom,
                        hoverinfo="name", showlegend=legende and signe == 1)  # fmt: skip


def _ligne(fig: go.Figure, x0, x1, y, couleur: str, dash: str = "dash", largeur: float = 2.0) -> None:
    fig.add_shape(type="line", x0=x0, x1=x1, y0=y, y1=y, line={"color": couleur, "width": largeur, "dash": dash})


def _repere(fig: go.Figure, x: float, y: float, texte: str, couleur: str, decalage: int, ax: int = 60, ancre: str = "left") -> None:
    """Étiquette reliée au point (x, y) par un trait, décalée en pixels vers la droite (jamais de chevauchement)."""
    fig.add_annotation(x=x, y=y, ax=ax, ay=decalage, axref="pixel", ayref="pixel", text=texte, showarrow=True,
                       arrowhead=0, arrowwidth=1, arrowcolor=couleur, xanchor=ancre, yanchor="bottom" if ancre == "center" else "middle",
                       font={"color": couleur, "size": 12})  # fmt: skip


def _axe(fig: go.Figure, x0: float, x1: float) -> None:
    fig.add_shape(type="line", x0=x0, x1=x1, y0=0, y1=0, line={"color": COULEUR["non_deforme"], "width": 1, "dash": "dashdot"})


def _effort(fig: go.Figure, x: float, longueur: float, sens: str, texte: str, vers_la_gauche_en_traction: bool = True) -> None:
    """Flèche de l'effort sur l'axe en x : en traction elle tire (vers la gauche), en compression elle pousse."""
    tire = (sens == "traction") == vers_la_gauche_en_traction
    p1, p2 = ((x, 0.0), (x - longueur, 0.0)) if tire else ((x - longueur, 0.0), (x, 0.0))
    arrow(fig, p1, p2, COULEUR["charge"], 3)
    fig.add_annotation(x=x, y=0, text=f"<b>{texte}</b>", showarrow=False, yshift=16, xanchor="right",
                       font={"color": COULEUR["charge"], "size": 13})  # fmt: skip


def _kN(F: float) -> str:
    return f"{num(F / 1e3)} kN"


def _vue(fig: go.Figure, titre: str, xr: tuple, yr: tuple, hauteur: int = 430) -> go.Figure:
    fig.update_layout(title_text=titre, height=hauteur, plot_bgcolor="white", showlegend=True,
                      margin={"l": 10, "r": 10, "t": 70, "b": 10},
                      legend={"orientation": "h", "yanchor": "top", "y": -0.02, "xanchor": "center", "x": 0.5},
                      xaxis={"visible": False, "range": list(xr)},
                      yaxis={"visible": False, "range": list(yr), "scaleanchor": "x", "scaleratio": 1})  # fmt: skip
    return fig


def _vis_dans_taraudage(fig: go.Figure, g: dict, Le: float, sd: float, sens: str, F_txt: str, Lf: float = 0.0) -> tuple:
    """Vis engagée sur Le dans un taraudage (ou un écrou de largeur s = sd·d) : cylindres cisaillés et cotes."""
    d, r, r1 = g["d"], g["d"] / 2, g["D1"] / 2
    Rext = sd * d / 2 if sd > 0 else r + 0.9 * d  # écrou : demi-largeur sur plats ; pièce massive : bord dessiné
    libre = min(max(Lf, 1.2 * d), 4 * d) if sens == "compression" and Lf > 0 else 1.2 * d  # longueur hors taraudage
    xa, xt = -libre, -min(2 * g["P"], 0.5 * libre)
    xp, yp = _profil(g, xt, Le)
    _poly(fig, [xa, xa, *xp, Le], [0.0, r, *yp, 0.0], "positif", "Vis", legende=True)
    xn, yn = _profil(g, 0.0, Le)
    _poly(fig, [*xn, Le, 0.0], [*yn, Rext, Rext], "aires", "Écrou" if sd > 0 else "Pièce taraudée", legende=True)
    _axe(fig, xa - 0.9 * d, Le + 0.4 * d)
    _ligne(fig, 0, Le, r1, COULEUR["charge"])
    _ligne(fig, 0, Le, -r1, COULEUR["charge"])
    _ligne(fig, 0, Le, r, COULEUR["castigliano_tranchant"], "dot", 2.6)
    _ligne(fig, 0, Le, -r, COULEUR["castigliano_tranchant"], "dot", 2.6)
    _repere(fig, Le, r1, f"Ø D<sub>1</sub> = {num(g['D1'])} : cisaillement des filets de la vis", COULEUR["charge"], 34)
    _repere(fig, Le, r, f"Ø d = {num(d)} : cisaillement des filets du taraudage", COULEUR["castigliano_tranchant"], -34)
    cote(fig, (0, Rext + 0.25 * d), (Le, Rext + 0.25 * d), f"L<sub>e</sub> = {num(Le)} (longueur en prise)", "above")
    cote(fig, ((xa + xt) / 2, -r), ((xa + xt) / 2, r), f"d = {num(d)}", "right")
    x0p = xt + g["P"] / 16  # milieu du sommet du premier filet libre
    if xt < -g["P"] * 1.5:
        cote(fig, (x0p, -r - 0.18 * d), (x0p + g["P"], -r - 0.18 * d), f"P = {num(g['P'])}", "below")
    if sens == "compression" and Lf > 0:
        cote(fig, (xa, -Rext - 0.25 * d), (0, -Rext - 0.25 * d),
             f"L<sub>f</sub> = {num(Lf)} (libre, comprimée{'' if libre == Lf else ', dessin raccourci'})", "below")  # fmt: skip
    _effort(fig, xa, 0.8 * d, sens, F_txt)
    return (xa - 2.4 * d, Le + 3.4 * d), (-Rext - 0.75 * d, Rext + 0.7 * d)


# ---------------------------------------------------------------------------------------------- onglets


def filetage(s: dict) -> go.Figure:
    """Onglet Filetage : vis dans son taraudage, longueur en prise, cylindres cisaillés Ø D1 (vis) et Ø d (taraudage)."""
    g = aj.threadGeometry(s["filetage"])
    Le, sd, sens = float(s["Le"]), float(s.get("sd") or 0.0), s.get("sens", "traction")
    if Le <= 0:
        raise MecaStructError(_ID, "Longueur en prise Le > 0.")
    fig = go.Figure()
    xr, yr = _vis_dans_taraudage(fig, g, Le, sd, sens, f"F = {_kN(float(s['F']))} ({sens})", float(s.get("Lf") or 0.0))
    titre = (f"{g['nom']} × {num(g['P'])} en prise sur {num(Le)} mm, {sens}<br><sup>arrachement : F = k<sub>τ</sub>·R<sub>m</sub>·A·C<sub>1</sub>·C<sub>2,3</sub>,"
             " A = aire du cylindre cisaillé (vis : Ø D<sub>1</sub>, taraudage : Ø d) ; cotes en mm</sup>")  # fmt: skip
    return _vue(fig, titre, xr, yr)


def effortVoulu(r: dict, s: dict) -> go.Figure:
    """Onglet Effort voulu : la vis retenue et la longueur en prise conseillée, dessinées comme l'onglet Filetage."""
    g, Le, sens = r["geometrie"], r["Le"], r["sens"]
    fig = go.Figure()
    xr, yr = _vis_dans_taraudage(fig, g, Le, float(s.get("sd") or 0.0), sens, f"F = {_kN(r['F'])} ({sens})",
                                 float(s.get("Lf") or 0.0))  # fmt: skip
    titre = (f"Effort voulu F = {_kN(r['F'])}, s = {num(r['s'])} → {r['nom']}, L<sub>e</sub> ≥ {num(Le)} mm, "
             f"T = {num(r['T'])} N·m<br><sup>1. s·F ≤ R<sub>e</sub>·A<sub>s</sub> (plus petite vis) ; 2. L<sub>e</sub> pour que la vis "
             "casse avant ses filets ; 3. couple T = K·F·d ; cotes en mm</sup>")  # fmt: skip
    return _vue(fig, titre, xr, yr)


def arrachage(s: dict) -> go.Figure:
    """Onglet Arrachage : en traction, tête sur la pièce d'épaisseur tp (poinçonnement Ø dm, EN 1993-1-8, tableau 3.4)
    et filets en prise sur Le ; en compression, vis poussée sur sa longueur libre Lf (flambement)."""
    g = aj.threadGeometry(s["filetage"])
    sens, Le = s.get("sens", "traction"), float(s["Le"])
    FEd = f"F<sub>Ed</sub> = {_kN(float(s['FEd']))}"
    fig = go.Figure()
    if sens == "compression":
        xr, yr = _vis_dans_taraudage(fig, g, Le, float(s.get("sd") or 0.0), sens, FEd, float(s.get("Lf") or 0.0))
        titre = ("Vis comprimée : pas de poinçonnement sous la tête ; résistance A<sub>s</sub>·f<sub>yb</sub>/γ<sub>M2</sub>, "
                 "flambement sur L<sub>f</sub> et filets<br><sup>hors Eurocode (γ<sub>M2</sub> par analogie) ; cotes en mm</sup>")  # fmt: skip
        return _vue(fig, titre, xr, yr)
    d, r, tp, dm = g["d"], g["d"] / 2, float(s["tp"]), float(s["dm"])
    if tp <= 0 or dm <= d:
        raise MecaStructError(_ID, "Il faut tp > 0 et dm > d.")
    k = 0.65 * d  # hauteur de tête dessinée (ISO 4014 : k ≈ 0,64·d)
    Rp = dm / 2 + 0.7 * d  # bord de la pièce serrée dessiné
    Rb = r + 0.9 * d  # bord de la pièce taraudée dessiné
    xp, yp = _profil(g, -tp - 0.0, Le)
    _poly(fig, [-tp - k, -tp - k, -tp, -tp, *xp, Le], [0.0, dm / 2, dm / 2, r, *yp, 0.0], "positif", "Vis", legende=True)
    _poly(fig, [-tp, 0, 0, -tp], [r * 1.1, r * 1.1, Rp, Rp], "non_deforme", "Pièce sous la tête (épaisseur tp)", 0.45, True)
    xn, yn = _profil(g, 0.0, Le)
    _poly(fig, [*xn, Le, 0.0], [*yn, Rb, Rb], "aires", "Pièce taraudée", legende=True)
    _axe(fig, -tp - k - 1.3 * d, Le + 1.0 * d)
    for y in (dm / 2, -dm / 2):  # cylindre poinçonné Ø dm à travers tp
        fig.add_shape(type="line", x0=-tp, x1=0, y0=y, y1=y, line={"color": COULEUR["mohr"], "width": 3, "dash": "dash"})
    _repere(fig, -tp / 2, dm / 2, f"Ø d<sub>m</sub> = {num(dm)} : poinçonnement B<sub>p,Rd</sub> = 0,6·π·d<sub>m</sub>·t<sub>p</sub>·f<sub>u</sub>/γ<sub>M2</sub>",
            COULEUR["mohr"], -70, 0, "center")  # fmt: skip
    _ligne(fig, 0, Le, g["D1"] / 2, COULEUR["charge"])
    _ligne(fig, 0, Le, -g["D1"] / 2, COULEUR["charge"])
    _ligne(fig, 0, Le, r, COULEUR["castigliano_tranchant"], "dot", 2.6)
    _repere(fig, Le, g["D1"] / 2, "filets de la vis (Ø D<sub>1</sub>) et du taraudage (Ø d)", COULEUR["charge"], 30)
    cote(fig, (-tp, -Rp - 0.25 * d), (0, -Rp - 0.25 * d), f"t<sub>p</sub> = {num(tp)}", "below")
    cote(fig, (0, -Rb - 0.25 * d), (Le, -Rb - 0.25 * d), f"L<sub>e</sub> = {num(Le)}", "below")
    for y in (0.75 * Rp, -0.75 * Rp):  # la pièce serrée est tirée : la tête la poinçonne
        arrow(fig, (-tp, y), (-tp - 0.9 * d, y), COULEUR["charge"], 3)
    fig.add_annotation(x=-tp - 0.45 * d, y=-0.75 * Rp, text=f"<b>{FEd}</b>", showarrow=False, yshift=-16, xanchor="right",
                       font={"color": COULEUR["charge"], "size": 13})  # fmt: skip
    titre = ("Arrachage en traction : vis F<sub>t,Rd</sub> = k<sub>2</sub>·f<sub>ub</sub>·A<sub>s</sub>/γ<sub>M2</sub>, "
             "poinçonnement sous la tête, filets en prise<br><sup>EN 1993-1-8, tableau 3.4 (filets : hors Eurocode) ; cotes en mm</sup>")  # fmt: skip
    return _vue(fig, titre, (-tp - k - 2.2 * d, Le + 3.6 * d), (-Rb - 0.9 * d, max(Rp, Rb) + 1.6 * d))


def sertissage(r: dict, s: dict) -> go.Figure:
    """Onglet Sertissage : arbre (plein ou creux) emmanché sur L dans un moyeu Ø D, pression de contact p au Ø d."""
    d, D, L = float(s["d"]), float(s["D"]), float(s["L"])
    di = float(s.get("di") or 0.0)
    if not 0 <= di < d < D or L <= 0:
        raise MecaStructError(_ID, "Il faut 0 ≤ di < d < D et L > 0.")
    sens = r["sens"]
    fig = go.Figure()
    xa, xb = -0.8 * max(L, d), L + 0.25 * max(L, d)
    if di > 0:
        _poly(fig, [xa, xb, xb, xa], [di / 2, di / 2, d / 2, d / 2], "positif", "Arbre creux", legende=True)
    else:
        _poly(fig, [xa, xb, xb, xa], [0, 0, d / 2, d / 2], "positif", "Arbre", legende=True)
    _poly(fig, [0, L, L, 0], [d / 2, d / 2, D / 2, D / 2], "aires", "Moyeu", legende=True)
    _axe(fig, xa - 0.6 * d, xb + 0.3 * d)
    n = max(3, min(9, int(L / (0.12 * D)) + 1))
    h = 0.12 * (D - d) + 0.04 * d
    for x in np.linspace(0.08 * L, 0.92 * L, n):  # pression de contact : sur l'arbre vers l'axe, sur le moyeu vers l'extérieur
        for signe in (1, -1):
            arrow(fig, (x, signe * (d / 2 + h)), (x, signe * d / 2), COULEUR["charge_repartie"], 1.6)
    fig.add_annotation(x=L / 2, y=-D / 2, text=f"<b>p = {num(r['pMin'])} à {num(r['pMax'])} MPa</b> (contact Ø d)",
                       showarrow=False, yanchor="top", yshift=-4, font={"color": COULEUR["charge_repartie"], "size": 13})  # fmt: skip
    cote(fig, (0, D / 2 + 0.15 * D), (L, D / 2 + 0.15 * D), f"L = {num(L)}", "above")
    cote(fig, (L + 0.12 * max(L, d), -d / 2), (L + 0.12 * max(L, d), d / 2), f"d = {num(d)}", "right")
    xD = -0.1 * max(L, d)
    cote(fig, (xD, -D / 2), (xD, D / 2), "", "left")
    fig.add_annotation(x=xD, y=D / 2, text=f"D = {num(D)}", showarrow=False, xanchor="right", yanchor="bottom", font={"size": 12})
    if di > 0:
        cote(fig, (xa + 0.3 * d, -di / 2), (xa + 0.3 * d, di / 2), f"d<sub>i</sub> = {num(di)}", "right")
    _effort(fig, xa, 0.9 * d, sens, f"F = {_kN(r['F'])} ({sens})")
    arrow(fig, (xb + 0.9 * d, -0.25 * d), (xb + 0.05 * d, -0.25 * d), COULEUR["positif"], 2)
    fig.add_annotation(x=xb + 0.5 * d, y=-0.25 * d, text=f"F<sub>e</sub> = {_kN(r['Femm'])}", showarrow=False, yshift=-14,
                       font={"color": COULEUR["positif"], "size": 12})  # fmt: skip
    titre = (f"Emmanchement {r['nomAjustement']} : retenue F<sub>ret</sub> = μ<sub>a</sub>·p<sub>min</sub>·π·d·L = {_kN(r['Fret'])}"
             f"<br><sup>F<sub>e</sub> = μ<sub>e</sub>·p<sub>max</sub>·π·d·L : effort pour emmancher (flèche bleue) ; Lamé, cotes en mm</sup>")  # fmt: skip
    return _vue(fig, titre, (xa - 2.6 * d, xb + 1.5 * d), (-D / 2 - 0.35 * D, D / 2 + 0.45 * D))
