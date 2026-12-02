"""Construit le classeur sur les données de démonstration, le recalcule avec LibreOffice et compare à l'application.

Deux cas : la suggestion de l'application, et une sélection d'actions non contiguës (Engie + EssilorLuxottica),
pour vérifier que les formules vont chercher les bonnes colonnes.
"""
import glob
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date

import numpy as np
import openpyxl

from orivest import calculs, donnees, excel
from orivest.marches import nom_pays

SCRATCH = "/tmp/claude-0/-home-claude/3b08088d-6994-58a3-9a91-1d4a818a885f/scratchpad"
src = donnees.SourceDemo(os.path.join(os.path.dirname(__file__), "demo_prix.json"))
deb, fin = date(2023, 10, 30), date(2026, 10, 30)
saisie = "FR0010208488 FR0000120628 FR0000121972 FR0000121667 XX0000000000 FR0010208488"
lignes, acc, cours = donnees.controler(saisie, src, deb, fin, 3)
ind = donnees.charger_indices(src, deb, fin)
rf, plafond = 0.02442, 0.4
prix = calculs.aligner(cours)
R = calculs.rendements(prix)
co = calculs.combinaisons(R, rf, plafond)
infos = {a["symbole"]: a for a in acc}
toutes = list(R.columns)
prix_x = calculs.aligner({**{c: cours[c] for c in toutes}, "INDICE": ind["CAC40"]["serie"]})
combis = [{"Taille": int(r["Taille"]), "Actions": tuple(r["Actions"]), "Sharpe": float(r["Sharpe"]),
           "Rendement": float(r["Rendement"]), "Volatilité": float(r["Volatilité"]),
           "Risque minimal": float(r["Risque minimal"]), "Poids": dict(r["Poids"])} for _, r in co["toutes"].iterrows()]
rc = glob.glob("/root/.claude/skills/synced/*/xlsx/scripts/recalc.py")[0]


def cas(nom, cols, choix):
    strat, _ = calculs.strategies(prix[cols], rf, plafond, ind["CAC40"]["serie"], 100000)
    x = strat[0]
    Rf = R[cols]
    mu, S = (Rf.mean() * 252).values, (Rf.cov() * 252).values
    pe = max(plafond, 1 / len(cols))
    p = {"nom": nom, "enregistre_le": "02/12/2026", "saisie": lignes,
         "toutes": [{**infos[c], "pays_nom": nom_pays(infos[c]["pays"])} for c in toutes], "selection": cols,
         "choix": choix, "prix": prix_x, "rf": rf, "taux_date": "18/11/2026", "plafond": pe, "plafond_saisi": plafond,
         "tolerance": co["tolerance"], "montant": 100000, "perte": 1500, "horizon": 5, "annees": 3,
         "indice_nom": "CAC 40", "indice_code": ind["CAC40"]["code"], "indice_raison": "test", "indice_remplacement": None,
         "strategie_nom": x["nom"], "strategie_cle": x["cle"], "poids": x["poids"],
         "strategies": [{k: v for k, v in s.items() if k not in ("valeur", "indice")} for s in strat],
         "combis_toutes": combis, "taille_suggeree": int(co["suggestion"]["Taille"]),
         "frontiere": calculs.frontiere(mu, S, pe, 30).to_dict("records")}
    out = f"{SCRATCH}/test_orivest_{choix}.xlsx"
    open(out, "wb").write(excel.classeur(p))
    print(nom, subprocess.run([sys.executable, rc, out, "120"], capture_output=True, text=True).stdout.strip()[-300:])
    wb = openpyxl.load_workbook(out, data_only=True)
    print("  onglets :", wb.sheetnames)
    o, f, sy, st, cb, sa = (wb["8. Solveur"], wb["11. Face à l'indice"], wb["12. Synthèse"], wb["5. Statistiques"],
                            wb["7. Combinaisons"], wb["1. Saisie"])
    app = (x["rendement"], x["volatilite"], x["sharpe"])
    xl = (o["B9"].value, o["B10"].value, o["B11"].value)
    print("  rend/vol/sharpe Excel", [round(v, 4) for v in xl], "app", [round(v, 4) for v in app])
    assert np.allclose(xl, app, atol=2e-3), "écart Excel / application"
    print("  TE", round(f["I8"].value, 4), "app", round(x["indice"]["tracking_error"], 4),
          "| VaR €", round(f["I13"].value), "app", round(x["var_euros"]))
    print("  taille suggérée Excel", [r[1].value for r in cb.iter_rows(min_row=6, max_row=12) if r[0].value == "Taille suggérée"],
          "app", co["suggestion"]["Taille"])
    print("  ISIN saisis / acceptés", [sa.cell(i, 2).value for i in range(1, 40) if sa.cell(i, 1).value in ("ISIN saisis", "ISIN acceptés")])
    print("  Sortino ENGI", round(st["C13"].value, 2), "Jensen ENGI", round(st["C10"].value, 4))
    return out


cas("Suggestion", list(co["suggestion"]["Actions"]), "suggestion")
cas("Engie + EssilorLuxottica", [toutes[0], toutes[3]], "vos")