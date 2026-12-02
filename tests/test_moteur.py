import time, sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
from orivest import donnees, calculs, isin
from orivest.marches import choisir_indice

src = donnees.SourceDemo(os.path.join(os.path.dirname(__file__), "demo_prix.json"))
deb, fin = date(2023, 11, 1), date(2026, 10, 30)
rf = 0.02442

# Contrôles ISIN
assert isin.format_valide("FR0000120271") and isin.format_valide("US0378331005") and isin.format_valide("NL0000235190")
assert not isin.format_valide("FR0000120272")
saisie = "FR0010208488\nFR0000120628, FR0000121972 FR0000121667\nFR0000120272\nFR0010208488\nUS0378331005"
lignes, acc, cours = donnees.controler(saisie, src, deb, fin, 3)
for l in lignes: print(l)
assert [a["symbole"] for a in acc] == ["ENGI.PA", "CS.PA", "SU.PA", "EL.PA"]

prix = calculs.aligner(cours); R = calculs.rendements(prix)
st = calculs.stats_actions(R, rf); print(st.round(4))
assert abs(st.loc["ENGI.PA", "Rendement annualisé"] - 0.230) < 0.001 and abs(st.loc["ENGI.PA", "Sharpe"] - 1.11) < 0.005

# VaR méthode du cours sur SU : 3,12 %
print("VaR SU", calculs.var_cours(R["SU.PA"]))
assert abs(calculs.var_cours(R["SU.PA"]) - 0.0312) < 0.0002

t = time.time(); co = calculs.combinaisons(R, rf, 0.40); print("combis", round(time.time() - t, 2), "s")
print(co["meilleures"][["Actions", "Taille", "Sharpe", "Rendement", "Volatilité", "Risque minimal (meilleur de la taille)"]])
print("suggestion", co["suggestion"]["Actions"], "inutiles", co["inutiles"])

ind = donnees.charger_indices(src, deb, fin); print({k: (v["code"] if v else None) for k, v in ind.items()})
cle, raison = choisir_indice([a["pays"] for a in acc]); print(cle, raison)
strat, ri = calculs.strategies(prix, rf, 0.40, ind[cle]["serie"], 100000)
print("rendement indice", ri)
for s in strat:
    if s["possible"]:
        print(s["nom"], {k: round(v, 3) for k, v in s["poids"].items()}, round(s["rendement"], 4), round(s["volatilite"], 4),
              round(s["sharpe"], 3), round(s["var95"], 4), round(s["var_euros"]), "dominée:", s["dominee_par"],
              "TE", round(s["indice"]["tracking_error"], 4), "beta", round(s["indice"]["beta"], 3), "battu", s["indice"]["battu"])
    else:
        print(s["nom"], "impossible", s["raison"])
fr = calculs.frontiere(R.mean().values * 252, R.cov().values * 252, 0.40); print(fr.iloc[[0, -1]])

# Les 10 actions : temps de calcul des combinaisons
all_isin = " ".join(donnees.SourceDemo.ACTIONS)
_, acc10, cours10 = donnees.controler(all_isin, src, deb, fin, 3)
R10 = calculs.rendements(calculs.aligner(cours10))
t = time.time(); co10 = calculs.combinaisons(R10, rf, 0.40); print("10 actions :", len(co10["toutes"]), "combinaisons en", round(time.time() - t, 1), "s")
print(co10["meilleures"][["Actions", "Taille", "Sharpe"]])
print("suggestion 10:", co10["suggestion"]["Actions"])
