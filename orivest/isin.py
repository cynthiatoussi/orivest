"""Contrôle d'un ISIN : format, chiffre de contrôle, et choix de la place de cotation principale."""
import re

from .marches import PLACES, PAYS_DEVELOPPES, HORS_COTE, REGIONALES_DE, nom_pays

_FORMAT = re.compile(r"^[A-Z]{2}[A-Z0-9]{9}[0-9]$")


def nettoyer(texte):
    """Découpe la saisie (une ligne, des virgules, des espaces) en une liste d'ISIN en majuscules."""
    morceaux = re.split(r"[\s,;]+", (texte or "").upper())
    return [m for m in morceaux if m]


def cle_valide(isin):
    """Chiffre de contrôle d'un ISIN (algorithme de Luhn, lettres A=10 ... Z=35)."""
    chiffres = "".join(str(int(c, 36)) for c in isin[:-1]) + isin[-1]
    total, double = 0, False
    for c in reversed(chiffres):
        d = int(c)
        if double:
            d *= 2
            if d > 9:
                d -= 9
        total += d
        double = not double
    return total % 10 == 0


def format_valide(isin):
    return bool(_FORMAT.match(isin)) and cle_valide(isin)


def place_principale(isin, resultats):
    """Parmi les résultats de la recherche Yahoo, garde la cotation principale de l'action.

    Retourne (cotation, None) ou (None, raison du refus).
    """
    if not resultats:
        return None, "Aucune valeur trouvée sur Yahoo Finance pour cet ISIN."
    actions = [q for q in resultats if (q.get("quoteType") or "").upper() == "EQUITY"]
    if not actions:
        genre = (resultats[0].get("quoteType") or "").upper()
        libelle = {"ETF": "un ETF", "MUTUALFUND": "un fonds", "INDEX": "un indice",
                   "BOND": "une obligation", "FUTURE": "un contrat à terme"}.get(genre, "un produit")
        return None, f"Cet ISIN correspond à {libelle}, pas à une action."
    cotees = [q for q in actions if q.get("exchange") not in HORS_COTE]
    if not cotees:
        return None, "Cette action n'est négociée que hors cote (OTC) : pas de place de cotation officielle."

    pays_isin = isin[:2]

    def rang(q):
        place = q.get("exchange")
        pays = PLACES.get(place)
        return (
            0 if pays == pays_isin else 1,           # d'abord la bourse du pays de l'ISIN
            # Xetra et les places régionales allemandes cotent beaucoup d'actions étrangères en second marché
            1 if pays == "DE" and pays_isin != "DE" else 0,
            1 if place in REGIONALES_DE else 0,       # éviter les places allemandes régionales
            1 if place == "IOB" else 0,               # éviter le carnet international de Londres
            cotees.index(q),                          # sinon, l'ordre de pertinence de Yahoo
        )

    choix = sorted(cotees, key=rang)[0]
    place = choix.get("exchange")
    pays = PLACES.get(place)
    if pays is None:
        return None, f"Place de cotation non reconnue ({choix.get('exchDisp') or place})."
    if pays not in PAYS_DEVELOPPES:
        return None, (f"Action cotée en {nom_pays(pays)}, un marché qui ne fait pas partie des pays "
                      "développés du MSCI World : elle n'est pas couverte par notre indice de référence.")
    return {
        "isin": isin,
        "symbole": choix.get("symbol"),
        "nom": choix.get("longname") or choix.get("shortname") or choix.get("symbol"),
        "place": choix.get("exchDisp") or place,
        "code_place": place,
        "pays": pays,
        "secteur": choix.get("sectorDisp") or choix.get("sector") or "",
    }, None
