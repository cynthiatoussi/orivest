"""Récupération des données : Yahoo Finance (source unique), conversion en euros, contrôles des ISIN."""
import json
from datetime import timedelta

import pandas as pd

from . import isin as isin_mod
from .marches import INDICES

NB_MAX_ISIN = 10


class YahooInjoignable(Exception):
    """Yahoo Finance ne répond pas (réseau, limitation de requêtes)."""


def _dates_simples(index):
    """Index de dates sans fuseau horaire ni heure, pour aligner les bourses entre elles."""
    return pd.DatetimeIndex(pd.to_datetime([d.date() if hasattr(d, "date") else d for d in index]))


class SourceYahoo:
    """Accès à Yahoo Finance via la bibliothèque yfinance."""

    nom = "Yahoo Finance"

    def recherche(self, isin):
        import yfinance as yf
        try:
            s = yf.Search(isin, max_results=10, news_count=0, lists_count=0, include_cb=False,
                          recommended=0, raise_errors=True)
            return list(s.quotes or [])
        except Exception as e:  # réseau coupé, limitation, réponse invalide
            raise YahooInjoignable(str(e)) from e

    def historique(self, symbole, debut, fin):
        """Cours de clôture ajustés (dividendes, divisions) et devise de cotation."""
        import yfinance as yf
        t = yf.Ticker(symbole)
        try:
            # Un code inconnu renvoie un tableau vide ; les coupures réseau sont détectées dès la recherche.
            h = t.history(start=debut, end=fin + timedelta(days=1), auto_adjust=True)
        except Exception:
            return None, None
        if h is None or h.empty or "Close" not in h:
            return None, None
        serie = h["Close"].copy()
        serie.index = _dates_simples(serie.index)
        serie = serie[~serie.index.duplicated(keep="last")].dropna()
        devise = (getattr(t, "history_metadata", None) or {}).get("currency")
        return serie, devise

    def actualites(self, symbole, nombre=5):
        import yfinance as yf
        try:
            brut = yf.Ticker(symbole).get_news(count=nombre) or []
        except Exception:
            return []
        sortie = []
        for a in brut:
            c = a.get("content") or a
            lien = (c.get("canonicalUrl") or {}).get("url") or (c.get("clickThroughUrl") or {}).get("url")
            fournisseur = (c.get("provider") or {}).get("displayName", "")
            if c.get("title") and lien and str(lien).startswith("https://"):
                sortie.append({"titre": c["title"], "lien": lien, "source": fournisseur,
                               "date": (c.get("pubDate") or "")[:10]})
        return sortie


class SourceDemo:
    """Données enregistrées (10 actions françaises et l'ETF CAC 40), pour les tests et en secours."""

    nom = "Données de démonstration (Yahoo Finance, téléchargées le 25/11/2026)"
    ACTIONS = {
        "FR0000120271": ("TTE", "TotalEnergies", "Énergie"),
        "FR0010208488": ("ENGI", "Engie", "Services publics"),
        "FR0000121014": ("MC", "LVMH", "Consommation"),
        "FR0000120321": ("OR", "L'Oréal", "Consommation"),
        "FR0000120578": ("SAN", "Sanofi", "Santé"),
        "FR0000121667": ("EL", "EssilorLuxottica", "Santé"),
        "FR0000131104": ("BNP", "BNP Paribas", "Finance"),
        "FR0000120628": ("CS", "Axa", "Finance"),
        "FR0000121972": ("SU", "Schneider Electric", "Industrie"),
        "NL0000235190": ("AIR", "Airbus", "Industrie"),
    }

    def __init__(self, chemin):
        with open(chemin, encoding="utf-8") as f:
            d = json.load(f)
        idx = pd.DatetimeIndex(pd.to_datetime(d["dates"]))
        self.series = {k: pd.Series(v, index=idx, dtype=float).dropna() for k, v in d["series"].items()}

    def recherche(self, isin):
        if isin not in self.ACTIONS:
            return []
        code, nom, secteur = self.ACTIONS[isin]
        return [{"symbol": f"{code}.PA", "longname": nom, "quoteType": "EQUITY", "exchange": "PAR",
                 "exchDisp": "Paris", "sectorDisp": secteur}]

    def historique(self, symbole, debut, fin):
        cle = "CAC" if symbole == "C40.PA" else symbole.split(".")[0]
        s = self.series.get(cle)
        if s is None:
            return None, None
        s = s[(s.index >= pd.Timestamp(debut)) & (s.index <= pd.Timestamp(fin))]
        return s, "EUR"

    def actualites(self, symbole, nombre=5):
        return []


# Devises cotées en centièmes sur Yahoo (pence, agorot...) -> (devise réelle, diviseur)
_SOUS_UNITES = {"GBp": ("GBP", 100), "GBX": ("GBP", 100), "ILA": ("ILS", 100), "ZAc": ("ZAR", 100)}


def en_euros(source, serie, devise, debut, fin):
    """Convertit une série de cours en euros avec le taux de change Yahoo EUR/devise."""
    if serie is None:
        return None
    devise = devise or "EUR"
    if devise in _SOUS_UNITES:
        devise, div = _SOUS_UNITES[devise]
        serie = serie / div
    if devise == "EUR":
        return serie
    fx, _ = source.historique(f"EUR{devise}=X", debut, fin)  # nombre d'unités de devise pour 1 euro
    if fx is None or fx.empty:
        return None
    fx = fx.reindex(serie.index.union(fx.index)).ffill().reindex(serie.index)
    return (serie / fx).dropna()


def controler(saisie, source, debut, fin, annees):
    """Applique les 6 contrôles du cahier des charges à chaque ISIN saisi.

    Retourne (lignes du tableau de contrôle, cotations acceptées, cours en euros des acceptées).
    """
    lignes, acceptees, cours = [], [], {}
    vus = set()
    for brut in isin_mod.nettoyer(saisie):
        ligne = {"ISIN": brut, "Action": "", "Place": "", "Statut": "Refusé", "Raison": ""}
        lignes.append(ligne)
        # 1. Format et chiffre de contrôle
        if not isin_mod.format_valide(brut):
            ligne["Raison"] = "ISIN non valide : vérifiez la saisie (12 caractères, chiffre de contrôle)."
            continue
        # 6. Doublons et nombre maximum
        if brut in vus:
            ligne["Raison"] = "Cet ISIN est déjà dans la liste."
            continue
        if len(acceptees) >= NB_MAX_ISIN:
            ligne["Raison"] = f"{NB_MAX_ISIN} actions au maximum."
            continue
        vus.add(brut)
        # 2, 3, 4. Trouvé sur Yahoo, c'est une action, cotée dans un pays développé
        cot, raison = isin_mod.place_principale(brut, source.recherche(brut))
        if cot is None:
            ligne["Raison"] = raison
            continue
        ligne["Action"], ligne["Place"] = cot["nom"], cot["place"]
        if any(a["symbole"] == cot["symbole"] for a in acceptees):
            ligne["Raison"] = "Cette action est déjà dans la liste sous un autre ISIN."
            continue
        # 5. Historique suffisant
        serie, devise = source.historique(cot["symbole"], debut, fin)
        if serie is None or serie.empty:
            ligne["Raison"] = "Aucun historique de cours disponible."
            continue
        if serie.index[0] > pd.Timestamp(debut) + pd.Timedelta(days=14) or len(serie) < 200 * annees:
            ligne["Raison"] = (f"Historique trop court : cotée depuis le {serie.index[0]:%d/%m/%Y} "
                               f"seulement, il faut {annees} ans.")
            continue
        eur = en_euros(source, serie, devise, debut, fin)
        if eur is None or eur.empty:
            ligne["Raison"] = f"Taux de change EUR/{devise} indisponible."
            continue
        cot["devise"] = devise or "EUR"
        acceptees.append(cot)
        cours[cot["symbole"]] = eur
        ligne["Statut"], ligne["Raison"] = "Acceptée", ""
    return lignes, acceptees, cours


def charger_indices(source, debut, fin):
    """Cours en euros de chaque indice de référence (le premier code Yahoo qui répond)."""
    sortie = {}
    for cle, info in INDICES.items():
        sortie[cle] = None
        for code in info["codes"]:
            try:
                serie, devise = source.historique(code, debut, fin)
            except YahooInjoignable:
                serie = None
            if serie is not None and not serie.empty:
                eur = en_euros(source, serie, devise, debut, fin)
                if eur is not None and not eur.empty:
                    sortie[cle] = {"serie": eur, "code": code}
                    break
    return sortie
