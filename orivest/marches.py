"""Référentiels : pays développés du MSCI World, places de cotation Yahoo, indices de référence."""

# Les 23 pays développés du MSCI World (codes ISO à 2 lettres).
# La Grèce (GR) rejoindra la liste en mai 2027 : l'ajouter à ce moment-là.
PAYS_DEVELOPPES = {
    "AT": "Autriche", "AU": "Australie", "BE": "Belgique", "CA": "Canada",
    "CH": "Suisse", "DE": "Allemagne", "DK": "Danemark", "ES": "Espagne",
    "FI": "Finlande", "FR": "France", "GB": "Royaume-Uni", "HK": "Hong Kong",
    "IE": "Irlande", "IL": "Israël", "IT": "Italie", "JP": "Japon",
    "NL": "Pays-Bas", "NO": "Norvège", "NZ": "Nouvelle-Zélande", "PT": "Portugal",
    "SE": "Suède", "SG": "Singapour", "US": "États-Unis",
}

# Code de place de cotation renvoyé par la recherche Yahoo -> pays.
PLACES = {
    # États-Unis
    "NYQ": "US", "NMS": "US", "NGM": "US", "NCM": "US", "ASE": "US", "PCX": "US", "BTS": "US", "NYS": "US",
    # Canada
    "TOR": "CA", "VAN": "CA", "CNQ": "CA", "NEO": "CA",
    # Europe
    "PAR": "FR", "AMS": "NL", "BRU": "BE", "LIS": "PT", "MIL": "IT", "MCE": "ES",
    "GER": "DE", "FRA": "DE", "STU": "DE", "DUS": "DE", "MUN": "DE", "BER": "DE", "HAM": "DE", "HAN": "DE",
    "VIE": "AT", "EBS": "CH", "VTX": "CH", "LSE": "GB", "IOB": "GB", "ISE": "IE",
    "CPH": "DK", "STO": "SE", "HEL": "FI", "OSL": "NO",
    # Autres pays développés
    "TLV": "IL", "ASX": "AU", "NZE": "NZ", "HKG": "HK", "JPX": "JP", "TYO": "JP", "OSA": "JP", "SES": "SG",
    # Marchés émergents ou non couverts (reconnus pour donner un message clair)
    "SHH": "CN", "SHZ": "CN", "BSE": "IN", "NSI": "IN", "SAO": "BR", "KSC": "KR", "KOE": "KR",
    "TAI": "TW", "TWO": "TW", "JNB": "ZA", "MEX": "MX", "SAU": "SA", "IST": "TR", "WSE": "PL",
    "ATH": "GR", "SET": "TH", "KLS": "MY", "JKT": "ID", "SGO": "CL", "BUE": "AR", "PHS": "PH",
}

NOMS_PAYS_AUTRES = {
    "CN": "Chine", "IN": "Inde", "BR": "Brésil", "KR": "Corée du Sud", "TW": "Taïwan",
    "ZA": "Afrique du Sud", "MX": "Mexique", "SA": "Arabie saoudite", "TR": "Turquie",
    "PL": "Pologne", "GR": "Grèce", "TH": "Thaïlande", "MY": "Malaisie", "ID": "Indonésie",
    "CL": "Chili", "AR": "Argentine", "PH": "Philippines",
}

# Marchés hors cote (OTC) : jamais retenus comme place principale.
HORS_COTE = {"PNK", "OQB", "OQX", "OBB", "OEM", "OGM", "OTC"}
# Places allemandes régionales : moins liquides que Xetra (GER).
REGIONALES_DE = {"FRA", "STU", "DUS", "MUN", "BER", "HAM", "HAN"}


def nom_pays(code):
    return PAYS_DEVELOPPES.get(code) or NOMS_PAYS_AUTRES.get(code) or code


# Indices de référence. Les cours Yahoo « ajustés » d'un ETF intègrent les dividendes versés,
# ce qui rend la comparaison juste avec nos cours d'actions ajustés.
# Chaque indice a une liste de codes Yahoo essayés dans l'ordre (le premier qui répond est gardé).
INDICES = {
    "CAC40": {"nom": "CAC 40", "pays": "FR", "codes": ["C40.PA", "^FCHI"],
              "support": "ETF Amundi CAC 40 (dividendes réinvestis)"},
    "SP500": {"nom": "S&P 500", "pays": "US", "codes": ["SXR8.DE", "^SP500TR", "^GSPC"],
              "support": "ETF iShares Core S&P 500, coté en euros"},
    "DAX": {"nom": "DAX", "pays": "DE", "codes": ["^GDAXI"],
            "support": "Indice DAX (indice de performance, dividendes inclus)"},
    "FTSE100": {"nom": "FTSE 100", "pays": "GB", "codes": ["ISF.L", "^FTSE"],
                "support": "ETF iShares Core FTSE 100"},
    "MSCIW": {"nom": "MSCI World", "pays": None, "codes": ["CW8.PA", "EUNL.DE", "URTH"],
              "support": "ETF Amundi MSCI World, coté en euros"},
}
INDICE_PAR_PAYS = {v["pays"]: k for k, v in INDICES.items() if v["pays"]}


def choisir_indice(pays_des_actions):
    """Règle du cahier des charges : une seule place -> indice national (si prévu), sinon MSCI World."""
    pays = sorted(set(pays_des_actions))
    if len(pays) == 1:
        p = pays[0]
        if p in INDICE_PAR_PAYS:
            cle = INDICE_PAR_PAYS[p]
            raison = (f"Toutes vos actions sont cotées en {nom_pays(p)} : "
                      f"la comparaison juste est l'indice de ce marché, le {INDICES[cle]['nom']}.")
            return cle, raison
        raison = (f"Toutes vos actions sont cotées en {nom_pays(p)}, mais nous ne suivons pas d'indice "
                  "national pour ce pays : nous utilisons l'indice mondial, le MSCI World.")
        return "MSCIW", raison
    noms = ", ".join(nom_pays(p) for p in pays)
    raison = (f"Vos actions sont cotées dans {len(pays)} pays ({noms}) : "
              "la comparaison juste est un indice mondial, le MSCI World.")
    return "MSCIW", raison
