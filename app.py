"""Orivest : application Streamlit de construction de portefeuille (projet de gestion de portefeuille)."""
import math
import os
from datetime import date, timedelta

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from orivest import calculs, donnees, excel, ui
from orivest.marches import INDICES, choisir_indice, nom_pays

st.set_page_config(page_title="Orivest", layout="wide", initial_sidebar_state="expanded")
st.markdown(ui.CSS, unsafe_allow_html=True)

ICI = os.path.dirname(os.path.abspath(__file__))
DEMO = os.environ.get("ORIVEST_DEMO") == "1"
H_RANGEE2 = 330  # hauteur des deux graphiques de la 2e rangée de la Synthèse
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
ss.tol = 0.02  # seuil de suggestion fixe (expliqué dans l'écran Méthode)
ss.setdefault("annees", 3)
ss.setdefault("strategie", "sharpe")
ss.setdefault("portefeuilles", [])
for _k, _v in {"isin_txt": "", "montant": 100000, "perte": 1500, "horizon": 5}.items():
    ss.setdefault(_k, _v)


def champ(widget, libelle, cle, **kw):
    """Champ dont la valeur est conservée quand on change d'écran."""
    wcle = "w_" + cle
    if wcle not in ss:
        ss[wcle] = ss[cle]

    def _copie():
        if ss[wcle] is None:  # bouton désélectionné : on garde le choix précédent
            ss[wcle] = ss[cle]
        else:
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
        "d0": prix.index[0], "d1": prix.index[-1],
    }


def nom(s, infos):
    return infos[s]["nom"] if s in infos else s


def besoin_analyse():
    st.markdown(ui.note("Commencez par saisir vos ISIN et lancer l'analyse.", "info"), unsafe_allow_html=True)
    st.page_link(P_SAISIE, label="Aller à la saisie")

COURT = {"sharpe": "Sharpe max", "tp": "Risque min., bat l'indice", "equi": "Équipondérée"}


def code(sym):
    return sym.split(".")[0]


def md(h):
    st.markdown(h, unsafe_allow_html=True)


def entete(page, titre=None, chapeau=None):
    """Fil d'Ariane, période et source, comme l'en-tête de l'Orivest d'origine."""
    b = ss.get("brut")
    meta = ""
    if b and len(b["acceptees"]) >= 2:
        s_ = etat()
        n = len(s_["prix"]) if s_ else 0
        ref = INDICES[s_["indice_cle"]]["nom"] if s_ else "–"
        src = ('<span class="ov-pillsrc warn">Données de démonstration</span>' if DEMO
               else '<span class="ov-pillsrc">Cours réels Yahoo Finance</span>')
        d0, d1 = (s_["d0"], s_["d1"]) if s_ else (b["debut"], b["fin"])
        meta = (f'<div class="ov-meta"><span>Cours du {d0:%d/%m/%Y} au {d1:%d/%m/%Y} · {n} séances · '
                f'référence {ui.e(ref)}</span>{src}</div>')
    md(f'<div class="ov-top"><div><div class="ov-crumb">Orivest / <b>{ui.e(page)}</b></div>{meta}</div></div>')
    if titre:
        md(f'<div class="ov-title">{ui.e(titre)}{ui.aide(chapeau)}</div>')


def couleurs(cols):
    return {c: ui.SERIES[i % len(ui.SERIES)] for i, c in enumerate(cols)}


def afficher_alertes(s):
    b = s["b"]
    for genre, msg in calculs.alertes(s["choisie"], b["perte"], b["horizon"],
                                      sum(1 for l in b["lignes"] if l["Statut"] != "Acceptée"),
                                      s["combi"] if s["choix"] == "vos" else None,
                                      {k: v["nom"] for k, v in s["infos"].items()}):
        md(ui.note(msg, genre))


# ---------------- Enregistrement des portefeuilles (5 au maximum) ----------------

NB_PORTEFEUILLES = 5


def enregistrer(s, nom_ptf):
    """Enregistre le portefeuille affiché (actions, stratégie, résultats) et prépare son classeur Excel."""
    lst = ss.portefeuilles
    x, b, infos, ind = s["choisie"], s["b"], s["infos"], s["indice"]
    if len(lst) >= NB_PORTEFEUILLES:
        return False, f"{NB_PORTEFEUILLES} portefeuilles au maximum : supprimez-en un pour en enregistrer un nouveau."
    if ind is None:
        return False, "Indice de référence indisponible : impossible d'enregistrer ce portefeuille pour le moment."
    signature = (tuple(s["cols"]), x["cle"], ss.plafond, round(b["montant"]))
    if any(p["signature"] == signature for p in lst):
        return False, "Ce portefeuille est déjà enregistré."
    fi = x["indice"]
    toutes = list(s["R"].columns)
    prix_x = calculs.aligner({**{c: b["cours"][c] for c in toutes}, "INDICE": ind["serie"]})
    Rf = s["Rf"]
    mu, S = (Rf.mean() * calculs.JOURS).values, (Rf.cov() * calculs.JOURS).values
    plafond_eff = max(s["plafond"], 1 / len(s["cols"]))
    combis = [{"Taille": int(r["Taille"]), "Actions": tuple(r["Actions"]), "Sharpe": float(r["Sharpe"]),
               "Rendement": float(r["Rendement"]), "Volatilité": float(r["Volatilité"]),
               "Risque minimal": float(r["Risque minimal"]), "Poids": {k: float(v) for k, v in r["Poids"].items()}}
              for _, r in s["combi"]["toutes"].iterrows()]
    p = {
        "nom": (nom_ptf or "").strip() or f"Portefeuille {len(lst) + 1}", "signature": signature,
        "enregistre_le": date.today().strftime("%d/%m/%Y"),
        "saisie": b["lignes"], "toutes": [{**infos[c], "pays_nom": nom_pays(infos[c]["pays"])} for c in toutes],
        "selection": list(s["cols"]), "choix": s["choix"], "actions": [infos[c] for c in s["cols"]], "prix": prix_x,
        "rf": s["rf"], "taux_date": TAUX_DATE, "plafond": plafond_eff, "plafond_saisi": s["plafond"],
        "tolerance": s["combi"]["tolerance"], "montant": b["montant"], "perte": b["perte"],
        "horizon": b["horizon"], "annees": ss.annees,
        "indice_nom": INDICES[s["indice_cle"]]["nom"], "indice_code": ind["code"], "indice_raison": s["raison_indice"],
        "indice_remplacement": s["remplacement"], "strategie_nom": x["nom"], "strategie_cle": x["cle"], "poids": x["poids"],
        "strategies": [{k: v for k, v in y.items() if k not in ("valeur", "indice")} for y in s["strategies"]],
        "combis_toutes": combis, "taille_suggeree": int(s["combi"]["suggestion"]["Taille"]),
        "frontiere": calculs.frontiere(mu, S, plafond_eff, 30).to_dict("records"),
        "resume": {"rendement": x["rendement"], "volatilite": x["volatilite"], "sharpe": x["sharpe"],
                   "var_euros": x["var_euros"], "te": fi["tracking_error"], "rend_indice": fi["rendement_indice"],
                   "vol_indice": fi["volatilite_indice"], "battu": x["rendement"] > fi["rendement_indice"],
                   "valeur_finale": b["montant"] * x["valeur"].iloc[-1]},
    }
    # Tout ce qu'il faut pour rouvrir ce portefeuille plus tard (écran Mes portefeuilles, bouton Ouvrir)
    p["etat"] = {"brut": b, "rf": ss.rf, "plafond": ss.plafond, "annees": ss.annees, "ensemble": s["choix"],
                 "strategie": x["cle"], "isin_txt": ss.isin_txt, "montant": ss.montant, "perte": ss.perte,
                 "horizon": ss.horizon}
    p["excel"] = excel.classeur(p)
    lst.append(p)
    return True, f"« {p['nom']} » enregistré ({len(lst)}/{NB_PORTEFEUILLES}). Retrouvez-le dans l'onglet 5. Mes portefeuilles."


def etat_depuis(p):
    """Reconstitue l'état d'analyse d'un portefeuille enregistré avant l'ajout du bouton Ouvrir,
    à partir de ce qu'il contient déjà (ISIN saisis, actions, cours en euros, paramètres). None si impossible."""
    if not all(k in p for k in ("saisie", "toutes", "selection", "prix", "plafond_saisi", "annees")):
        return None
    prix = p["prix"]
    cle = next((k for k, v in INDICES.items() if v["nom"] == p["indice_nom"]), None)
    brut = {"lignes": p["saisie"], "acceptees": [{k: v for k, v in a.items() if k != "pays_nom"} for a in p["toutes"]],
            "cours": {a["symbole"]: prix[a["symbole"]] for a in p["toutes"]},
            "indices": {cle: {"serie": prix["INDICE"], "code": p["indice_code"]}} if cle else {},
            "montant": p["montant"], "perte": p["perte"], "horizon": p.get("horizon", 5),
            "debut": prix.index[0].date(), "fin": prix.index[-1].date()}
    return {"brut": brut, "rf": round(p["rf"] * 100, 3), "plafond": int(round(p["plafond_saisi"] * 100)),
            "annees": p["annees"], "ensemble": p["choix"], "strategie": p["strategie_cle"],
            "isin_txt": "\n".join(l["ISIN"] for l in p["saisie"]), "montant": int(round(p["montant"])),
            "perte": int(round(p["perte"])), "horizon": int(p.get("horizon", 5))}


def ouvrir(i):
    """Remet l'application dans l'état où était le portefeuille enregistré n° i, puis ouvre la Synthèse."""
    p = ss.portefeuilles[i]
    e = p.get("etat") or etat_depuis(p)
    if e is None:
        return
    p["etat"] = e
    ss.brut = e["brut"]
    for k in ("rf", "plafond", "annees", "strategie", "isin_txt", "montant", "perte", "horizon"):
        ss[k] = e[k]
        ss["w_" + k] = e[k]
    ss.ensemble = e["ensemble"]
    ss.aller_synthese = True


def portefeuille_affiche(s):
    """Nom du portefeuille enregistré qui correspond exactement à ce qui est affiché, sinon None."""
    sig = (tuple(s["cols"]), s["choisie"]["cle"], ss.plafond, round(s["b"]["montant"]))
    return next((p for p in ss.portefeuilles if p["signature"] == sig), None)


# ---------------- Graphiques ----------------

def fig_bandeau(s):
    x, m = s["choisie"], s["b"]["montant"]
    fi = x.get("indice")
    fig = go.Figure()
    if fi:
        b100 = fi["base100"]
        pv, iv, idx = b100["p"] * m / 100, b100["i"] * m / 100, b100.index
    else:
        pv, iv, idx = x["valeur"] * m, None, x["valeur"].index
    bas = min(pv.min(), iv.min() if iv is not None else pv.min()) * 0.96
    haut = max(pv.max(), iv.max() if iv is not None else pv.max()) * 1.03
    fig.add_trace(go.Scatter(x=idx, y=[bas] * len(idx), mode="lines", line=dict(width=0), hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=idx, y=pv, mode="lines", name="Portefeuille", line=dict(color="#8DB6FF", width=2.4),
                             fill="tonexty", fillcolor="rgba(141,182,255,.16)",
                             hovertemplate="Portefeuille : %{y:,.0f} €<extra></extra>"))
    if iv is not None:
        nomi = INDICES[s["indice_cle"]]["nom"]
        fig.add_trace(go.Scatter(x=idx, y=iv, mode="lines", name=nomi,
                                 line=dict(color="rgba(255,255,255,.55)", width=1.5, dash="dash"),
                                 hovertemplate=nomi + " : %{y:,.0f} €<extra></extra>"))
    ui.style_bandeau(fig, 300)
    tv, tt = ui.ticks_mois(idx)
    yv, yt = ui.ticks_euros(bas, haut)
    fig.update_xaxes(tickvals=tv, ticktext=tt, hoverformat="%d/%m/%Y")
    fig.update_yaxes(tickvals=yv, ticktext=yt, range=[bas, haut])
    return fig


def fig_donut(s, coul):
    x, m = s["choisie"], s["b"]["montant"]
    poids = [(a, w) for a, w in x["poids"].items()]
    fig = go.Figure(go.Pie(labels=[nom(a, s["infos"]) for a, _ in poids], values=[w for _, w in poids], hole=0.74,
                           sort=False, direction="clockwise", textinfo="none",
                           marker=dict(colors=[coul[a] for a, _ in poids], line=dict(color="#FFFFFF", width=4)),
                           hovertemplate="%{label} : %{percent}<extra></extra>"))
    n = sum(1 for _, w in poids if w >= 0.0005)
    fig.add_annotation(text=f"<b>{ui.eur(m)}</b>", x=0.5, y=0.54, showarrow=False,
                       font=dict(family="Sora, system-ui", size=20, color=ui.C["navy"]))
    fig.add_annotation(text=f"répartis sur {n} actions", x=0.5, y=0.42, showarrow=False,
                       font=dict(size=12, color=ui.C["gris"]))
    ui.style_clair(fig, 230)
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0))
    return fig


def fig_rr(s, hauteur=380):
    Rf, infos, rf = s["Rf"], s["infos"], s["rf"]
    mu, S = (Rf.mean() * calculs.JOURS).values, (Rf.cov() * calculs.JOURS).values
    fr = calculs.frontiere(mu, S, s["plafond"], 30)
    st_ = s["stats"]
    fig = go.Figure()
    rec = next(x for x in s["strategies"] if x["cle"] == "sharpe")
    xmax = max(list(st_["Volatilité"]) + list(fr["Volatilité"])) * 1.1
    pente = (rec["rendement"] - rf) / rec["volatilite"]
    fig.add_trace(go.Scatter(x=[0, xmax], y=[rf, rf + pente * xmax], mode="lines", hoverinfo="skip",
                             line=dict(color=ui.C["pale"], width=1.2, dash="dash")))
    fig.add_trace(go.Scatter(x=fr["Volatilité"], y=fr["Rendement"], mode="lines", line=dict(color=ui.C["navy"], width=2.4),
                             hovertemplate="Frontière<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
    autres = [c for c in st_.index if c not in Rf.columns]
    if autres:
        sa = st_.loc[autres]
        fig.add_trace(go.Scatter(x=sa["Volatilité"], y=sa["Rendement annualisé"], mode="markers+text",
                                 text=[code(c) for c in autres], textposition="middle right",
                                 textfont=dict(size=11, color=ui.C["pale"]),
                                 marker=dict(size=9, color="#C9D1DE"),
                                 customdata=[infos[c]["nom"] for c in autres],
                                 hovertemplate="%{customdata}<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
    sr = st_.loc[list(Rf.columns)]
    fig.add_trace(go.Scatter(x=sr["Volatilité"], y=sr["Rendement annualisé"], mode="markers+text",
                             text=[code(c) for c in Rf.columns], textposition="middle right",
                             textfont=dict(size=11, color=ui.C["navy"]), marker=dict(size=11, color=ui.C["accent"]),
                             customdata=[infos[c]["nom"] for c in Rf.columns],
                             hovertemplate="%{customdata}<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
    fi = s["choisie"].get("indice")
    if fi:
        nomi = INDICES[s["indice_cle"]]["nom"]
        fig.add_trace(go.Scatter(x=[fi["volatilite_indice"]], y=[fi["rendement_indice"]], mode="markers+text",
                                 text=[nomi], textposition="middle right", textfont=dict(size=11, color=ui.C["gris"]),
                                 marker=dict(size=10, symbol="square", color=ui.C["indice"]),
                                 hovertemplate=nomi + "<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
    formes = {"sharpe": (ui.C["navy"], 13), "tp": (ui.C["teal"], 11), "equi": (ui.C["indice"], 10)}
    for x in s["strategies"]:
        if x["possible"] and not x.get("identique"):
            c, t = formes[x["cle"]]
            fig.add_trace(go.Scatter(x=[x["volatilite"]], y=[x["rendement"]], mode="markers",
                                     marker=dict(symbol="diamond", size=t, color=c, line=dict(color="#FFFFFF", width=1.5)),
                                     hovertemplate=ui.e(x["nom"]) + "<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
    fig.add_annotation(x=rec["volatilite"], y=rec["rendement"], text="<b>Recommandé</b>", showarrow=False, yshift=16,
                       font=dict(size=11, color=ui.C["navy"]))
    ys = list(st_["Rendement annualisé"]) + list(fr["Rendement"]) + ([fi["rendement_indice"]] if fi else [])
    ui.style_clair(fig, hauteur)
    fig.update_yaxes(range=[min(0, min(ys)) - 0.04, max(ys) * 1.25 + 0.02])
    fig.update_xaxes(range=[-0.004, xmax], tickformat=".0%", title=dict(text="Risque (volatilité annualisée)", font=dict(size=12)))
    fig.update_yaxes(tickformat=".0%", title=dict(text="Rendement annualisé", font=dict(size=12)))
    return fig


def legende_rr(s):
    nomi = INDICES[s["indice_cle"]]["nom"] if s["choisie"].get("indice") else "Indice"
    items = [f'<span><i style="background:{ui.C["accent"]}"></i>Actions retenues</span>']
    if len(s["Rf"].columns) < len(s["R"].columns):
        items.append('<span><i style="background:#C9D1DE"></i>Actions écartées</span>')
    items.append(f'<span><i class="sq" style="background:{ui.C["indice"]}"></i>{ui.e(nomi)}</span>')
    for x in s["strategies"]:
        if x["possible"] and not x.get("identique"):
            c = {"sharpe": ui.C["navy"], "tp": ui.C["teal"], "equi": ui.C["indice"]}[x["cle"]]
            items.append(f'<span><i class="sq" style="background:{c};transform:rotate(45deg);width:9px;height:9px"></i>'
                         f'{ui.e(COURT[x["cle"]] if x["cle"] != "sharpe" else "Recommandé")}</span>')
    items.append(f'<span><i class="ln" style="background:{ui.C["navy"]}"></i>Frontière efficiente</span>')
    items.append('<span><i class="dash"></i>Droite du taux sans risque</span>')
    return '<div class="ov-legend2">' + "".join(items) + "</div>"


def fig_var(rp, var, hauteur=290):
    pas = 0.0025
    lo, hi = math.floor(rp.min() / pas) * pas, math.ceil(rp.max() / pas) * pas
    bords = np.arange(lo, hi + pas / 2, pas)
    nb, _ = np.histogram(rp, bins=bords)
    milieux = (bords[:-1] + bords[1:]) / 2
    coul = ["#D2382C" if m + pas / 2 <= -var + 1e-12 else ("#E8A39C" if m - pas / 2 < -var else "#9DB4E8") for m in milieux]
    fig = go.Figure(go.Bar(x=milieux, y=nb, width=pas * 0.98, marker=dict(color=coul, line=dict(width=0)),
                           customdata=np.stack([bords[:-1], bords[1:]], axis=1),
                           hovertemplate="De %{customdata[0]:.2%} à %{customdata[1]:.2%} : %{y} jours<extra></extra>"))
    fig.add_shape(type="line", x0=-var, x1=-var, y0=0, y1=1, yref="paper", line=dict(color=ui.C["navy"], width=1.5, dash="dash"))
    fig.add_annotation(x=-var, y=1, yref="paper", text=f"<b>VaR 95 % : {ui.pct(-var, 2)}</b>", showarrow=False,
                       xanchor="right", xshift=-6, font=dict(size=11, color=ui.C["navy"]))
    ui.style_clair(fig, hauteur)
    fig.update_layout(bargap=0)
    fig.update_xaxes(tickformat=".0%", title=dict(text="Rendement du jour", font=dict(size=12)))
    fig.update_yaxes(title=dict(text="Nombre de jours", font=dict(size=12)))
    return fig


# ---------------- Écran : Saisie ----------------

def page_saisie():
    entete("Saisie", "Construisons votre portefeuille",
           "Orivest vérifie chaque ISIN (format, clé, place de cotation dans un pays développé du MSCI World), "
           "récupère les cours sur Yahoo Finance, les convertit en euros, puis calcule le meilleur portefeuille.")
    if DEMO:
        md(ui.note("Mode démonstration : les cours viennent d'un fichier Yahoo Finance enregistré "
                   "(10 actions françaises), et non de Yahoo en direct.", "warn"))

    def _exemple():
        ss.isin_txt = ss.w_isin_txt = EXEMPLE

    with st.container(key="card_saisie"):
        gauche, droite = st.columns([1.15, 1], gap="large")
        with gauche:
            champ(st.text_area, "ISIN, un par ligne (de 2 à 10)", "isin_txt", height=196,
                  help="Actions cotées dans l'un des 23 pays développés du MSCI World.",
                  placeholder="FR0010208488\nFR0000120628\nUS0378331005")
            st.button("Remplir avec un exemple", on_click=_exemple)
        with droite:
            montant = champ(st.number_input, "Montant à investir (€)", "montant", min_value=1000, step=1000,
                            help="Sert à traduire les pourcentages en euros (répartition, VaR, valeur atteinte).")
            perte = champ(st.number_input, "Perte maximale acceptable par jour (€)", "perte", min_value=0, step=100,
                          help="Comparée à la VaR 95 % en euros : une alerte s'affiche si la VaR la dépasse.")
            horizon = champ(st.number_input, "Horizon de placement (années)", "horizon", min_value=1, max_value=40,
                            help="Durée pendant laquelle le client compte garder son argent placé. Ne change pas les "
                                 "calculs : une alerte s'affiche s'il est inférieur à 3 ans, car les actions sont un "
                                 "placement de long terme.")
        lancer = st.button("Analyser", type="primary")
    if lancer:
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
                ss.strategie = ss.w_strategie = "sharpe"
                if len(acceptees) >= 2 and len(acceptees) == len(lignes):
                    st.switch_page(P_SYNTHESE)
            except donnees.YahooInjoignable:
                md(ui.note("Yahoo Finance ne répond pas pour le moment. Réessayez dans quelques minutes.", "neg"))
    b = ss.get("brut")
    if not b:
        return
    with st.container(key="card_controle"):
        md(ui.h3("Contrôle des ISIN", "6 contrôles par ISIN"))
        lignes = [[l["ISIN"], l["Action"], l["Place"],
                   ui.pill("Acceptée", "pos") if l["Statut"] == "Acceptée" else ui.pill("Refusé", "neg"), l["Raison"]]
                  for l in b["lignes"]]
        md(ui.table(["ISIN", "Action", "Place de cotation", "Statut", "Raison"], lignes))
        n = len(b["acceptees"])
        if n >= 2:
            md(ui.note(f"{n} actions acceptées, cours du {b['debut']:%d/%m/%Y} au {b['fin']:%d/%m/%Y}, convertis en euros.", "ok"))
            st.page_link(P_SYNTHESE, label="Voir la synthèse")
        elif b["lignes"]:
            md(ui.note("Il faut au moins 2 actions acceptées pour construire un portefeuille.", "neg"))


# ---------------- Écran : Synthèse ----------------

def page_synthese():
    s = etat()
    c1, c2 = st.columns([3.2, 1.3], vertical_alignment="center")
    with c1:
        entete("Synthèse")
    if s is None:
        return besoin_analyse()
    deja = portefeuille_affiche(s)
    with c2:
        if deja:  # ce portefeuille est déjà enregistré (ou vient d'être rouvert) : on affiche son nom
            md(f'<div style="text-align:right">{ui.pill("Portefeuille enregistré : " + deja["nom"], "calm")}</div>')
        elif st.button("Enregistrer ce portefeuille", key="enr_synthese", help=f"{len(ss.portefeuilles)}/{NB_PORTEFEUILLES} enregistrés",
                     width="stretch", disabled=len(ss.portefeuilles) >= NB_PORTEFEUILLES):
            ok, msg = enregistrer(s, "")
            st.toast(msg)
            if ok:
                st.rerun()
    x, b, infos = s["choisie"], s["b"], s["infos"]
    m, fi = b["montant"], s["choisie"].get("indice")
    nomi = INDICES[s["indice_cle"]]["nom"]
    coul = couleurs(list(x["poids"]))
    afficher_alertes(s)

    # Bandeau
    perf = x["valeur"].iloc[-1] - 1
    perf_i = fi["perf_indice"] if fi else None
    with st.container(key="hero"):
        g, d = st.columns([1.7, 1])
        with g:
            sur = (f"Notre suggestion · {len(s['cols'])} actions sur {len(s['R'].columns)}" if s["choix"] == "suggestion"
                   else f"Vos {len(s['cols'])} actions")
            sous = (f"Valeur atteinte au {s['d1']:%d/%m/%Y} par {ui.eur(m)} placés le {s['d0']:%d/%m/%Y}, avec la "
                    f"répartition {'recommandée' if x['cle'] == 'sharpe' else 'affichée'}.")
            if fi:
                sous += f" Le même montant placé sur le {nomi} vaudrait {ui.eur(m * (1 + perf_i))}."
            puces = f'<span class="ov-chip {"up" if perf >= 0 else "down"}">{ui.pct(perf, 1, True)} en {ss.annees} ans</span>'
            if fi:
                dpt = (perf - perf_i) * 100
                puces += (f'<span class="ov-chip ghost"><span class="{"t-up" if dpt >= 0 else "t-down"}">'
                          f'{ui.num(dpt, 1, True)} pts</span>&nbsp;vs {ui.e(nomi)}</span>')
            md(f'<div class="ov-eyebrow">{ui.e(sur)}</div><div class="ov-big">{ui.eur(m * (1 + perf))}</div>'
               f'<div class="ov-hsub">{ui.e(sous)}</div><div class="ov-chips">{puces}</div>')
        with d:
            leg = '<span><i style="background:#8DB6FF"></i>Portefeuille</span>'
            if fi:
                leg += f'<span><i style="background:rgba(255,255,255,.55)"></i>{ui.e(nomi)} (même montant)</span>'
            md(f'<div class="ov-hright"><span class="ov-tag">Stratégie : <b>{ui.e(COURT[x["cle"]])}</b></span>'
               f'<div class="ov-legend">{leg}</div></div>')
        st.plotly_chart(fig_bandeau(s), width="stretch", theme=None, config=ui.CONFIG)
        actions = " · ".join(code(a) for a, w in x["poids"].items() if w >= 0.0005)
        md('<div class="ov-hfoot">' + "".join(f'<div><div class="k">{k}</div><div class="v">{ui.e(v)}</div></div>' for k, v in [
            ("Montant placé", ui.eur(m)), ("Actions", actions), ("Indice de référence", nomi),
            ("Période", f"{s['d0']:%d/%m/%Y} – {s['d1']:%d/%m/%Y}")]) + "</div>")

    # Indicateurs clés
    md(ui.kpis([
        {"k": "Rendement annualisé", "v": ui.pct(x["rendement"]), "c": f"{nomi} : {ui.pct(fi['rendement_indice'])}" if fi else "",
         "bon": x["rendement"] >= fi["rendement_indice"] if fi else None, "x": "Ce que le portefeuille a rapporté en moyenne par an."},
        {"k": "Risque (volatilité)", "v": ui.pct(x["volatilite"]), "c": f"{nomi} : {ui.pct(fi['volatilite_indice'])}" if fi else "",
         "bon": x["volatilite"] <= fi["volatilite_indice"] if fi else None, "x": "L'ampleur habituelle des hausses et des baisses sur un an."},
        {"k": "Ratio de Sharpe", "v": ui.num(x["sharpe"]), "c": f"{nomi} : {ui.num(fi['sharpe_indice'])}" if fi else "",
         "bon": x["sharpe"] >= fi["sharpe_indice"] if fi else None, "x": "Gain au-delà du placement sans risque, par point de risque pris."},
        {"k": "Tracking error", "v": ui.pct(fi["tracking_error"]) if fi else "–",
         "c": f"Ratio d'information : {ui.num(fi['ratio_information'])}" if fi else "",
         "etat": ("bon" if fi["ratio_information"] >= 0.5 else "moyen" if fi["ratio_information"] >= 0 else "alerte") if fi else "info",
         "x": f"À quel point le portefeuille s'écarte du {nomi}, par an."},
        {"k": "VaR 95 % à 1 jour", "v": ui.pct(-x["var95"], 2),
         "c": f"soit {ui.eur(x['var_euros'])}" + (f" · limite {ui.eur(b['perte'])}" if b["perte"] else ""),
         "etat": "alerte" if b["perte"] and x["var_euros"] > b["perte"] else
                 (("bon" if x["var95"] <= fi["var_indice"] else "moyen") if fi else "info"),
         "x": "95 jours sur 100, la perte du jour ne dépasse pas ce niveau."
              + (f" {nomi} : {ui.pct(-fi['var_indice'], 2)}." if fi else "")
              + (" Alerte si elle dépasse la perte maximale acceptée par le client." if b["perte"] else "")},
    ]))

    # Répartition et stratégies
    # Rangée 1 : Répartition | Stratégies ; rangée 2 : Le choix du portefeuille | Rendement/risque
    g, d = st.columns([0.92, 2.08], gap="medium")
    with g, st.container(key="card_rep"):
        md(ui.h3("Répartition"))
        st.plotly_chart(fig_donut(s, coul), width="stretch", theme=None, config=ui.CONFIG)
        lg = ""
        for a, w in sorted(x["poids"].items(), key=lambda kv: -kv[1]):
            lg += (f'<div class="ov-lg"><span class="nm"><i style="background:{coul[a]}"></i><span>{ui.e(nom(a, infos))} · '
                   f'<span class="ov-mini">{ui.e(infos[a]["place"])}</span></span></span><b>{ui.pct(w)} · {ui.eur(w * m)}</b></div>'
                   f'<div class="ov-bar"><span style="width:{w * 100:.1f}%;background:{coul[a]}"></span></div>')
        md(lg)
    with d, st.container(key="card_strat"):
        eq = next(y for y in s["strategies"] if y["cle"] == "equi")
        rec = s["strategies"][0]
        n_act = len(rec["poids"])
        bulle = ("Recommandée : le meilleur rapport gain/risque (Sharpe maximal). Le moins risqué : la volatilité la plus "
                 "basse en rapportant au moins autant que l'indice. Équipondérée : même poids partout, sert de témoin.")
        if not eq.get("identique") and rec["sharpe"] > eq["sharpe"] + 0.005:
            bulle += f" Ici, le Solveur porte le Sharpe de {ui.num(eq['sharpe'])} (même poids partout) à {ui.num(rec['sharpe'])}."
        if eq.get("dominee_par"):
            bulle += (f" L'équipondérée est dominée : la recommandée rapporte plus ({ui.pct(rec['rendement'])} contre "
                      f"{ui.pct(eq['rendement'])}) avec moins de risque ({ui.pct(rec['volatilite'])} contre "
                      f"{ui.pct(eq['volatilite'])}).")
        tp = next(y for y in s["strategies"] if y["cle"] == "tp")
        if tp["possible"] and not tp.get("identique"):
            dv, dr = (rec["volatilite"] - tp["volatilite"]) * 100, (rec["rendement"] - tp["rendement"]) * 100
            bulle += (f" Face au moins risqué qui bat l'indice, la recommandée prend {ui.num(dv, 1, True)} pt de risque "
                      f"pour {ui.num(dr, 1, True)} pts de rendement.")
        md(ui.h3("Les stratégies comparées", "Choisissez la stratégie affichée", bulle))
        lignes, cl = [], {}
        for k, y in enumerate(s["strategies"]):
            if not y["possible"]:
                lignes.append([f'<span class="ov-cell"><b>{ui.e(y["nom"])}</b>{ui.pill("Impossible", "")}</span>', "", "–", "–", "–", "–"])
                continue
            etiquette = (ui.pill("Recommandée", "pos") if y["cle"] == "sharpe" else
                         ui.pill("Identique", "") if y.get("identique") else
                         ui.pill("Dominée", "neg") if y.get("dominee_par") else
                         ui.pill("Le moins risqué", "calm") if y["cle"] == "tp" else "")
            if y["cle"] == x["cle"]:
                cl[k] = "rec"
            yi = y.get("indice")
            lignes.append([f'<span class="ov-cell"><b>{ui.e(y["nom"])}</b>{etiquette}</span>', ui.wbar([y["poids"][a] for a in x["poids"]], [coul[a] for a in x["poids"]]),
                           ui.pct(y["rendement"]), ui.pct(y["volatilite"]), ui.num(y["sharpe"]),
                           ui.pct(yi["tracking_error"]) if yi else "–"])
        md(ui.table(["Stratégie", "Répartition", "Rendement", "Risque", "Sharpe", "Tracking error"], lignes,
                    num_cols={2, 3, 4, 5}, classes_lignes=cl))
        possibles = [y["cle"] for y in s["strategies"] if y["possible"]]
        if ss.get("w_strategie") not in possibles:
            ss.w_strategie = x["cle"]
        if eq.get("identique"):
            md(ui.note(f"Avec {n_act} actions et un plafond de {ss.plafond} %, les poids sont imposés "
                       f"({ui.pct(1 / n_act)} chacune) : relevez le plafond dans les Paramètres pour laisser le Solveur choisir."
                       if ss.plafond / 100 <= 1 / n_act + 1e-9 else
                       "Ici, les poids optimaux sont les mêmes que l'équipondéré.", "info"))
        # Le choix de la stratégie reste en bas de la carte (voir la règle CSS « pied de carte »)
        champ(st.segmented_control, "Stratégie affichée", "strategie", options=possibles,
              format_func=lambda k: COURT[k], selection_mode="single",
              label_visibility="collapsed")

    # Deuxième rangée : les deux graphiques côte à côte, même largeur et même hauteur
    g2, d2 = st.columns(2, gap="medium")
    with g2, st.container(key="card_rr"):
        md(ui.h3("Rendement en fonction du risque", f"Annualisés, sur {ss.annees} ans"))
        st.plotly_chart(fig_rr(s, H_RANGEE2), width="stretch", theme=None, config=ui.CONFIG)
        md(legende_rr(s))
    with d2, st.container(key="card_var"):
        md(ui.h3("Les mauvais jours (VaR)", "Rendements quotidiens",
                 "Chaque barre compte les jours où le portefeuille a varié de ce pourcentage. Les barres rouges sont les "
                 "5 % de pires jours : la VaR est la frontière entre elles et les autres (méthode du cours, n × 5 % "
                 "arrondi au-dessus)."))
        rp = x["valeur"].pct_change().dropna()
        var = x["var95"]
        st.plotly_chart(fig_var(rp.values, var, H_RANGEE2 - 36), width="stretch", theme=None, config=ui.CONFIG)
        pires = rp[rp < -var]
        jour = rp.idxmin()
        # Légende et chiffres clés dans un seul bloc, posé en bas de la carte
        md('<div class="ov-legend2"><span><i class="sq" style="background:#D2382C"></i>Les 5 % de pires jours</span>'
           '<span><i class="sq" style="background:#9DB4E8"></i>Les 95 % autres jours</span>'
           '<span><i class="dash" style="border-color:#0A2540"></i>Seuil de la VaR 95 %</span></div>' + ui.stats([("Jours sous la VaR", f"{len(pires)} sur {len(rp)}"),
                     ("Perte moyenne ces jours-là", ui.pct(pires.mean(), 2) if len(pires) else "–"),
                     (f"Pire jour, le {jour:%d/%m/%Y}", ui.pct(rp.min(), 2))]))

    # Pourquoi ces actions
    with st.container(key="card_why"):
        n = len(x["poids"])
        md(ui.h3(f"Pourquoi ces {n} actions", "", "Le Solveur donne plus de poids aux actions qui améliorent le rapport "
                 "rendement/risque de l'ensemble, et un poids nul à celles qui n'apportent rien."))
        st_ = s["stats"]
        cartes = ""
        for a, w in sorted(x["poids"].items(), key=lambda kv: -kv[1]):
            r = st_.loc[a]
            if w < 0.005:
                motif = "Poids nul : elle n'améliore pas le rapport rendement/risque du portefeuille."
            elif w >= s["plafond"] - 0.001 and x["cle"] != "equi":
                motif = f"Au plafond de {ss.plafond} % : l'une des actions qui améliorent le plus le rapport rendement/risque."
            elif x["cle"] == "equi":
                motif = "Même poids pour toutes les actions (stratégie témoin)."
            else:
                motif = "Complète le portefeuille : elle se combine bien avec les autres actions."
            cartes += (f'<div class="ov-whyc"><div style="display:flex;justify-content:space-between;align-items:center;gap:8px">'
                       f'<span class="ov-tk">{ui.e(code(a))}</span><b style="color:#0A2540">{ui.pct(w)}</b></div>'
                       f'<div style="font-weight:700;color:#0A2540;margin-top:10px">{ui.e(nom(a, infos))}</div>'
                       f'<div class="ov-mini">{ui.e(infos[a]["place"])} · {ui.e(infos[a]["devise"])}</div>'
                       f'<div style="margin-top:10px">{ui.kv([("Sharpe", ui.num(r["Sharpe"])), ("Rendement", ui.pct(r["Rendement annualisé"])), ("Risque", ui.pct(r["Volatilité"]))])}</div>'
                       f'<p class="ov-small" style="margin:10px 0 0">{ui.e(motif)}</p></div>')
        md(f'<div class="ov-why">{cartes}</div>')
        st.page_link(P_COMBI, label="Voir toutes les combinaisons testées")

    md(f'<div class="ov-foot">Simulation sur les cours passés ({s["d0"]:%d/%m/%Y} – {s["d1"]:%d/%m/%Y}), hors frais et '
       'impôts, avec une répartition supposée constante. Les performances passées ne préjugent pas des performances '
       'futures. Outil d\'aide à la décision, pas un conseil en investissement personnalisé.</div>')


# ---------------- Écran : Vos actions ----------------

def page_actions():
    entete("1. Vos actions", "Vos actions", "La fiche d'identité de chaque action sur la période : ce qu'elle a rapporté, "
           "à quel point elle a varié, et si le risque a été bien payé.")
    s = etat()
    if s is None:
        return besoin_analyse()
    infos, st_ = s["infos"], s["stats"].sort_values("Rang (Sharpe)")
    ind = s["indice"]
    rb = ind["serie"].pct_change().dropna() if ind else None
    nomi = INDICES[s["indice_cle"]]["nom"]
    with st.container(key="card_fiches"):
        md(ui.h3("Les actions saisies", f"Classées par ratio de Sharpe · bêta face au {nomi}",
                 f"En bleu : les actions du portefeuille étudié. Sharpe calculé avec un taux sans risque de "
                 f"{ui.num(ss.rf, 3)} % (€STR). VaR : perte journalière dépassée seulement 1 jour sur 20 (méthode du "
                 f"cours). Bêta : quand le {nomi} perd 1 %, ce que perd l'action en moyenne."))
        lignes, cl = [], {}
        for k, (sym, r) in enumerate(st_.iterrows()):
            a = infos[sym]
            if sym in s["cols"]:
                cl[k] = "rec"
            bt = calculs.beta(s["R"][sym], rb) if rb is not None else float("nan")
            lignes.append([a["nom"], code(sym), a["place"], a["devise"], ui.pct(r["Rendement annualisé"]),
                           ui.pct(r["Volatilité"]), ui.num(r["Sharpe"]), ui.num(bt), ui.pct(-r["VaR 95 % à 1 jour"], 2),
                           int(r["Rang (Sharpe)"])])
        md(ui.table(["Action", "Code", "Place", "Devise", "Rendement / an", "Volatilité", "Sharpe", "Bêta",
                     "VaR 95 %", "Rang"], lignes, num_cols={4, 5, 6, 7, 8, 9}, classes_lignes=cl, gras_premiere=True))
    with st.container(key="card_corr"):
        md(ui.h3("Quelles actions bougent ensemble ?", "Matrice de corrélation des rendements quotidiens",
                 "Proche de 1 : elles montent et baissent ensemble. Proche de 0 : chacune suit sa route. Négatif : quand "
                 "l'une baisse, l'autre a tendance à monter. Au-dessus de 0,7, elles diversifient peu."))
        Cm = s["R"].corr()
        noms = [infos[c]["nom"] for c in Cm.columns]
        fig = go.Figure(go.Heatmap(z=Cm.values, x=noms, y=noms, zmin=-1, zmax=1,
                                   colorscale=[[0, "#0E8C7E"], [0.5, "#FFFFFF"], [1, "#2155E6"]],
                                   text=np.vectorize(lambda v: ui.num(v))(Cm.values), texttemplate="%{text}",
                                   textfont=dict(color=ui.C["navy"]), xgap=2, ygap=2,
                                   hovertemplate="%{y} / %{x} : %{text}<extra></extra>", showscale=False))
        ui.style_clair(fig, 110 + 46 * len(noms))
        fig.update_yaxes(autorange="reversed", showgrid=False)
        st.plotly_chart(fig, width="stretch", theme=None, config=ui.CONFIG)
        hautes = [(noms[i], noms[j], Cm.values[i, j]) for i in range(len(noms)) for j in range(i + 1, len(noms))
                  if Cm.values[i, j] > 0.7]
        if hautes:
            md(ui.note("Corrélation supérieure à 0,7 : " + " ; ".join(f"{a} et {b_} ({ui.num(v)})" for a, b_, v in hautes)
                       + ". Ces actions évoluent presque pareil et diversifient peu.", "warn"))


# ---------------- Écran : Combinaisons ----------------

def page_combinaisons():
    entete("2. Combinaisons", "Combinaisons", "Orivest teste toutes les combinaisons d'au moins deux de vos actions "
           "et regarde si un portefeuille plus petit fait aussi bien.")
    s = etat()
    if s is None:
        return besoin_analyse()
    co, infos, n = s["combi"], s["infos"], len(s["R"].columns)
    sug = co["suggestion"]
    noms_sug = ", ".join(nom(a, infos) for a in sug["Actions"])
    if co["moins_d_actions"]:
        md(ui.note(f"Vous avez proposé {n} actions, mais {sug['Taille']} suffisent ({noms_sug}) : leur meilleur Sharpe "
                   f"({ui.num(sug['Sharpe'])}) est à moins de {ui.num(co['tolerance'])} du meilleur possible "
                   f"({ui.num(co['meilleures']['Sharpe'].max())}).", "info"))
    else:
        md(ui.note("Toutes vos actions sont utiles : aucun portefeuille plus petit n'atteint le même rapport "
                   "rendement/risque.", "ok"))
    with st.container(key="card_tailles"):
        md(ui.h3("La meilleure combinaison pour chaque taille", f"{len(co['toutes'])} combinaisons testées",
                 f"Plafond : {ss.plafond} % par action, relevé à 100 % ÷ taille pour les petites combinaisons. Ajouter une "
                 "action ne dégrade jamais le meilleur portefeuille (le Solveur peut lui donner un poids nul) : « moins "
                 "d'actions suffisent » veut dire que les autres n'apportent rien. La dernière colonne montre le risque le "
                 "plus bas que chaque taille permet."))
        lignes, cl = [], {}
        for k, r in co["meilleures"].iterrows():
            if r["Taille"] == sug["Taille"]:
                cl[k] = "rec"
            lignes.append([f"{int(r['Taille'])} actions", ", ".join(nom(a, infos) for a in r["Actions"]),
                           ui.num(r["Sharpe"]), ui.pct(r["Rendement"]), ui.pct(r["Volatilité"]),
                           ui.pct(r["Risque minimal (meilleur de la taille)"])])
        md(ui.table(["Taille", "Meilleure combinaison", "Meilleur Sharpe", "Rendement", "Volatilité",
                     "Risque minimal possible"], lignes, num_cols={2, 3, 4, 5}, classes_lignes=cl, gras_premiere=True))
    with st.container(key="card_choixens"):
        md(ui.h3("Quel portefeuille étudier ?"))
        options = {}
        if co["moins_d_actions"]:
            options["suggestion"] = f"Notre suggestion : {sug['Taille']} actions ({noms_sug})"
        options["vos"] = f"Vos {n} actions"
        actuel = s["choix"] if s["choix"] in options else list(options)[0]
        choix = st.radio("Portefeuille", list(options), format_func=options.get, index=list(options).index(actuel),
                         label_visibility="collapsed")
        if choix != ss.get("ensemble"):
            ss.ensemble = choix
            if choix != actuel:
                st.rerun()
    with st.expander(f"Toutes les combinaisons ({len(co['toutes'])})"):
        t = co["toutes"].head(200)
        md(ui.table(["Taille", "Actions", "Sharpe", "Rendement", "Volatilité", "Risque minimal"],
                    [[int(r["Taille"]), ", ".join(nom(a, infos) for a in r["Actions"]), ui.num(r["Sharpe"]),
                      ui.pct(r["Rendement"]), ui.pct(r["Volatilité"]), ui.pct(r["Risque minimal"])]
                     for _, r in t.iterrows()], num_cols={0, 2, 3, 4, 5}))


# ---------------- Écran : Optimisation ----------------

def page_optimisation():
    entete("3. Optimisation", "Optimisation", "Le Solveur calcule les poids de chaque stratégie : total 100 %, aucun poids "
           f"négatif, au plus {ss.plafond} % par action.")
    s = etat()
    if s is None:
        return besoin_analyse()
    infos, m = s["infos"], s["b"]["montant"]
    cols = list(s["Rf"].columns)
    with st.container(key="card_poids"):
        md(ui.h3("Les poids calculés par le Solveur", "Une colonne par stratégie",
                 " ".join(f"{y['nom']} : {y['regle']}." for y in s["strategies"])))
        strats = [y for y in s["strategies"] if y["possible"]]
        lignes = [[nom(a, infos)] + [ui.pct(y["poids"][a]) for y in strats] for a in cols]
        lignes.append(["Rendement annualisé"] + [ui.pct(y["rendement"]) for y in strats])
        lignes.append(["Volatilité"] + [ui.pct(y["volatilite"]) for y in strats])
        lignes.append(["Ratio de Sharpe"] + [ui.num(y["sharpe"]) for y in strats])
        lignes.append(["VaR 95 % à 1 jour"] + [ui.eur(y["var_euros"]) for y in strats])
        md(ui.table(["Action"] + [y["nom"] for y in strats], lignes, num_cols=set(range(1, len(strats) + 1)),
                    gras_premiere=True))
        for y in s["strategies"]:
            rem = (y.get("raison") if not y["possible"] else "mêmes poids que la recommandée" if y.get("identique")
                   else f"dominée par « {y['dominee_par']} »" if y.get("dominee_par") else "")
            if rem:
                md(f'<p class="ov-small" style="margin:6px 0 0"><b>{ui.e(y["nom"])}</b> : {ui.e(rem)}</p>')
    with st.container(key="card_front"):
        rec = s["strategies"][0]
        md(ui.h3("Frontière efficiente", "Le risque le plus bas possible pour chaque niveau de rendement",
                 "À gauche de la courbe : impossible avec ces actions. À droite : des portefeuilles mal réglés, qui "
                 "pourraient rapporter plus pour le même risque. La recommandée "
                 f"({ui.pct(rec['rendement'])} pour {ui.pct(rec['volatilite'])} de risque) est le point où la droite partant "
                 "du taux sans risque touche la courbe : là où le Sharpe est le plus élevé."))
        st.plotly_chart(fig_rr(s, 470), width="stretch", theme=None, config=ui.CONFIG)
        md(legende_rr(s))


# ---------------- Écran : Face à l'indice ----------------

def page_indice():
    s = etat()
    nomi = INDICES[s["indice_cle"]]["nom"] if s else "l'indice"
    entete("4. Face à l'indice", f"Face au {nomi}" if s else "Face à l'indice",
           "Le portefeuille bat-il l'indice de son marché, et sans prendre trop de risque ?")
    if s is None:
        return besoin_analyse()
    x, cle = s["choisie"], s["indice_cle"]
    info = INDICES[cle]
    md(ui.note(s["raison_indice"], "info"))
    if s["remplacement"]:
        md(ui.note(s["remplacement"], "warn"))
    fi = x.get("indice")
    if not fi:
        md(ui.note("Indice indisponible sur Yahoo Finance pour le moment.", "neg"))
        return
    with st.container(key="card_verdict"):
        md(ui.h3("Le verdict", f"Stratégie : {x['nom']}",
                 f"Indice suivi avec : {info['support']} (code Yahoo {s['indice']['code']}), converti en euros. "
                 "« Comparable » : volatilité au plus 10 % au-dessus de celle de l'indice."))
        bat = x["rendement"] > fi["rendement_indice"]
        ok_vol = x["volatilite"] <= fi["volatilite_indice"] * 1.1
        lignes = [
            ["1. Battre l'indice", "Rendement annualisé", ui.pct(x["rendement"]), ui.pct(fi["rendement_indice"]),
             ui.pill("Battu", "pos") if bat else ui.pill("Non battu", "neg")],
            ["2. Sans trop de risque", "Volatilité", ui.pct(x["volatilite"]), ui.pct(fi["volatilite_indice"]),
             ui.pill("Comparable", "pos") if ok_vol else ui.pill("Plus risqué", "neg")],
            ["", "Ratio de Sharpe", ui.num(x["sharpe"]), ui.num(fi["sharpe_indice"]),
             ui.pill("Mieux payé", "pos") if x["sharpe"] > fi["sharpe_indice"] else ui.pill("Moins bien payé", "neg")],
        ]
        md(ui.table(["Niveau", "Indicateur", "Portefeuille", info["nom"], "Verdict"], lignes, num_cols={2, 3},
                    gras_premiere=True))
    with st.container(key="card_b100"):
        md(ui.h3("Évolution de 100 € investis", "Base 100"))
        b100 = fi["base100"]
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=b100.index, y=b100["p"], line=dict(color=ui.C["accent"], width=2.4),
                                 hovertemplate="%{x|%d/%m/%Y} · Portefeuille : %{y:.1f}<extra></extra>"))
        fig.add_trace(go.Scatter(x=b100.index, y=b100["i"], line=dict(color=ui.C["indice"], width=1.8, dash="dash"),
                                 hovertemplate="%{x|%d/%m/%Y} · " + info["nom"] + " : %{y:.1f}<extra></extra>"))
        ui.style_clair(fig, 330)
        tv, tt = ui.ticks_mois(b100.index)
        fig.update_xaxes(tickvals=tv, ticktext=tt)
        st.plotly_chart(fig, width="stretch", theme=None, config=ui.CONFIG)
        m = s["b"]["montant"]
        md(f'<div class="ov-legend2"><span><i class="ln" style="background:{ui.C["accent"]}"></i>Portefeuille</span>'
           f'<span><i class="dash"></i>{ui.e(info["nom"])}</span></div>'
           f'<p class="ov-small" style="margin-top:8px">{ui.eur(m)} investis seraient devenus '
           f'{ui.eur(m * (1 + fi["perf_portefeuille"]))}, contre {ui.eur(m * (1 + fi["perf_indice"]))} dans l\'indice.</p>')
    md(ui.kpis([
        {"k": "Tracking error", "v": ui.pct(fi["tracking_error"]), "etat": "info",
         "x": "À quel point le portefeuille s'écarte de l'indice."},
        {"k": "Surperformance", "v": ui.pct(fi["surperformance"], signe=True),
         "etat": "bon" if fi["surperformance"] > 0 else "alerte", "x": "Par an, en moyenne."},
        {"k": "Ratio d'information", "v": ui.num(fi["ratio_information"]),
         "etat": "bon" if fi["ratio_information"] >= 0.5 else "moyen" if fi["ratio_information"] >= 0 else "alerte",
         "x": "S'écarter de l'indice a-t-il payé ? Bon au-dessus de 0,5."},
        {"k": "Bêta", "v": ui.num(fi["beta"]), "etat": "info", "x": "Quand l'indice perd 1 %, ce que perd le portefeuille."},
    ]))
    with st.container(key="card_autres"):
        md(ui.h3("Et face aux autres indices ?", "Pour information",
                 "La référence reste l'indice qui correspond aux marchés du portefeuille ; les autres sont donnés pour information."))
        lignes, cl = [], {}
        for k, (ck, d) in enumerate(s["b"]["indices"].items()):
            if not d:
                lignes.append([INDICES[ck]["nom"], "indisponible", "–", "–", ""])
                continue
            c = calculs.face_a_l_indice(x["valeur"], d["serie"], s["rf"])
            if ck == cle:
                cl[k] = "rec"
            lignes.append([INDICES[ck]["nom"] + (" (référence)" if ck == cle else ""), ui.pct(c["rendement_indice"]),
                           ui.pct(c["volatilite_indice"]), ui.num(c["sharpe_indice"]),
                           ui.pill("Battu", "pos") if x["rendement"] > c["rendement_indice"] else ui.pill("Non battu", "neg")])
        md(ui.table(["Indice", "Rendement / an", "Volatilité", "Sharpe", "Portefeuille"], lignes, num_cols={1, 2, 3},
                    classes_lignes=cl, gras_premiere=True))


# ---------------- Écran : Mes portefeuilles ----------------

def page_portefeuilles():
    if ss.pop("aller_synthese", False):  # bouton « Ouvrir » : on montre le portefeuille rouvert dans la Synthèse
        st.switch_page(P_SYNTHESE)
    entete("5. Mes portefeuilles", "Mes portefeuilles",
           f"Enregistrez jusqu'à {NB_PORTEFEUILLES} portefeuilles après le choix des actions et l'optimisation, "
           "comparez-les, puis téléchargez le classeur Excel complet de chacun.")
    s = etat()
    lst = ss.portefeuilles
    with st.container(key="card_enr"):
        md(ui.h3("Enregistrer le portefeuille affiché", f"{len(lst)}/{NB_PORTEFEUILLES} enregistrés"))
        if s is None:
            md('<p class="ov-small">Faites d\'abord une analyse dans l\'écran Saisie.</p>')
        else:
            x = s["choisie"]
            md(f'<p class="ov-small">{ui.e(", ".join(nom(c, s["infos"]) for c in s["cols"]))} · stratégie « '
               f'{ui.e(x["nom"])} » · plafond {ss.plafond} % · {ui.eur(s["b"]["montant"])}</p>')
            c1, c2 = st.columns([2.2, 1], vertical_alignment="bottom")
            with c1:
                nom_ptf = st.text_input("Nom du portefeuille", value=f"Portefeuille {len(lst) + 1}", key="nom_ptf")
            with c2:
                if st.button("Enregistrer", type="primary", key="enr_page", width="stretch",
                             disabled=len(lst) >= NB_PORTEFEUILLES):
                    ok, msg = enregistrer(s, nom_ptf)
                    st.toast(msg)
                    if ok:
                        st.rerun()
    if not lst:
        md(ui.note("Aucun portefeuille enregistré pour l'instant. Après une analyse, cliquez sur « Enregistrer ce "
                   "portefeuille » dans la Synthèse ou ici.", "info"))
        return
    with st.container(key="card_compare"):
        meilleur = max(range(len(lst)), key=lambda i: lst[i]["resume"]["sharpe"])
        md(ui.h3("Comparaison des portefeuilles", "Stratégie retenue de chacun",
                 f"En bleu : le meilleur rapport rendement/risque parmi vos portefeuilles (« {lst[meilleur]['nom']} »)."))
        lignes = []
        for p in lst:
            r = p["resume"]
            lignes.append([p["nom"], ", ".join(a["symbole"].split(".")[0] for a in p["actions"]), p["strategie_nom"],
                           ui.pct(r["rendement"]), ui.pct(r["volatilite"]), ui.num(r["sharpe"]), ui.eur(r["var_euros"]),
                           p["indice_nom"], ui.pill("Battu", "pos") if r["battu"] else ui.pill("Non battu", "neg")])
        md(ui.table(["Portefeuille", "Actions", "Stratégie", "Rendement", "Volatilité", "Sharpe", "VaR 95 %", "Indice", ""],
                    lignes, num_cols={3, 4, 5, 6}, classes_lignes={meilleur: "rec"}, gras_premiere=True))
    with st.container(key="card_nuage"):
        md(ui.h3("Vos portefeuilles sur le même graphique", "Rendement et risque annualisés"))
        fig = go.Figure()
        for i, p in enumerate(lst):
            r = p["resume"]
            fig.add_trace(go.Scatter(x=[r["volatilite"]], y=[r["rendement"]], mode="markers+text", text=[p["nom"]],
                                     textposition=["top center", "bottom center", "middle right", "middle left", "top right"][i % 5], textfont=dict(size=11, color=ui.C["navy"]),
                                     marker=dict(size=14, symbol="diamond", color=ui.SERIES[i % len(ui.SERIES)],
                                                 line=dict(color="#FFFFFF", width=1.5)),
                                     hovertemplate=ui.e(p["nom"]) + "<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
        vus = set()
        for p in lst:
            if p["indice_nom"] not in vus:
                vus.add(p["indice_nom"])
                r = p["resume"]
                fig.add_trace(go.Scatter(x=[r["vol_indice"]], y=[r["rend_indice"]], mode="markers+text", text=[p["indice_nom"]],
                                         textposition="bottom center", textfont=dict(size=11, color=ui.C["gris"]),
                                         marker=dict(size=10, symbol="square", color=ui.C["indice"]),
                                         hovertemplate=p["indice_nom"] + "<br>Risque %{x:.1%} · Rendement %{y:.1%}<extra></extra>"))
        ui.style_clair(fig, 380)
        xs = [p["resume"]["volatilite"] for p in lst] + [p["resume"]["vol_indice"] for p in lst]
        ys = [p["resume"]["rendement"] for p in lst] + [p["resume"]["rend_indice"] for p in lst]
        fig.update_xaxes(tickformat=".0%", range=[0, max(xs) * 1.25], title=dict(text="Risque (volatilité annualisée)", font=dict(size=12)))
        fig.update_yaxes(tickformat=".0%", range=[min(0, min(ys)) - 0.03, max(ys) * 1.25 + 0.02],
                         title=dict(text="Rendement annualisé", font=dict(size=12)))
        st.plotly_chart(fig, width="stretch", theme=None, config=ui.CONFIG)
    with st.container(key="card_excel"):
        md(ui.h3("Vos portefeuilles", "Ouvrir, télécharger l'Excel ou supprimer",
                 "Ouvrir : revoir le portefeuille dans la Synthèse et tous les écrans. Le classeur Excel suit les étapes dans "
                 "l'ordre : Saisie, Paramètres, Cours, Rendements, Statistiques, Matrices, Combinaisons, Solveur, "
                 "Stratégies, Frontière, Face à l'indice, Synthèse et Méthode."))
        for i, p in enumerate(list(lst)):
            c1, c0, c2, c3 = st.columns([3, 0.8, 1.3, 0.8], vertical_alignment="center")
            with c1:
                md(f'<div class="ov-lg" style="padding:4px 0"><span class="nm"><i style="background:'
                   f'{ui.SERIES[i % len(ui.SERIES)]}"></i><span><b>{ui.e(p["nom"])}</b> · '
                   f'<span class="ov-mini">{ui.e(p["strategie_nom"])} · enregistré le {ui.e(p["enregistre_le"])}</span>'
                   f'</span></span></div>')
            with c0:
                st.button("Ouvrir", key=f"open_{i}_{p['nom']}", width="stretch", on_click=ouvrir, args=(i,), disabled="etat" not in p and etat_depuis(p) is None,
                          help="Revoir ce portefeuille dans la Synthèse et tous les autres écrans.")
            with c2:
                fichier = "Orivest_" + "".join(ch if ch.isalnum() else "_" for ch in p["nom"]).strip("_") + ".xlsx"
                st.download_button("Télécharger l'Excel", data=p["excel"], file_name=fichier, key=f"dl_{i}_{p['nom']}",
                                   mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", width="stretch")
            with c3:
                if st.button("Supprimer", key=f"del_{i}_{p['nom']}", width="stretch"):
                    lst.pop(i)
                    st.rerun()
        md('<p class="ov-small" style="margin-top:6px">Les portefeuilles sont perdus à la fermeture de l\'application : '
           'téléchargez leurs classeurs avant.</p>')


# ---------------- Écran : Actualités ----------------

def page_actualites():
    entete("Actualités", "Actualités", "Les dernières nouvelles des actions du portefeuille, d'après Yahoo Finance.")
    s = etat()
    if s is None:
        return besoin_analyse()
    for i, sym in enumerate(s["cols"]):
        with st.container(key=f"card_news{i}"):
            md(ui.h3(nom(sym, s["infos"]), code(sym)))
            art = _actualites(sym)
            if not art:
                md('<p class="ov-small">Aucune actualité disponible pour le moment.</p>')
                continue
            md("".join(f'<div class="ov-lg" style="border-bottom:1px solid #E4E9F1;padding:9px 0">'
                       f'<a href="{ui.e(a["lien"])}" target="_blank" rel="noopener" style="color:#0A2540;font-weight:600;'
                       f'text-decoration:none">{ui.e(a["titre"])}</a><span class="ov-mini">{ui.e(a["source"])} · '
                       f'{ui.e(a["date"])}</span></div>' for a in art))


# ---------------- Écran : Méthode ----------------

def page_methode():
    entete("Méthode", "Méthode et limites", "Les formules utilisées, expliquées simplement.")
    b = ss.get("brut")
    periode = f"du {b['debut']:%d/%m/%Y} au {b['fin']:%d/%m/%Y}" if b else f"sur {ss.annees} ans"
    with st.container(key="card_formules"):
        md(ui.h3("Les formules"))
        md(ui.table(["Indicateur", "Calcul", "Ce qu'il dit"], [
            ["Rendement quotidien", "Cours du jour ÷ cours de la veille − 1", "La variation d'un jour"],
            ["Rendement annualisé", "Moyenne des rendements quotidiens × 252", "Ce que l'action rapporte par an"],
            ["Volatilité", "Écart-type des rendements quotidiens × √252", "À quel point elle varie"],
            ["Ratio de Sharpe", "(Rendement − taux sans risque) ÷ volatilité", "Le gain obtenu par point de risque"],
            ["Risque du portefeuille", "√(w' Σ w), Σ = matrice de covariance × 252", "Tient compte des corrélations"],
            ["VaR 95 % à 1 jour", "Rendements triés ; rang = n × 5 % arrondi au supérieur", "19 jours sur 20, la perte ne dépasse pas ce niveau"],
            ["Bêta", "Pente des rendements du portefeuille sur ceux de l'indice", "Sensibilité aux mouvements de l'indice"],
            ["Tracking error", "Écart-type de (portefeuille − indice) × √252", "À quel point on s'écarte de l'indice"],
            ["Ratio d'information", "Surperformance ÷ tracking error", "Si s'écarter de l'indice a payé"],
        ], gras_premiere=True))
    with st.container(key="card_params"):
        md(ui.h3("Les paramètres"))
        md(ui.table(["Paramètre", "Valeur"], [
            ["Source des données", SOURCE.nom], ["Période", periode],
            ["Cours", "Clôtures ajustées des dividendes et des divisions, converties en euros"],
            ["Taux sans risque", f"{ui.num(ss.rf, 3)} % (€STR, BCE, {TAUX_DATE})"],
            ["Plafond par action", f"{ss.plafond} % (jamais sous 100 % ÷ nombre d'actions)"],
            ["Seuil de suggestion", f"{ui.num(ss.tol)} point de Sharpe (fixe) : on propose moins d'actions si le "
             "meilleur Sharpe avec moins d'actions est à moins de 0,02 du meilleur possible"],
            ["Optimisation", "scipy.optimize, méthode SLSQP (l'équivalent du Solveur GRG non linéaire d'Excel)"],
        ], gras_premiere=True))
    with st.container(key="card_limites"):
        md(ui.h3("Les limites"))
        md('<ul class="ov-small" style="margin:0;padding-left:18px">'
           '<li><b>Le passé ne garantit pas l\'avenir</b> : tout est mesuré sur l\'historique récent.</li>'
           '<li><b>Biais rétrospectif</b> : les poids sont choisis et testés sur la même période, ce qui flatte les résultats.</li>'
           '<li><b>MSCI World</b> : être coté dans un pays développé ne veut pas dire faire partie de l\'indice.</li>'
           '<li><b>Yahoo Finance</b> n\'est pas une source officielle : gratuite et très utilisée, mais sans garantie de service.</li>'
           '<li><b>La VaR n\'est pas la perte maximale</b> : elle dit où commencent les 5 % pires jours, pas jusqu\'où ils vont.</li></ul>')


# ---------------- Navigation (barre latérale de l'Orivest d'origine) ----------------

P_SAISIE = st.Page(page_saisie, title="Saisie", url_path="saisie", default=True)
P_SYNTHESE = st.Page(page_synthese, title="Synthèse", url_path="synthese")
P_ACTIONS = st.Page(page_actions, title="1. Vos actions", url_path="actions")
P_COMBI = st.Page(page_combinaisons, title="2. Combinaisons", url_path="combinaisons")
P_OPTI = st.Page(page_optimisation, title="3. Optimisation", url_path="optimisation")
P_INDICE = st.Page(page_indice, title="4. Face à l'indice", url_path="indice")
P_PTF = st.Page(page_portefeuilles, title="5. Mes portefeuilles", url_path="portefeuilles")
P_NEWS = st.Page(page_actualites, title="Actualités", url_path="actualites")
P_METHODE = st.Page(page_methode, title="Méthode", url_path="methode")
PAGES = [P_SAISIE, P_SYNTHESE, P_ACTIONS, P_COMBI, P_OPTI, P_INDICE, P_PTF, P_NEWS, P_METHODE]

courant = st.navigation(PAGES, position="hidden")

with st.sidebar:
    md(f'<div class="ov-brand">{ui.LOGO}<div><div class="wm">ORIVEST</div><small>PRIVATE WEALTH</small></div></div>'
       '<div class="ov-navlbl">Parcours du client</div><div style="height:10px"></div>')
    for i, p in enumerate(PAGES):
        with st.container(key="nav_actif" if p.title == courant.title else f"nav_{i}"):
            st.page_link(p, label=p.title)
    md('<div style="height:14px"></div>')
    with st.expander("Paramètres"):
        st.number_input("Taux sans risque, €STR (%)", min_value=0.0, max_value=10.0, step=0.01, format="%.3f", key="rf")
        st.slider("Plafond par action (%)", min_value=10, max_value=100, step=5, key="plafond")
        st.selectbox("Période (années)", [2, 3, 4, 5], key="annees", help="Relancez l'analyse après un changement de période.")
    with st.container(key="side_bas"):
        md('<div class="ov-side"><div class="l">Objectif du client</div><div class="v">Le moins de risque pour un '
           'rendement élevé</div></div>')

courant.run()