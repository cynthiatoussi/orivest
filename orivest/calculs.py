"""Moteur de calcul d'Orivest : statistiques, Solveur, combinaisons, stratégies, comparaison à l'indice.

Les formules sont celles du cours et de notre fichier Excel :
- rendement annualisé = moyenne des rendements quotidiens x 252
- volatilité = écart-type des rendements quotidiens x racine(252)
- Sharpe = (rendement - taux sans risque) / volatilité
- risque du portefeuille = racine(w' Σ w), Σ = matrice de covariance annualisée
- VaR 95 % à 1 jour, méthode du cours : rang = n x (1 - 95 %) arrondi au supérieur
"""
import itertools
import math

import numpy as np
import pandas as pd
from scipy.optimize import minimize

JOURS = 252


# ---------- Statistiques de base ----------

def aligner(cours):
    """Garde uniquement les jours où toutes les séries ont un cours (bourses aux calendriers différents)."""
    return pd.concat(cours, axis=1, join="inner").sort_index().dropna()


def rendements(prix):
    return prix.pct_change().iloc[1:]


def var_cours(r, niveau=0.95):
    """VaR historique, méthode du cours : on trie, on prend la valeur au rang n x (1 - niveau) arrondi au-dessus."""
    s = np.sort(np.asarray(r, dtype=float))
    k = max(1, math.ceil(len(s) * (1 - niveau)))
    return -s[k - 1]


def stats_actions(R, rf):
    mu = R.mean() * JOURS
    vol = R.std(ddof=1) * math.sqrt(JOURS)
    t = pd.DataFrame({
        "Rendement annualisé": mu,
        "Volatilité": vol,
        "Sharpe": (mu - rf) / vol,
        "VaR 95 % à 1 jour": R.apply(var_cours),
    })
    t["Rang (Sharpe)"] = t["Sharpe"].rank(ascending=False, method="min").astype(int)
    return t


def beta(r, rb):
    a = pd.concat([r, rb], axis=1, join="inner").dropna()
    v = a.iloc[:, 1].var(ddof=1)
    return float(a.iloc[:, 0].cov(a.iloc[:, 1]) / v) if v > 0 else float("nan")


# ---------- Optimisation (l'équivalent du Solveur d'Excel) ----------

def perf(w, mu, S):
    w = np.asarray(w, dtype=float)
    return float(w @ mu), float(np.sqrt(max(w @ S @ w, 0.0)))


def plafond_effectif(plafond, n):
    """Le plafond ne peut pas descendre sous 100 % / n, sinon aucune combinaison ne fait 100 %."""
    return max(plafond, 1.0 / n)


def _contraintes(n, cap):
    return [(0.0, cap)] * n, [{"type": "eq", "fun": lambda w: w.sum() - 1.0, "jac": lambda w: np.ones(n)}]


def max_sharpe(mu, S, rf, plafond, departs=1, graine=0):
    """Poids qui maximisent le ratio de Sharpe (total 100 %, poids >= 0, poids <= plafond)."""
    mu, S = np.asarray(mu, float), np.asarray(S, float)
    n = len(mu)
    cap = plafond_effectif(plafond, n)
    egal = np.full(n, 1.0 / n)
    if cap <= 1.0 / n + 1e-12:
        return egal

    def f(w):
        sig = math.sqrt(max(w @ S @ w, 1e-16))
        return -(w @ mu - rf) / sig

    def g(w):
        Sw = S @ w
        sig = math.sqrt(max(w @ Sw, 1e-16))
        ex = w @ mu - rf
        return -(mu / sig - ex * Sw / sig ** 3)

    bornes, eq = _contraintes(n, cap)
    rng = np.random.default_rng(graine)
    meilleur, val = egal, f(egal)
    for i in range(departs):
        w0 = egal if i == 0 else np.minimum(rng.dirichlet(np.ones(n)), cap)
        w0 = w0 / w0.sum()
        res = minimize(f, w0, jac=g, method="SLSQP", bounds=bornes, constraints=eq,
                       options={"ftol": 1e-12, "maxiter": 500})
        w = np.clip(res.x, 0, cap)
        w = w / w.sum()
        if f(w) < val - 1e-12:
            meilleur, val = w, f(w)
    return meilleur


def rendement_max(mu, plafond):
    """Rendement maximum atteignable avec le plafond : on remplit les meilleures actions jusqu'au plafond."""
    mu = np.asarray(mu, float)
    cap = plafond_effectif(plafond, len(mu))
    w, reste = np.zeros(len(mu)), 1.0
    for i in np.argsort(-mu):
        w[i] = min(cap, reste)
        reste -= w[i]
        if reste <= 1e-12:
            break
    return float(w @ mu), w


def min_vol(mu, S, plafond, rendement_min=None, egal_a=None):
    """Poids du risque minimal. Option : rendement >= rendement_min (méthode du TP), ou = egal_a (frontière).

    Retourne None si la contrainte de rendement est impossible à respecter.
    """
    mu, S = np.asarray(mu, float), np.asarray(S, float)
    n = len(mu)
    cap = plafond_effectif(plafond, n)
    bornes, cons = _contraintes(n, cap)
    rmax, wmax = rendement_max(mu, plafond)
    if rendement_min is not None:
        if rmax < rendement_min - 1e-10:
            return None
        cons = cons + [{"type": "ineq", "fun": lambda w: w @ mu - rendement_min, "jac": lambda w: mu}]
    if egal_a is not None:
        cons = cons + [{"type": "eq", "fun": lambda w: w @ mu - egal_a, "jac": lambda w: mu}]
    departs = [np.full(n, 1.0 / n), wmax]
    meilleur = None
    for w0 in departs:
        res = minimize(lambda w: w @ S @ w, w0, jac=lambda w: 2 * S @ w, method="SLSQP",
                       bounds=bornes, constraints=cons, options={"ftol": 1e-14, "maxiter": 500})
        w = np.clip(res.x, 0, cap)
        w = w / w.sum()
        ok = (rendement_min is None or w @ mu >= rendement_min - 1e-6) and \
             (egal_a is None or abs(w @ mu - egal_a) < 1e-5)
        if ok and (meilleur is None or w @ S @ w < meilleur @ S @ meilleur):
            meilleur = w
    return meilleur


def frontiere(mu, S, plafond, points=30):
    """Frontière efficiente : pour chaque niveau de rendement, le risque le plus bas possible."""
    w0 = min_vol(mu, S, plafond)
    r0, _ = perf(w0, mu, S)
    r1, _ = rendement_max(mu, plafond)
    sortie = []
    for cible in np.linspace(r0, r1, points):
        w = w0 if cible == r0 else min_vol(mu, S, plafond, egal_a=cible)
        if w is not None:
            r, v = perf(w, mu, S)
            sortie.append({"Volatilité": v, "Rendement": r})
    return pd.DataFrame(sortie)


# ---------- Combinaisons ----------

def combinaisons(R, rf, plafond, tolerance=0.02):
    """Teste toutes les combinaisons d'au moins 2 actions.

    Pour chacune : meilleur Sharpe et risque minimal (plafond >= 100 % / taille).
    Suggestion : la plus petite taille dont le meilleur Sharpe est à moins de `tolerance`
    du meilleur Sharpe toutes tailles confondues.
    """
    noms = list(R.columns)
    mu_all = (R.mean() * JOURS).values
    S_all = (R.cov() * JOURS).values
    lignes = []
    for k in range(2, len(noms) + 1):
        for idx in itertools.combinations(range(len(noms)), k):
            idx = list(idx)
            mu, S = mu_all[idx], S_all[np.ix_(idx, idx)]
            w = max_sharpe(mu, S, rf, plafond)
            r, v = perf(w, mu, S)
            wv = min_vol(mu, S, plafond)
            _, vmin = perf(wv, mu, S)
            lignes.append({"Actions": tuple(noms[i] for i in idx), "Taille": k,
                           "Sharpe": (r - rf) / v, "Rendement": r, "Volatilité": v,
                           "Risque minimal": vmin, "Poids": dict(zip([noms[i] for i in idx], w))})
    toutes = pd.DataFrame(lignes)
    meilleures = toutes.loc[toutes.groupby("Taille")["Sharpe"].idxmax()].sort_values("Taille").reset_index(drop=True)
    plus_bas = toutes.groupby("Taille")["Risque minimal"].min()
    meilleures["Risque minimal (meilleur de la taille)"] = meilleures["Taille"].map(plus_bas)
    s_max = meilleures["Sharpe"].max()
    taille_ok = meilleures.loc[meilleures["Sharpe"] >= s_max - tolerance, "Taille"].min()
    suggestion = meilleures.loc[meilleures["Taille"] == taille_ok].iloc[0]
    complete = meilleures.loc[meilleures["Taille"] == len(noms)].iloc[0]
    # Une action à poids nul (ou presque) dans la combinaison complète n'apporte rien
    inutiles = [a for a, p in complete["Poids"].items() if p < 0.005]
    return {
        "toutes": toutes.sort_values("Sharpe", ascending=False).reset_index(drop=True),
        "meilleures": meilleures,
        "suggestion": suggestion,
        "complete": complete,
        "moins_d_actions": int(taille_ok) < len(noms),
        "inutiles": inutiles,
        "tolerance": tolerance,
    }


# ---------- Portefeuille, stratégies et indice ----------

def valeur_portefeuille(prix, w):
    """Valeur d'un euro investi le premier jour (poids constants, comme dans le fichier Excel)."""
    R = rendements(prix)
    v = np.concatenate([[1.0], np.cumprod(1 + R.values @ np.asarray(w, float))])
    return pd.Series(v, index=prix.index)


def face_a_l_indice(valeur, indice_prix, rf):
    """Compare la valeur du portefeuille à l'indice sur leurs jours communs."""
    a = pd.concat({"p": valeur, "i": indice_prix}, axis=1, join="inner").dropna()
    r = a.pct_change().iloc[1:]
    rp, ri = r["p"], r["i"]
    ecart = rp - ri
    te = ecart.std(ddof=1) * math.sqrt(JOURS)
    rend_i = ri.mean() * JOURS
    vol_i = ri.std(ddof=1) * math.sqrt(JOURS)
    surperf = ecart.mean() * JOURS
    base100 = a / a.iloc[0] * 100
    return {
        "rendement_indice": rend_i, "volatilite_indice": vol_i, "sharpe_indice": (rend_i - rf) / vol_i,
        "var_indice": var_cours(ri),
        "rendement_portefeuille": rp.mean() * JOURS,
        "tracking_error": te, "surperformance": surperf, "ratio_information": surperf / te if te > 0 else float("nan"),
        "beta": beta(rp, ri), "battu": rp.mean() > ri.mean(), "base100": base100,
        "perf_portefeuille": a["p"].iloc[-1] / a["p"].iloc[0] - 1, "perf_indice": a["i"].iloc[-1] / a["i"].iloc[0] - 1,
    }


def strategies(prix, rf, plafond, indice_prix, montant):
    """Les trois stratégies du cahier des charges, calculées sur le portefeuille retenu (cours en euros)."""
    R = rendements(prix)
    noms = list(R.columns)
    mu = (R.mean() * JOURS).values
    S = (R.cov() * JOURS).values
    n = len(noms)
    # Rendement de l'indice sur les jours du portefeuille, pour la méthode du TP
    rend_indice = None
    if indice_prix is not None:
        a = indice_prix.reindex(prix.index).dropna()
        rend_indice = float(a.pct_change().iloc[1:].mean() * JOURS)

    defs = [
        ("sharpe", "Meilleur rapport rendement/risque",
         "Maximise le ratio de Sharpe", max_sharpe(mu, S, rf, plafond, departs=6)),
        ("tp", "Risque minimal en battant l'indice",
         "Minimise la volatilité, avec un rendement au moins égal à celui de l'indice",
         min_vol(mu, S, plafond, rendement_min=rend_indice) if rend_indice is not None else None),
        ("equi", "Équipondérée", "Le même poids pour chaque action (témoin)", np.full(n, 1.0 / n)),
    ]
    sortie = []
    for cle, nom, regle, w in defs:
        st = {"cle": cle, "nom": nom, "regle": regle, "possible": w is not None}
        if w is None:
            st["raison"] = ("Aucune combinaison de poids ne rapporte autant que l'indice avec ce plafond."
                            if rend_indice is not None else "Indice indisponible.")
            sortie.append(st)
            continue
        r, v = perf(w, mu, S)
        rp = pd.Series(R.values @ w, index=R.index)
        st.update({
            "poids": dict(zip(noms, w)), "rendement": r, "volatilite": v, "sharpe": (r - rf) / v,
            "var95": var_cours(rp), "var_euros": var_cours(rp) * montant,
            "valeur": valeur_portefeuille(prix, w),
        })
        if indice_prix is not None:
            st["indice"] = face_a_l_indice(st["valeur"], indice_prix, rf)
            # Verdict sur les chiffres officiels du portefeuille (mêmes jours que l'indice)
            st["indice"]["battu"] = r > rend_indice
        sortie.append(st)
    # Méthode du TP identique à la recommandée (mêmes poids) : on le signale au lieu de l'afficher deux fois
    rec = sortie[0]
    for s in sortie[1:]:
        s["identique"] = bool(s["possible"] and rec["possible"] and
                              max(abs(s["poids"][a] - rec["poids"][a]) for a in noms) < 0.005)
    # Stratégie dominée : une autre rapporte au moins autant avec au plus autant de risque (et mieux sur un point)
    possibles = [s for s in sortie if s["possible"]]
    for s in possibles:
        s["dominee_par"] = None
        for o in possibles:
            if o is s:
                continue
            if o["rendement"] >= s["rendement"] - 1e-9 and o["volatilite"] <= s["volatilite"] + 1e-9 and \
                    (o["rendement"] > s["rendement"] + 1e-6 or o["volatilite"] < s["volatilite"] - 1e-6):
                s["dominee_par"] = o["nom"]
                break
    return sortie, rend_indice


def alertes(strategie, perte_max, horizon, refus, combi, noms=None):
    msgs = []
    if strategie.get("possible") and perte_max and strategie["var_euros"] > perte_max:
        msgs.append(("neg", f"La VaR du portefeuille ({strategie['var_euros']:,.0f} €) dépasse la perte maximale "
                            f"que vous acceptez ({perte_max:,.0f} €). Environ un jour sur 20, la perte serait plus "
                            "forte. Choisissez la stratégie à risque minimal ou un montant plus faible.".replace(",", " ")))
    if horizon is not None and horizon < 3:
        msgs.append(("warn", f"Votre horizon ({horizon} an{'s' if horizon > 1 else ''}) est court. Les actions sont un "
                             "placement de long terme : une baisse peut ne pas avoir le temps d'être rattrapée."))
    if refus:
        msgs.append(("warn", f"{refus} ISIN refusé{'s' if refus > 1 else ''} : voir l'écran Saisie."))
    if combi and combi["moins_d_actions"]:
        s = combi["suggestion"]
        liste = ", ".join((noms or {}).get(a, a) for a in s["Actions"])
        msgs.append(("info", f"{s['Taille']} actions suffisent ({liste}) pour le même rapport "
                             "rendement/risque : voir l'écran Combinaisons."))
    return msgs
