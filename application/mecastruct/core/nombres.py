"""Écriture des nombres à la française, la même pour les tableaux, le bloc-notes, le dossier et les explications.

Virgule décimale, espace pour les milliers, signe moins « − », puissances de dix « 1,2·10⁻⁵ ». Affichage seulement :
ni les valeurs calculées, ni les fichiers de projet, ni les formules Excel ne passent par ici.
"""

import math
import re

BRUIT = 1e-15  # en dessous, c'est un reste d'arrondi (le plus petit moment quadratique saisi reste très au-dessus)
_EXPOSANTS = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


def _milliers(entier: str) -> str:
    return f"{int(entier):,}".replace(",", " ")


def _puissance(mantisse: str, n: int) -> str:
    return mantisse.replace(".", ",").replace("-", "−") + "·10" + str(n).translate(_EXPOSANTS)


def nombre(x, chiffres: int = 5, entiers: bool = True) -> str:
    """`x` avec `chiffres` chiffres significatifs : « 1 586,98 », « 1,2·10⁻⁵ » ; « – » pour une valeur absente.

    `entiers` : une valeur ronde (sous 10¹²) s'écrit en entier, sans arrondi ni puissance de dix.
    """
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    if math.isinf(x):
        return "∞" if x > 0 else "−∞"
    if abs(x) < BRUIT:
        return "0"
    if entiers and x == int(x) and abs(x) < 1e12:
        t = str(int(x))
    else:
        t = format(float(x), f".{chiffres}g")
    if "e" in t:
        mantisse, _, exposant = t.partition("e")
        return _puissance(mantisse, int(exposant))
    entier, _, dec = t.lstrip("-").partition(".")
    return ("−" if t.startswith("-") else "") + _milliers(entier) + ("," + dec if dec else "")


_UNITES = r"(?:N·m|kN·m|N/mm|N|kN|J|W|kW|tr/min|h|mm⁴|mm³|mm²|mm|cm⁴|m|MPa|GPa|Pa|kg|s|µm)(?![\w])"
_SCI = re.compile(r"(?<![\w.,])([-−]?)(\d+(?:[.,]\d+)?)e([-+−])(\d{1,3})(?![\w])(?=(\s?" + _UNITES + r")?)")
_POINTS = re.compile(r"\d+(?:\.\d+)+")
# un point qui suit ces mots fait partie d'une désignation ou d'un renvoi (classe 8.8, tableau 6.2, § 6.3)
_RENVOI = re.compile(r"(?:classe|classes|tableau|§|annexe|Éq\.|éq\.|article|clause|chapitre|version|Python|MathJax)\s*$")
_MOINS = re.compile(r"(?<![\w.,)\]²³·\-/])-(?=\d)")
_MOINS_BINAIRE = re.compile(r"(?<=[\ds²³)]) - (?=\d)")
_GRAND = re.compile(r"(?<![\w.,·/\-])(\d{4,})(?=,\d|(?:\s|·)" + _UNITES + ")")


def _sci(m: re.Match) -> str:
    signe, mantisse, sens, exposant, unite = m.groups()
    n = int(exposant) * (1 if sens == "+" else -1)
    if n <= -15 or (n <= -8 and unite and unite.strip() in ("N", "kN", "N·m", "kN·m", "mm", "m")):
        return "0"
    return _puissance(signe + mantisse, n)


def _point(m: re.Match) -> str:
    t = m[0]
    if t.count(".") > 1 or _RENVOI.search(m.string[: m.start()]):
        return t
    return t.replace(".", ",")


def texte_fr(texte) -> str:
    """Phrase écrite par un calcul (« Ty(s) = 10414.241*s - 44576.057 N ») remise à la notation française."""
    t = str(texte).replace("kyNum", "ky").replace("kNum", "k")
    t = _SCI.sub(_sci, t)
    t = _POINTS.sub(_point, t)
    t = re.sub(r"(?<=\d)\*(?=s\b)", "·", t)
    t = re.sub(r"\bs\^([23])(?!\d)", lambda m: "s" + "²³"[int(m[1]) - 2], t)
    t = _MOINS.sub("−", t)
    t = _MOINS_BINAIRE.sub(" − ", t)
    return _GRAND.sub(lambda m: _milliers(m[1]), t)


def latex_fr(formule: str) -> str:
    """Même notation dans une formule LaTeX : virgule « {,} » et puissances de dix « \\cdot 10^{7} »."""
    def sci(m: re.Match) -> str:
        n = int(m[3]) * (1 if m[2] == "+" else -1)
        return "0" if n <= -15 else rf"{m[1]}\cdot 10^{{{n}}}"

    t = re.sub(r"(?<![A-Za-z\\\d.])(\d+(?:\.\d+)?)e([-+−])(\d{1,3})(?![A-Za-z\d])", sci, str(formule))
    t = re.sub(r"(?<![\d.])(\d+)\.(\d+)(?![\d.])", r"\1{,}\2", t)
    return t.replace("kyNum", "k_y").replace("kNum", "k")


_HORS_TEXTE = re.compile(r"(<script\b.*?</script>|<style\b.*?</style>|<svg\b.*?</svg>|<[^>]+>)", re.S | re.I)
_MATHS = re.compile(r"(\$\$.*?\$\$|\$[^$]*\$|\\\[.*?\\\]|\\\(.*?\\\))", re.S)


def html_fr(page: str) -> str:
    """Applique `texte_fr` au texte d'un fragment HTML et `latex_fr` à ses formules ; balises et scripts intacts."""
    morceaux = _HORS_TEXTE.split(page)
    for i in range(0, len(morceaux), 2):  # indices pairs : texte entre les balises
        parties = _MATHS.split(morceaux[i])
        morceaux[i] = "".join(latex_fr(p) if j % 2 else texte_fr(p) for j, p in enumerate(parties))
    return "".join(morceaux)
