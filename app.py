"""Orivest : application Streamlit de construction de portefeuille (projet de gestion de portefeuille)."""
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from orivest import calculs, donnees, ui
from orivest.marches import INDICES, choisir_indice, nom_pays

st.set_page_config(page_title="Orivest", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)

ICI = os.path.dirname(os.path.abspath(__file__))
DEMO = os.environ.get("ORIVEST_DEMO") == "1"
EXEMPLE = "FR0010208488\nFR0000120628\nFR0000121972\nFR0000121667"
TAUX_DATE = "18/11/2026"
ss = st.session_state


# ---------------- Source de données (Yahoo Finance, avec cache) ----------------

@st.cache_resource
def _source():
    if DEMO:
        return donnees.SourceDemo(os.path.join(ICI, "tests", "demo_prix.json"))
    return donnees.SourceYahoo()


SOURCE = _source()
FIN = date(2026, 10, 30) if DEMO else date.today()


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _recherche(isin):
    return SOURCE.recherche(isin)


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def _historique(symbole, debut, fin):
    return SOURCE.historique(symbole, debut, fin)


@st.cache_data(ttl=3 * 3600, show_spinner=False)
def _actualites(symbole):
    return SOURCE.actualites(symbole)


class SourceCache:
    nom = SOURCE.nom

    def recherche(self, isin):
        return _recherche(isin)

    def historique(self, symbole, debut, fin):
        return _historique(symbole, debut, fin)

    def actualites(self, symbole):
        return _actualites(symbole)


# ---------------- Paramètres ----------------

ss.setdefault("rf", 2.442)
ss.setdefault("plafond", 40)
ss.setdefault("tol", 0.02)
ss.setdefault("annees", 3)
ss.setdefault("strategie", "sharpe")
for _k, _v in {"isin_txt": "", "montant": 100000, "perte": 1500, "horizon": 5}.items():
    ss.setdefault(_k, _v)


def champ(widget, libelle, cle, **kw):
    """Champ dont la valeur est conservée quand on change d'écran."""
    wcle = "w_" + cle
    if wcle not in ss:
        ss[wcle] = ss[cle]

    def _copie():
        ss[cle] = ss[wcle]

    return widget(libelle, key=wcle, on_change=_copie, **kw)


# ---------------- Calculs (mis en cache) ----------------

@st.cache_data(show_spinner=False)
def _base(prix, rf, plafond, tol):
    R = calculs.rendements(prix)
    return R, calculs.stats_actions(R, rf), calculs.combinaisons(R, rf, plafond, tol)


@st.cache_data(show_spinner=False)
def _strategies(prix, rf, plafond, indice_prix, montant):
    return calculs.strategies(prix, rf, plafond, indice_prix, montant)


def etat():
    """Toutes les données dérivées de la dernière analyse, ou None si l'analyse n'a pas été faite."""
    b = ss.get("brut")
    if not b or len(b["acceptees"]) < 2:
        return None
    rf, plafond, tol = ss.rf / 100, ss.plafond / 100, ss.tol
    prix = calculs.aligner(b["cours"])
    R, stats, combi = _base(prix, rf, plafond, tol)
    infos = {a["symbole"]: a for a in b["acceptees"]}
    choix = ss.get("ensemble")
    if choix not in ("suggestion", "vos") or (choix == "suggestion" and not combi["moins_d_actions"]):
        choix = "suggestion" if combi["moins_d_actions"] else "vos"
    cols = list(combi["suggestion"]["Actions"]) if choix == "suggestion" else list(R.columns)
    Rf = R[cols]
    cle, raison = choisir_indice([infos[c]["pays"] for c in cols])
    ind = b["indices"].get(cle)
    remplacement = None
    if ind is None and cle != "MSCIW" and b["indices"].get("MSCIW"):
        remplacement = f"L'indice {INDICES[cle]['nom']} ne répond pas sur Yahoo Finance : comparaison au MSCI World."
        cle, ind = "MSCIW", b["indices"]["MSCIW"]
    strat, rend_indice = _strategies(prix[cols], rf, plafond, ind["serie"] if ind else None, b["montant"])
    choisie = next((s for s in strat if s["cle"] == ss.strategie and s["possible"]), strat[0])
    return {
        "b": b, "prix": prix, "R": R, "stats": stats, "combi": combi, "infos": infos, "choix": choix, "cols": cols, "Rf": Rf,
        "indice_cle": cle, "indice": ind, "raison_indice": raison, "remplacement": remplacement,
        "strategies": strat, "choisie": choisie, "rend_indice": rend_indice, "rf": rf, "plafond": plafond,
    }


def nom(s, infos):
    return infos[s]["nom"] if s in infos else s


def besoin_analyse():
    st.markdown(ui.note("Commencez par saisir vos ISIN et lancer l'analyse.", "info"), unsafe_allow_html=True)
    st.page_link(P_SAISIE, label="Aller à la saisie")


# ---------------- Écran 1 : Saisie ----------------

def page_saisie():
    ui.entete("Étape 1", "Construisons votre portefeuille",
              "Saisissez les ISIN des actions qui vous intéressent. Orivest vérifie chacune, récupère trois ans de "
              "cours sur Yahoo Finance, puis vous propose le portefeuille le moins risqué pour un rendement élevé.")
    if DEMO:
        st.markdown(ui.note("Mode démonstration : les cours viennent d'un fichier Yahoo Finance enregistré "
                            "(10 actions françaises), et non de Yahoo en direct.", "warn"), unsafe_allow_html=True)

    def _exemple():
        ss.isin_txt = ss.w_isin_txt = EXEMPLE

    gauche, droite = st.columns([1.15, 1], gap="large")
    with gauche:
        champ(st.text_area, "ISIN, un par ligne (de 2 à 10)", "isin_txt", height=190,
              placeholder="FR0010208488\nFR0000120628\nUS0378331005")
        st.button("Remplir avec un exemple", on_click=_exemple)
    with droite:
        montant = champ(st.number_input, "Montant à investir (€)", "montant", min_value=1000, step=1000)
        perte = champ(st.number_input, "Perte maximale acceptable par jour (€)", "perte", min_value=0, step=100)
        horizon = champ(st.number_input, "Horizon de placement (années)", "horizon", min_value=1, max_value=40)
    if st.button("Analyser", type="primary"):
        ss.isin_txt = ss.w_isin_txt
        debut = FIN - timedelta(days=round(365.25 * ss.annees))
        with st.spinner("Vérification des ISIN et récupération des cours sur Yahoo Finance..."):
            try:
                src = SourceCache()
                lignes, acceptees, cours = donnees.controler(ss.isin_txt, src, debut, FIN, ss.annees)
                indices = donnees.charger_indices(src, debut, FIN) if len(acceptees) >= 2 else {}
                ss.brut = {"lignes": lignes, "acceptees": acceptees, "cours": cours, "indices": indices,
                           "montant": float(montant), "perte": float(perte), "horizon": int(horizon),
                           "debut": debut, "fin": FIN}
                ss.ensemble = None
                ss.strategie = "sharpe"
            except donnees.YahooInjoignable:
                st.markdown(ui.note("Yahoo Finance ne répond pas pour le moment. Réessayez dans quelques minutes.",
                                    "neg"), unsafe_allow_html=True)
    b = ss.get("brut")
    if not b:
        return
    st.subheader("Contrôle des ISIN")
    lignes = []
    for l in b["lignes"]:
        statut = ui.pill("Acceptée", "ok") if l["Statut"] == "Acceptée" else ui.pill("Refusé", "dom")
        lignes.append([l["ISIN"], l["Action"], l["Place"], statut, l["Raison"]])
    st.markdown(ui.table(["ISIN", "Action", "Place de cotation", "Statut", "Raison"], lignes), unsafe_allow_html=True)
    n = len(b["acceptees"])
    if n >= 2:
        st.markdown(ui.note(f"{n} actions acceptées, cours du {b['debut']:%d/%m/%Y} au {b['fin']:%d/%m/%Y}, "
                            "convertis en euros.", "ok"), unsafe_allow_html=True)
        c1, c2 = st.columns(2)
        c1.page_link(P_ACTIONS, label="Voir vos actions")
        c2.page_link(P_PROPOSITION, label="Voir notre proposition")
    elif b["lignes"]:
        st.markdown(ui.note("Il faut au moins 2 actions acceptées pour construire un portefeuille.", "neg"),
                    unsafe_allow_html=True)


# ---------------- Écran 2 : Vos actions ----------------

def page_actions():
    ui.entete("Étape 2", "Vos actions", "La fiche d'identité de chaque action sur la période : ce qu'elle a "
              "rapporté, à quel point elle a varié, et si le risque a été bien payé.")
    s = etat()
    if s is None:
        return besoin_analyse()
    infos, st_ = s["infos"], s["stats"].sort_values("Rang (Sharpe)")
    ind = s["indice"]
    rb = ind["serie"].pct_change().dropna() if ind else None
    lignes = []
    for sym, r in st_.iterrows():
        a = infos[sym]
        b = calculs.beta(s["R"][sym], rb) if rb is not None else float("nan")
        lignes.append([a["nom"], sym, a["place"], a["devise"], ui.pct(r["Rendement annualisé"]), ui.pct(r["Volatilité"]),
                       ui.num(r["Sharpe"]), ui.num(b), ui.pct(r["VaR 95 % à 1 jour"], 2), int(r["Rang (Sharpe)"])])
    st.markdown(ui.table(["Action", "Symbole", "Place", "Devise", "Rendement / an", "Volatilité", "Sharpe",
                          f"Bêta ({INDICES[s['indice_cle']]['nom']})", "VaR 95 %", "Rang"], lignes,
                         num_cols={4, 5, 6, 7, 8, 9}), unsafe_allow_html=True)
    st.caption(f"Sharpe calculé avec un taux sans risque de {ui.num(ss.rf, 3)} % (€STR). VaR : perte journalière "
               "dépassée seulement 1 jour sur 20 (méthode du cours). Bêta : quand l'indice perd 1 %, ce que perd "
               "l'action en moyenne.")

    st.subheader("Quelles actions bougent ensemble ?")
    C = s["R"].corr()
    noms = [infos[c]["nom"] for c in C.columns]
    fig = go.Figure(go.Heatmap(z=C.values, x=noms, y=noms, zmin=-1, zmax=1,
                               colorscale=[[0, "#0E8C7E"], [0.5, "#FFFFFF"], [1, "#2155E6"]],
                               text=np.vectorize(lambda v: ui.num(v))(C.values), texttemplate="%{text}",
                               hovertemplate="%{y} / %{x} : %{text}<extra></extra>", colorbar=dict(title="Corr.")))
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(ui.figure(fig, 120 + 46 * len(noms)), width="stretch")
    hautes = [(noms[i], noms[j], C.values[i, j]) for i in range(len(noms)) for j in range(i + 1, len(noms))
              if C.values[i, j] > 0.7]
    if hautes:
        st.markdown(ui.note("Corrélation supérieure à 0,7 : " + " ; ".join(f"{a} et {b} ({ui.num(v)})" for a, b, v in hautes)
                            + ". Ces actions évoluent presque pareil et diversifient peu.", "warn"), unsafe_allow_html=True)
    else:
        st.caption("Proche de 1 : elles montent et baissent ensemble. Proche de 0 : chacune suit sa route. "
                   "Négatif : quand l'une baisse, l'autre a tendance à monter. Aucune paire ne dépasse 0,7.")


# ---------------- Écran 3 : Combinaisons ----------------

def page_combinaisons():
    ui.entete("Étape 3", "Combinaisons", "Orivest teste toutes les combinaisons d'au moins deux de vos actions "
              "et regarde si un portefeuille plus petit fait aussi bien.")
    s = etat()
    if s is None:
        return besoin_analyse()
    co, infos, n = s["combi"], s["infos"], len(s["R"].columns)
    sug = co["suggestion"]
    noms_sug = ", ".join(nom(a, infos) for a in sug["Actions"])
    if co["moins_d_actions"]:
        st.markdown(ui.note(f"Vous avez proposé {n} actions, mais {sug['Taille']} suffisent ({noms_sug}) : leur "
                            f"meilleur Sharpe ({ui.num(sug['Sharpe'])}) est à moins de {ui.num(co['tolerance'])} du "
                            f"meilleur possible ({ui.num(co['meilleures']['Sharpe'].max())}).", "info"),
                    unsafe_allow_html=True)
    else:
        st.markdown(ui.note(f"Toutes vos actions sont utiles : aucun portefeuille plus petit n'atteint le même "
                            f"rapport rendement/risque.", "ok"), unsafe_allow_html=True)
    st.markdown(f"**{len(co['toutes'])} combinaisons testées.** Pour chaque taille, la meilleure :")
    lignes, cl = [], {}
    for k, r in co["meilleures"].iterrows():
        if r["Taille"] == sug["Taille"]:
            cl[k] = "rec"
        lignes.append([int(r["Taille"]), ", ".join(nom(a, infos) for a in r["Actions"]), ui.num(r["Sharpe"]),
                       ui.pct(r["Rendement"]), ui.pct(r["Volatilité"]), ui.pct(r["Risque minimal (meilleur de la taille)"])])
    st.markdown(ui.table(["Taille", "Meilleure combinaison", "Meilleur Sharpe", "Rendement", "Volatilité",
                          "Risque minimal possible"], lignes, num_cols={0, 2, 3, 4, 5}, classes_lignes=cl),
                unsafe_allow_html=True)
    st.caption(f"Plafond par action : {ss.plafond} %, relevé à 100 % ÷ taille pour les petites combinaisons. "
               "En théorie, ajouter une action ne dégrade jamais le meilleur portefeuille, car le Solveur peut lui "
               "donner un poids nul : « moins d'actions suffisent » veut dire que les autres n'apportent rien. "
               "Si vous visez surtout le risque le plus bas, la dernière colonne montre ce que chaque taille permet.")

    st.subheader("Quel portefeuille étudier ?")
    options = {}
    if co["moins_d_actions"]:
        options["suggestion"] = f"Notre suggestion : {sug['Taille']} actions ({noms_sug})"
    options["vos"] = f"Vos {n} actions"
    actuel = s["choix"] if s["choix"] in options else list(options)[0]
    choix = st.radio("Portefeuille", list(options), format_func=options.get, index=list(options).index(actuel),
                     label_visibility="collapsed")
    if choix != ss.get("ensemble"):
        ss.ensemble = choix
        st.rerun()
    with st.expander(f"Toutes les combinaisons ({len(co['toutes'])})"):
        t = co["toutes"].head(300).copy()
        t["Actions"] = t["Actions"].map(lambda xs: ", ".join(nom(a, infos) for a in xs))
        st.dataframe(t[["Taille", "Actions", "Sharpe", "Rendement", "Volatilité", "Risque minimal"]],
                     hide_index=True, width="stretch",
                     column_config={"Sharpe": st.column_config.NumberColumn(format="%.2f"),
                                    "Rendement": st.column_config.NumberColumn(format="percent"),
                                    "Volatilité": st.column_config.NumberColumn(format="percent"),
                                    "Risque minimal": st.column_config.NumberColumn(format="percent")})


# ---------------- Écran 4 : Notre proposition ----------------

def page_proposition():
    ui.entete("Étape 4", "Notre proposition", "Trois stratégies calculées sur votre portefeuille. Vous choisissez "
              "une stratégie ; Orivest calcule les poids.")
    s = etat()
    if s is None:
        return besoin_analyse()
    infos, b = s["infos"], s["b"]
    for genre, msg in calculs.alertes(s["choisie"], b["perte"], b["horizon"],
                                      sum(1 for l in b["lignes"] if l["Statut"] != "Acceptée"),
                                      s["combi"] if s["choix"] == "vos" else None,
                                      {k: v["nom"] for k, v in infos.items()}):
        st.markdown(ui.note(msg, genre), unsafe_allow_html=True)

    lignes, cl = [], {}
    for k, x in enumerate(s["strategies"]):
        if not x["possible"]:
            lignes.append([x["nom"], x["regle"], "–", "–", "–", "–", ui.pill("Impossible", "no")])
            continue
        if x["cle"] == "sharpe":
            verdict, cl[k] = ui.pill("Recommandée", "rec"), "rec"
        elif x.get("identique"):
            verdict = ui.pill("Identique à la recommandée", "no")
        elif x["dominee_par"]:
            verdict = ui.pill("Dominée", "dom")
        else:
            verdict = ui.pill("Alternative", "no")
        lignes.append([x["nom"], x["regle"], ui.pct(x["rendement"]), ui.pct(x["volatilite"]), ui.num(x["sharpe"]),
                       ui.eur(x["var_euros"]), verdict])
    st.markdown(ui.table(["Stratégie", "Règle du Solveur", "Rendement / an", "Volatilité", "Sharpe",
                          "VaR 95 % (1 jour)", ""], lignes, num_cols={2, 3, 4, 5}, classes_lignes=cl),
                unsafe_allow_html=True)
    if any(x.get("identique") for x in s["strategies"]):
        st.caption("Avec ce plafond, le portefeuille le moins risqué qui bat l'indice est aussi celui qui a le meilleur "
                   "Sharpe : les deux stratégies donnent les mêmes poids.")
    imp = [x for x in s["strategies"] if not x["possible"]]
    for x in imp:
        st.caption(f"{x['nom']} : {x['raison']}")
    dom = [x for x in s["strategies"] if x["possible"] and x.get("dominee_par")]
    for x in dom:
        st.caption(f"{x['nom']} est dominée : « {x['dominee_par']} » rapporte plus avec moins de risque.")

    possibles = {x["cle"]: x["nom"] for x in s["strategies"] if x["possible"]}
    cle = st.radio("Stratégie retenue", list(possibles), format_func=possibles.get, horizontal=True,
                   index=list(possibles).index(s["choisie"]["cle"]))
    if cle != ss.strategie:
        ss.strategie = cle
        st.rerun()
    x = s["choisie"]
    fi = x.get("indice")
    st.markdown(ui.kpis([
        ("Rendement annualisé", ui.pct(x["rendement"]), "sur les 3 dernières années", True),
        ("Volatilité", ui.pct(x["volatilite"]), "à quel point la valeur varie"),
        ("Ratio de Sharpe", ui.num(x["sharpe"]), "gain obtenu par point de risque"),
        ("VaR 95 % à 1 jour", ui.eur(x["var_euros"]), f"perte maximale acceptée : {ui.eur(b['perte'])}"),
        ("Face à l'indice", ("Battu" if fi["battu"] else "Non battu") if fi else "–",
         f"{INDICES[s['indice_cle']]['nom']} : {ui.pct(fi['rendement_indice'])} / an" if fi else "indice indisponible"),
    ]), unsafe_allow_html=True)

    st.subheader("Composition")
    poids = sorted(x["poids"].items(), key=lambda kv: -kv[1])
    g, d = st.columns([1, 1.1], gap="large")
    with g:
        st.markdown(ui.table(["Action", "Poids", "Montant"],
                             [[nom(a, infos), ui.pct(w), ui.eur(w * b["montant"])] for a, w in poids],
                             num_cols={1, 2}), unsafe_allow_html=True)
        st.caption(f"Plafond : {ss.plafond} % par action. Montant total : {ui.eur(b['montant'])}.")
    with d:
        fig = go.Figure(go.Bar(x=[w for _, w in poids][::-1], y=[nom(a, infos) for a, _ in poids][::-1],
                               orientation="h", marker_color=ui.C["accent"],
                               text=[ui.pct(w) for _, w in poids][::-1], textposition="outside",
                               hovertemplate="%{y} : %{text}<extra></extra>"))
        fig.update_xaxes(tickformat=".0%", range=[0, max(w for _, w in poids) * 1.25])
        st.plotly_chart(ui.figure(fig, 80 + 44 * len(poids)), width="stretch")


# ---------------- Écran 5 : Frontière ----------------

def page_frontiere():
    ui.entete("Étape 5", "Frontière efficiente", "Pour chaque niveau de rendement, le risque le plus bas possible "
              "avec vos actions. Les meilleurs portefeuilles sont sur la courbe.")
    s = etat()
    if s is None:
        return besoin_analyse()
    Rf, infos = s["Rf"], s["infos"]
    mu, S = (Rf.mean() * calculs.JOURS).values, (Rf.cov() * calculs.JOURS).values
    fr = calculs.frontiere(mu, S, s["plafond"], 40)
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=fr["Volatilité"], y=fr["Rendement"], mode="lines", name="Frontière efficiente",
                             line=dict(color=ui.C["accent"], width=3),
                             hovertemplate="Risque %{x:.1%}<br>Rendement %{y:.1%}<extra></extra>"))
    st_ = s["stats"].loc[Rf.columns]
    fig.add_trace(go.Scatter(x=st_["Volatilité"], y=st_["Rendement annualisé"], mode="markers+text", name="Actions",
                             text=[infos[c]["nom"] for c in Rf.columns], textposition="top center",
                             marker=dict(size=9, color="#FFFFFF", line=dict(color=ui.C["navy"], width=1.5)),
                             hovertemplate="%{text}<br>Risque %{x:.1%}<br>Rendement %{y:.1%}<extra></extra>"))
    formes = {"sharpe": ("star", 18, ui.C["accent"]), "tp": ("diamond", 13, ui.C["teal"]),
              "equi": ("square", 11, ui.C["or"])}
    autres = [c for c in s["R"].columns if c not in Rf.columns]
    if autres:
        sa = s["stats"].loc[autres]
        fig.add_trace(go.Scatter(x=sa["Volatilité"], y=sa["Rendement annualisé"], mode="markers+text",
                                 name="Écartées par la suggestion", text=[infos[c]["nom"] for c in autres],
                                 textposition="top center", textfont=dict(color=ui.C["pale"]),
                                 marker=dict(size=8, color="#FFFFFF", line=dict(color=ui.C["pale"], width=1.2)),
                                 hovertemplate="%{text}<br>Risque %{x:.1%}<br>Rendement %{y:.1%}<extra></extra>"))
    for x in s["strategies"]:
        if x["possible"] and not x.get("identique"):
            f, t, c = formes[x["cle"]]
            fig.add_trace(go.Scatter(x=[x["volatilite"]], y=[x["rendement"]], mode="markers", name=x["nom"],
                                     marker=dict(symbol=f, size=t, color=c, line=dict(color="#FFFFFF", width=1)),
                                     hovertemplate=f"{ui.e(x['nom'])}<br>Risque %{{x:.1%}}<br>Rendement %{{y:.1%}}<extra></extra>"))
    fi = s["choisie"].get("indice")
    if fi:
        n_ind = INDICES[s["indice_cle"]]["nom"]
        fig.add_trace(go.Scatter(x=[fi["volatilite_indice"]], y=[fi["rendement_indice"]], mode="markers+text",
                                 name=n_ind, text=[n_ind], textposition="bottom center",
                                 marker=dict(symbol="circle", size=12, color=ui.C["indice"]),
                                 hovertemplate=f"{n_ind}<br>Risque %{{x:.1%}}<br>Rendement %{{y:.1%}}<extra></extra>"))
    xs = list(fr["Volatilité"]) + list(s["stats"]["Volatilité"]) + ([fi["volatilite_indice"]] if fi else [])
    fig.update_xaxes(title="Risque (volatilité annuelle)", tickformat=".0%",
                     range=[min(xs) - 0.015, max(xs) + 0.035])
    fig.update_yaxes(title="Rendement annualisé", tickformat=".0%")
    st.plotly_chart(ui.figure(fig, 520), width="stretch")
    rec = next(x for x in s["strategies"] if x["cle"] == "sharpe")
    st.caption(f"À gauche de la courbe : impossible avec ces actions. À droite : des portefeuilles mal réglés, qui "
               f"pourraient rapporter plus pour le même risque. La stratégie recommandée ({ui.pct(rec['rendement'])} "
               f"pour {ui.pct(rec['volatilite'])} de risque) est le point où la pente depuis le taux sans risque "
               "est la plus forte.")


# ---------------- Écran 6 : Face à l'indice ----------------

def page_indice():
    s = etat()
    ui.entete("Étape 6", "Face à l'indice", "Le portefeuille bat-il l'indice de son marché, et sans prendre trop "
              "de risque ?")
    if s is None:
        return besoin_analyse()
    x, cle = s["choisie"], s["indice_cle"]
    info = INDICES[cle]
    st.markdown(ui.note(s["raison_indice"], "info"), unsafe_allow_html=True)
    if s["remplacement"]:
        st.markdown(ui.note(s["remplacement"], "warn"), unsafe_allow_html=True)
    fi = x.get("indice")
    if not fi:
        st.markdown(ui.note("Indice indisponible sur Yahoo Finance pour le moment.", "neg"), unsafe_allow_html=True)
        return
    st.caption(f"Stratégie : {x['nom']}. Indice suivi avec : {info['support']} (code Yahoo {s['indice']['code']}), "
               "converti en euros.")
    battu = ui.pill("Battu", "ok") if fi["battu"] else ui.pill("Non battu", "dom")
    sharpe_ok = ui.pill("Mieux payé", "ok") if x["sharpe"] > fi["sharpe_indice"] else ui.pill("Moins bien payé", "dom")
    lignes = [
        ["1. Battre l'indice", "Rendement annualisé", ui.pct(x["rendement"]), ui.pct(fi["rendement_indice"]), battu],
        ["2. Sans trop de risque", "Volatilité", ui.pct(x["volatilite"]), ui.pct(fi["volatilite_indice"]),
         ui.pill("Comparable" if x["volatilite"] <= fi["volatilite_indice"] * 1.1 else "Plus risqué",
                 "ok" if x["volatilite"] <= fi["volatilite_indice"] * 1.1 else "dom")],
        ["", "Ratio de Sharpe", ui.num(x["sharpe"]), ui.num(fi["sharpe_indice"]), sharpe_ok],
    ]
    st.markdown(ui.table(["Niveau", "Indicateur", "Portefeuille", info["nom"], "Verdict"], lignes, num_cols={2, 3}),
                unsafe_allow_html=True)

    b100 = fi["base100"]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=b100.index, y=b100["p"], name="Portefeuille", line=dict(color=ui.C["accent"], width=2.4),
                             hovertemplate="%{x|%d/%m/%Y} : %{y:.1f}<extra>Portefeuille</extra>"))
    fig.add_trace(go.Scatter(x=b100.index, y=b100["i"], name=info["nom"], line=dict(color=ui.C["indice"], width=2),
                             hovertemplate="%{x|%d/%m/%Y} : %{y:.1f}<extra>" + info["nom"] + "</extra>"))
    fig.update_yaxes(title="Base 100")
    st.subheader("Évolution de 100 € investis")
    st.plotly_chart(ui.figure(fig, 380), width="stretch")
    m = s["b"]["montant"]
    st.caption(f"{ui.eur(m)} investis seraient devenus {ui.eur(m * (1 + fi['perf_portefeuille']))}, contre "
               f"{ui.eur(m * (1 + fi['perf_indice']))} dans l'indice.")

    st.subheader("Le détail")
    st.markdown(ui.kpis([
        ("Tracking error", ui.pct(fi["tracking_error"]), "à quel point le portefeuille s'écarte de l'indice"),
        ("Surperformance", ui.pct(fi["surperformance"], signe=True), "par an, en moyenne"),
        ("Ratio d'information", ui.num(fi["ratio_information"]), "s'écarter de l'indice a-t-il payé ?"),
        ("Bêta", ui.num(fi["beta"]), "quand l'indice perd 1 %, ce que perd le portefeuille"),
    ]), unsafe_allow_html=True)

    st.subheader("Et face aux autres indices ?")
    lignes = []
    for k, d in s["b"]["indices"].items():
        if not d:
            lignes.append([INDICES[k]["nom"], "indisponible", "–", "–", ""])
            continue
        c = calculs.face_a_l_indice(x["valeur"], d["serie"], s["rf"])
        lignes.append([INDICES[k]["nom"] + (" (référence)" if k == cle else ""), ui.pct(c["rendement_indice"]),
                       ui.pct(c["volatilite_indice"]), ui.num(c["sharpe_indice"]),
                       ui.pill("Battu", "ok") if x["rendement"] > c["rendement_indice"] else ui.pill("Non battu", "dom")])
    st.markdown(ui.table(["Indice", "Rendement / an", "Volatilité", "Sharpe", "Portefeuille"], lignes,
                         num_cols={1, 2, 3}), unsafe_allow_html=True)
    st.caption("Pour information seulement : la référence reste l'indice qui correspond aux marchés du portefeuille.")


# ---------------- Écran 7 : Actualités ----------------

def page_actualites():
    ui.entete("Actualités", "Actualités", "Les dernières nouvelles des actions de votre portefeuille, d'après "
              "Yahoo Finance.")
    s = etat()
    if s is None:
        return besoin_analyse()
    for sym in s["cols"]:
        st.markdown(f"### {ui.e(nom(sym, s['infos']))}")
        art = _actualites(sym)
        if not art:
            st.caption("Aucune actualité disponible pour le moment.")
            continue
        items = "".join(f'<li><a href="{ui.e(a["lien"])}" target="_blank" rel="noopener">{ui.e(a["titre"])}</a>'
                        f' <span style="color:#8794A8">· {ui.e(a["source"])} {ui.e(a["date"])}</span></li>' for a in art)
        st.markdown(f"<ul>{items}</ul>", unsafe_allow_html=True)


# ---------------- Écran 8 : Méthode ----------------

def page_methode():
    ui.entete("Méthode", "Méthode et limites", "Les formules utilisées, expliquées simplement.")
    b = ss.get("brut")
    periode = f"du {b['debut']:%d/%m/%Y} au {b['fin']:%d/%m/%Y}" if b else f"sur {ss.annees} ans"
    st.markdown(ui.table(["Indicateur", "Calcul", "Ce qu'il dit"], [
        ["Rendement quotidien", "Cours du jour ÷ cours de la veille − 1", "La variation d'un jour"],
        ["Rendement annualisé", "Moyenne des rendements quotidiens × 252", "Ce que l'action rapporte par an"],
        ["Volatilité", "Écart-type des rendements quotidiens × √252", "À quel point elle varie"],
        ["Ratio de Sharpe", "(Rendement − taux sans risque) ÷ volatilité", "Le gain obtenu par point de risque"],
        ["Risque du portefeuille", "√(w' Σ w), Σ = matrice de covariance × 252", "Tient compte des corrélations (diversification)"],
        ["VaR 95 % à 1 jour", "Rendements triés ; rang = n × 5 % arrondi au supérieur ; valeur à ce rang", "19 jours sur 20, la perte ne dépasse pas ce niveau"],
        ["Bêta", "Pente des rendements du portefeuille sur ceux de l'indice", "Sensibilité aux mouvements de l'indice"],
        ["Tracking error", "Écart-type de (portefeuille − indice) × √252", "À quel point on s'écarte de l'indice"],
        ["Ratio d'information", "Surperformance ÷ tracking error", "Si s'écarter de l'indice a payé"],
    ]), unsafe_allow_html=True)
    st.subheader("Paramètres")
    st.markdown(ui.table(["Paramètre", "Valeur"], [
        ["Source des données", SOURCE.nom],
        ["Période", periode],
        ["Cours", "Clôtures ajustées des dividendes et des divisions, converties en euros"],
        ["Taux sans risque", f"{ui.num(ss.rf, 3)} % (€STR, BCE, {TAUX_DATE})"],
        ["Plafond par action", f"{ss.plafond} % (jamais sous 100 % ÷ nombre d'actions)"],
        ["Seuil de suggestion", f"{ui.num(ss.tol)} point de Sharpe"],
        ["Optimisation", "scipy.optimize, méthode SLSQP (l'équivalent du Solveur GRG non linéaire d'Excel)"],
    ]), unsafe_allow_html=True)
    st.subheader("Limites")
    st.markdown("""
- **Le passé ne garantit pas l'avenir** : tout est mesuré sur l'historique récent.
- **Biais rétrospectif** : les poids sont choisis et testés sur la même période, ce qui flatte les résultats.
- **MSCI World** : être coté dans un pays développé ne veut pas dire faire partie de l'indice (environ 1 300 grandes et moyennes entreprises).
- **Yahoo Finance** n'est pas une source officielle : gratuite et très utilisée, mais sans garantie de service.
- **La VaR n'est pas la perte maximale** : elle dit où commencent les 5 % pires jours, pas jusqu'où ils vont.
""")


# ---------------- Navigation ----------------

P_SAISIE = st.Page(page_saisie, title="Saisie", url_path="saisie", default=True)
P_ACTIONS = st.Page(page_actions, title="Vos actions", url_path="actions")
P_COMBI = st.Page(page_combinaisons, title="Combinaisons", url_path="combinaisons")
P_PROPOSITION = st.Page(page_proposition, title="Notre proposition", url_path="proposition")
P_FRONTIERE = st.Page(page_frontiere, title="Frontière", url_path="frontiere")
P_INDICE = st.Page(page_indice, title="Face à l'indice", url_path="indice")
P_NEWS = st.Page(page_actualites, title="Actualités", url_path="actualites")
P_METHODE = st.Page(page_methode, title="Méthode", url_path="methode")

st.logo(os.path.join(ICI, "assets", "logo.svg"), size="large")

nav = st.navigation({"Parcours": [P_SAISIE, P_ACTIONS, P_COMBI, P_PROPOSITION, P_FRONTIERE, P_INDICE],
                     "Compléments": [P_NEWS, P_METHODE]}, position="sidebar")

with st.sidebar:
    with st.expander("Paramètres"):
        st.number_input("Taux sans risque, €STR (%)", min_value=0.0, max_value=10.0, step=0.01, format="%.3f", key="rf")
        st.slider("Plafond par action (%)", min_value=10, max_value=100, step=5, key="plafond")
        st.number_input("Seuil de suggestion (Sharpe)", min_value=0.0, max_value=0.2, step=0.01, key="tol")
        st.selectbox("Période (années)", [2, 3, 4, 5], key="annees",
                     help="Relancez l'analyse après un changement de période.")
    b = ss.get("brut")
    if b:
        st.caption(f"Yahoo Finance · {b['debut']:%d/%m/%Y} au {b['fin']:%d/%m/%Y}")

nav.run()
