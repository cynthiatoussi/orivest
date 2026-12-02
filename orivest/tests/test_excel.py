import os, sys, subprocess, json, glob
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from datetime import date
from orivest import donnees, calculs, excel
from orivest.marches import choisir_indice, INDICES
src = donnees.SourceDemo(os.path.join(os.path.dirname(__file__), "demo_prix.json"))
deb, fin = date(2023, 10, 30), date(2026, 10, 30)
_, acc, cours = donnees.controler("FR0010208488 FR0000120628 FR0000121972 FR0000121667", src, deb, fin, 3)
ind = donnees.charger_indices(src, deb, fin)
prix = calculs.aligner(cours); R = calculs.rendements(prix)
co = calculs.combinaisons(R, 0.02442, 0.4)
strat, _ = calculs.strategies(prix, 0.02442, 0.4, ind["CAC40"]["serie"], 100000)
x = strat[0]
prix_x = calculs.aligner({**{a["symbole"]: cours[a["symbole"]] for a in acc}, "INDICE": ind["CAC40"]["serie"]})
p = {"nom": "Portefeuille test", "enregistre_le": "02/12/2026", "actions": acc, "prix": prix_x, "rf": 0.02442,
     "taux_date": "18/11/2026", "plafond": 0.4, "montant": 100000, "perte": 1500, "indice_nom": "CAC 40",
     "indice_code": ind["CAC40"]["code"], "indice_raison": "test", "strategie_nom": x["nom"], "strategie_cle": x["cle"],
     "poids": x["poids"], "strategies": [{k: v for k, v in s.items() if k not in ("valeur", "indice")} for s in strat],
     "combinaisons": [{"Taille": int(r["Taille"]), "Actions": ", ".join(r["Actions"]), "Sharpe": float(r["Sharpe"]),
                       "Rendement": float(r["Rendement"]), "Volatilité": float(r["Volatilité"]),
                       "Risque minimal": float(r["Risque minimal (meilleur de la taille)"])} for _, r in co["meilleures"].iterrows()],
     "taille_suggeree": int(co["suggestion"]["Taille"])}
out = "/tmp/claude-0/-home-claude/3b08088d-6994-58a3-9a91-1d4a818a885f/scratchpad/test_orivest.xlsx"
open(out, "wb").write(excel.classeur(p))
rc = glob.glob("/root/.claude/skills/synced/*/xlsx/scripts/recalc.py")[0]
print(subprocess.run([sys.executable, rc, out, "90"], capture_output=True, text=True).stdout[-800:])
import openpyxl
wb = openpyxl.load_workbook(out, data_only=True)
o, sv, sy = wb["Optimisation"], wb["Suivi"], wb["Synthèse"]
print("poids", [o.cell(4, j).value for j in range(2, 6)], "somme", o["F4"].value, o["G4"].value)
print("rend", o["B9"].value, "vol", o["B10"].value, "sharpe", o["B11"].value, "| app:", x["rendement"], x["volatilite"], x["sharpe"])
print("TE", sv["G7"].value, "VaR€", sv["G12"].value, "battu", sv["G13"].value, "| app VaR€", x["var_euros"], "TE", x["indice"]["tracking_error"])
st = wb["Statistiques"]; print("VaR SU", st["E8"].value, "Sharpe ENGI", st["C6"].value)
print([ [c.value for c in row] for row in sy.iter_rows(min_row=11, max_row=17, max_col=3)])