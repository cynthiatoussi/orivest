"""Classeur Excel complet d'un portefeuille enregistré : toutes les étapes en formules, Solveur prêt à relancer."""
import io

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName

POLICE = "Arial"
NAVY, BLEU, VERT, JAUNE, GRIS = "0A2540", "0000FF", "C6EFCE", "FFF2CC", "F2F2F2"
F_TITRE = Font(name=POLICE, size=13, bold=True, color=NAVY)
F_ENTETE = Font(name=POLICE, size=10, bold=True, color="FFFFFF")
F_NORMAL = Font(name=POLICE, size=10)
F_GRAS = Font(name=POLICE, size=10, bold=True)
F_SAISIE = Font(name=POLICE, size=10, color=BLEU, bold=True)
F_NOTE = Font(name=POLICE, size=9, italic=True, color="595959")
R_ENTETE = PatternFill("solid", fgColor=NAVY)
R_SAISIE = PatternFill("solid", fgColor=JAUNE)
R_CLE = PatternFill("solid", fgColor=VERT)
R_GRIS = PatternFill("solid", fgColor=GRIS)
LIGNE = Border(bottom=Side(style="thin", color="D9D9D9"))
PCT, PCT2, NUM2, EUR, DATE = "0.0%", "0.00%", "0.00", '#,##0 "€"', "dd/mm/yyyy"


def _style(ws, cellule, font=F_NORMAL, fill=None, fmt=None, align=None):
    c = ws[cellule]
    c.font = font
    if fill:
        c.fill = fill
    if fmt:
        c.number_format = fmt
    if align:
        c.alignment = align
    return c


def _entete(ws, ligne, col0, valeurs):
    for j, v in enumerate(valeurs):
        c = ws.cell(row=ligne, column=col0 + j, value=v)
        c.font, c.fill = F_ENTETE, R_ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _largeurs(ws, largeurs):
    for i, w in enumerate(largeurs, 1):
        ws.column_dimensions[L(i)].width = w


def classeur(p):
    """p : dictionnaire d'un portefeuille enregistré (voir app.py, enregistrer())."""
    actions = p["actions"]                      # liste de dicts {symbole, nom, isin, place, devise}
    codes = [a["symbole"].split(".")[0] for a in actions]
    n = len(actions)
    prix = p["prix"]                            # DataFrame : colonnes = symboles + "INDICE", en euros
    N = len(prix)
    der = N + 1                                 # dernière ligne de données (ligne 2 = premier jour)
    wb = Workbook()

    # ---------- Paramètres ----------
    ws = wb.active
    ws.title = "Paramètres"
    ws["A1"] = "Paramètres du portefeuille"
    _style(ws, "A1", F_TITRE)
    lignes = [
        ("Taux sans risque (€STR)", p["rf"], PCT2, "TauxSansRisque", "BCE, " + p["taux_date"]),
        ("Jours de bourse par an", 252, "0", "JoursAn", "Convention de marché"),
        ("Plafond par action", p["plafond"], "0%", "PoidsMax", "Jamais sous 100 % ÷ nombre d'actions"),
        ("Montant investi", p["montant"], EUR, "Montant", "Saisi par le client"),
        ("Niveau de la VaR", 0.95, "0%", "NiveauVaR", "Méthode du cours : rang = n × (1 − niveau), arrondi au supérieur"),
        ("Perte maximale acceptée par jour", p["perte"], EUR, "PerteMax", "Saisie par le client"),
    ]
    _entete(ws, 3, 1, ["Paramètre", "Valeur", "Source / remarque"])
    for i, (lib, val, fmt, nom_def, src) in enumerate(lignes, 4):
        ws.cell(row=i, column=1, value=lib).font = F_NORMAL
        c = ws.cell(row=i, column=2, value=val)
        c.font, c.fill, c.number_format = F_SAISIE, R_SAISIE, fmt
        ws.cell(row=i, column=3, value=src).font = F_NOTE
        wb.defined_names[nom_def] = DefinedName(nom_def, attr_text=f"'Paramètres'!$B${i}")
    r = 4 + len(lignes) + 1
    infos = [("Indice de référence", p["indice_nom"]), ("Code Yahoo de l'indice", p["indice_code"]),
             ("Raison du choix", p["indice_raison"]), ("Source des cours", "Yahoo Finance, cours ajustés, convertis en euros"),
             ("Période", f"{prix.index[0]:%d/%m/%Y} au {prix.index[-1]:%d/%m/%Y} ({N} séances)")]
    for i, (lib, val) in enumerate(infos, r):
        ws.cell(row=i, column=1, value=lib).font = F_GRAS
        ws.cell(row=i, column=2, value=val).font = F_NORMAL
    r += len(infos) + 1
    _entete(ws, r, 1, ["Action", "ISIN", "Place de cotation", "Devise d'origine"])
    for i, a in enumerate(actions, r + 1):
        for j, v in enumerate([a["nom"], a["isin"], a["place"], a["devise"]], 1):
            ws.cell(row=i, column=j, value=v).font = F_NORMAL
    ws.cell(row=r + n + 2, column=1,
            value="En bleu sur fond jaune : les cases que l'on peut modifier. Tout le reste se recalcule.").font = F_NOTE
    _largeurs(ws, [34, 26, 46, 16])

    # ---------- Données ----------
    ws = wb.create_sheet("Données")
    _entete(ws, 1, 1, ["Date"] + codes + [p["indice_nom"]])
    for i, (d, ligne) in enumerate(prix.iterrows(), 2):
        ws.cell(row=i, column=1, value=d.to_pydatetime()).number_format = DATE
        for j, v in enumerate(ligne.values, 2):
            ws.cell(row=i, column=j, value=round(float(v), 4))
    ws.freeze_panes = "B2"
    _largeurs(ws, [12] + [12] * (n + 1))

    # ---------- Rendements ----------
    ws = wb.create_sheet("Rendements")
    _entete(ws, 1, 1, ["Date"] + codes + [p["indice_nom"]])
    for i in range(3, der + 1):
        ws.cell(row=i, column=1, value=f"=Données!A{i}").number_format = DATE
        for j in range(2, n + 3):
            c = L(j)
            ws.cell(row=i, column=j, value=f"=Données!{c}{i}/Données!{c}{i - 1}-1").number_format = PCT2
    ws["A2"] = "Rendement du jour = cours du jour ÷ cours de la veille − 1"
    ws["A2"].font = F_NOTE
    ws.freeze_panes = "B3"
    _largeurs(ws, [12] + [12] * (n + 1))

    def plage(j):
        return f"Rendements!${L(j)}$3:${L(j)}${der}"

    # ---------- Statistiques ----------
    ws = wb.create_sheet("Statistiques")
    ws["A1"] = "Statistiques de chaque action (annualisées)"
    _style(ws, "A1", F_TITRE)
    _entete(ws, 3, 2, [""] + codes + [p["indice_nom"]])
    libs = ["Rendement annualisé", "Volatilité", "Ratio de Sharpe", "Bêta (face à l'indice)", "VaR 95 % à 1 jour"]
    ind = n + 2                                  # colonne de l'indice dans Rendements
    for k, lib in enumerate(libs, 4):
        ws.cell(row=k, column=2, value=lib).font = F_GRAS
    for j in range(2, n + 3):
        col = L(j + 1)                           # Statistiques : actions à partir de la colonne C
        rg = plage(j)
        ws[f"{col}4"] = f"=AVERAGE({rg})*JoursAn"
        ws[f"{col}5"] = f"=STDEV({rg})*SQRT(JoursAn)"
        ws[f"{col}6"] = f"=({col}4-TauxSansRisque)/{col}5"
        ws[f"{col}7"] = f"=SLOPE({rg},{plage(ind)})"
        ws[f"{col}8"] = f"=-SMALL({rg},ROUNDUP(COUNT({rg})*(1-NiveauVaR),0))"
        for k, fmt in zip(range(4, 9), [PCT, PCT, NUM2, NUM2, PCT2]):
            c = ws[f"{col}{k}"]
            c.number_format, c.font = fmt, F_NORMAL
            if j == n + 2:
                c.fill = R_GRIS
    # Matrices
    r0 = 11
    ws.cell(row=r0, column=2, value="Matrice de covariance (annualisée)").font = F_GRAS
    _entete(ws, r0 + 1, 3, codes)
    for i in range(n):
        ws.cell(row=r0 + 2 + i, column=2, value=codes[i]).font = F_GRAS
        for j in range(n):
            c = ws.cell(row=r0 + 2 + i, column=3 + j,
                        value=f"=_xlfn.COVARIANCE.S({plage(2 + i)},{plage(2 + j)})*JoursAn")
            c.number_format, c.font = "0.0000", F_NORMAL
            if i == j:
                c.fill = R_GRIS
    cov = f"Statistiques!$C${r0 + 2}:${L(2 + n)}${r0 + 1 + n}"
    r1 = r0 + n + 4
    ws.cell(row=r1, column=2, value="Matrice de corrélation").font = F_GRAS
    _entete(ws, r1 + 1, 3, codes)
    for i in range(n):
        ws.cell(row=r1 + 2 + i, column=2, value=codes[i]).font = F_GRAS
        for j in range(n):
            c = ws.cell(row=r1 + 2 + i, column=3 + j, value=f"=CORREL({plage(2 + i)},{plage(2 + j)})")
            c.number_format, c.font = NUM2, F_NORMAL
            if i == j:
                c.fill = R_GRIS
    ws.cell(row=r1 + n + 3, column=2,
            value="VaR, méthode du cours : on trie les rendements, on prend la valeur au rang n × 5 % arrondi au supérieur.").font = F_NOTE
    _largeurs(ws, [3, 26] + [13] * (n + 1))

    # ---------- Optimisation ----------
    ws = wb.create_sheet("Optimisation")
    ws["A1"] = f"Optimisation : stratégie « {p['strategie_nom']} »"
    _style(ws, "A1", F_TITRE)
    der_col = L(1 + n)
    ws["A3"], ws["A4"] = "Actions", "Poids"
    for j, cd in enumerate(codes, 2):
        ws.cell(row=3, column=j, value=cd)
    _entete(ws, 3, 2, codes)
    for j, a in enumerate(actions, 2):
        c = ws.cell(row=4, column=j, value=round(p["poids"][a["symbole"]], 6))
        c.font, c.fill, c.number_format = F_SAISIE, R_SAISIE, PCT
    ws.cell(row=3, column=n + 2, value="Total").font = F_GRAS
    ws.cell(row=4, column=n + 2, value=f"=SUM(B4:{der_col}4)").number_format = PCT
    ws.cell(row=4, column=n + 3, value=f'=IF(ABS({L(n + 2)}4-1)<0.0001,"OK","ALERTE")').font = F_GRAS
    ws["A6"], ws["A7"] = "Rendement annualisé", "Volatilité"
    for j in range(n):
        ws.cell(row=6, column=2 + j, value=f"=Statistiques!{L(3 + j)}4").number_format = PCT
        ws.cell(row=7, column=2 + j, value=f"=Statistiques!{L(3 + j)}5").number_format = PCT
    res = [("Rendement du portefeuille", f"=SUMPRODUCT(B4:{der_col}4,B6:{der_col}6)", PCT),
           ("Volatilité du portefeuille", f"=SQRT(SUMPRODUCT(MMULT(B4:{der_col}4,{cov}),B4:{der_col}4))", PCT),
           ("Ratio de Sharpe du portefeuille", "=(B9-TauxSansRisque)/B10", NUM2),
           ("Poids maximum autorisé", "=PoidsMax", "0%")]
    for i, (lib, f, fmt) in enumerate(res, 9):
        ws.cell(row=i, column=1, value=lib).font = F_GRAS
        c = ws.cell(row=i, column=2, value=f)
        c.number_format, c.font, c.fill = fmt, F_GRAS, R_CLE
    ws["A15"] = "Relancer le Solveur dans Excel (Données > Solveur)"
    _style(ws, "A15", F_GRAS)
    for i, t in enumerate([
        "Objectif : B11, case Max (meilleur rapport rendement/risque). Pour le risque minimal : B10, case Min.",
        f"Cellules variables : B4:{der_col}4.",
        f"Contraintes : {L(n + 2)}4 = 1 et B4:{der_col}4 <= B12. Pour battre l'indice : ajouter B9 >= Statistiques!{L(3 + n)}4.",
        "Cocher « Rendre les variables sans contrainte non négatives ».",
        "Méthode de résolution : GRG non linéaire, option Multidémarrage cochée."], 16):
        ws.cell(row=i, column=1, value=t).font = F_NORMAL
    r = 23
    ws.cell(row=r, column=1, value="Les trois stratégies calculées par l'application (valeurs)").font = F_GRAS
    _entete(ws, r + 1, 1, ["Stratégie"] + codes + ["Rendement", "Volatilité", "Sharpe", "VaR 95 % (€)"])
    for i, s in enumerate(p["strategies"], r + 2):
        ws.cell(row=i, column=1, value=s["nom"]).font = F_GRAS if s["cle"] == p["strategie_cle"] else F_NORMAL
        if not s["possible"]:
            ws.cell(row=i, column=2, value="Impossible : " + s.get("raison", "")).font = F_NOTE
            continue
        for j, a in enumerate(actions, 2):
            ws.cell(row=i, column=j, value=round(s["poids"][a["symbole"]], 6)).number_format = PCT
        for j, (v, fmt) in enumerate([(s["rendement"], PCT), (s["volatilite"], PCT), (s["sharpe"], NUM2),
                                      (s["var_euros"], EUR)], n + 2):
            ws.cell(row=i, column=j, value=round(float(v), 6)).number_format = fmt
        if s["cle"] == p["strategie_cle"]:
            for j in range(1, n + 6):
                ws.cell(row=i, column=j).fill = R_CLE
    ws.cell(row=r + 6, column=1, value="Jaune : poids que le Solveur fait varier. Vert : résultats et stratégie retenue.").font = F_NOTE
    _largeurs(ws, [36] + [13] * (n + 5))

    # ---------- Combinaisons ----------
    ws = wb.create_sheet("Combinaisons")
    ws["A1"] = "Combinaisons testées par l'application (valeurs)"
    _style(ws, "A1", F_TITRE)
    _entete(ws, 3, 1, ["Taille", "Meilleure combinaison", "Meilleur Sharpe", "Rendement", "Volatilité", "Risque minimal possible"])
    for i, c in enumerate(p["combinaisons"], 4):
        for j, (v, fmt) in enumerate([(c["Taille"], "0"), (c["Actions"], None), (c["Sharpe"], NUM2), (c["Rendement"], PCT),
                                      (c["Volatilité"], PCT), (c["Risque minimal"], PCT)], 1):
            cell = ws.cell(row=i, column=j, value=v)
            cell.font = F_NORMAL
            if fmt:
                cell.number_format = fmt
        if c["Taille"] == p["taille_suggeree"]:
            for j in range(1, 7):
                ws.cell(row=i, column=j).fill = R_CLE
    ws.cell(row=5 + len(p["combinaisons"]), column=1,
            value="Vert : la plus petite taille dont le meilleur Sharpe est à moins de 0,02 du meilleur possible. "
                  "Chaque ligne peut être vérifiée avec le Solveur dans l'onglet Optimisation.").font = F_NOTE
    _largeurs(ws, [9, 60, 15, 12, 12, 20])

    # ---------- Suivi face à l'indice ----------
    ws = wb.create_sheet("Suivi")
    ws["A1"] = f"Le portefeuille jour par jour face au {p['indice_nom']}"
    _style(ws, "A1", F_TITRE)
    _entete(ws, 2, 1, ["Date", "Portefeuille", p["indice_nom"], "Écart"])
    pr = f"Optimisation!$B$4:${der_col}$4"
    for i in range(3, der + 1):
        ws.cell(row=i, column=1, value=f"=Rendements!A{i}").number_format = DATE
        ws.cell(row=i, column=2, value=f"=SUMPRODUCT({pr},Rendements!B{i}:{L(1 + n)}{i})").number_format = PCT2
        ws.cell(row=i, column=3, value=f"=Rendements!{L(n + 2)}{i}").number_format = PCT2
        ws.cell(row=i, column=4, value=f"=B{i}-C{i}").number_format = PCT2
    B, Cc, D = f"B3:B{der}", f"C3:C{der}", f"D3:D{der}"
    ind_res = [("Rendement annualisé du portefeuille", f"=AVERAGE({B})*JoursAn", PCT),
               ("Volatilité du portefeuille", f"=STDEV({B})*SQRT(JoursAn)", PCT),
               ("Rendement annualisé de l'indice", f"=AVERAGE({Cc})*JoursAn", PCT),
               ("Volatilité de l'indice", f"=STDEV({Cc})*SQRT(JoursAn)", PCT),
               ("Tracking error", f"=STDEV({D})*SQRT(JoursAn)", PCT),
               ("Surperformance annualisée", f"=AVERAGE({D})*JoursAn", PCT),
               ("Ratio d'information", "=G8/G7", NUM2),
               ("Bêta du portefeuille", f"=SLOPE({B},{Cc})", NUM2),
               ("VaR 95 % à 1 jour (%)", f"=-SMALL({B},ROUNDUP(COUNT({B})*(1-NiveauVaR),0))", PCT2),
               ("VaR 95 % à 1 jour (€)", "=G11*Montant", EUR),
               ("Indice battu ?", '=IF(G3>G5,"Oui","Non")', None),
               ("VaR au-dessus de la perte maximale ?", '=IF(G12>PerteMax,"Oui : alerte","Non")', None)]
    for i, (lib, f, fmt) in enumerate(ind_res, 3):
        ws.cell(row=i, column=6, value=lib).font = F_GRAS
        c = ws.cell(row=i, column=7, value=f)
        c.font, c.fill = F_GRAS, R_CLE
        if fmt:
            c.number_format = fmt
    ws.freeze_panes = "A3"
    _largeurs(ws, [12, 13, 13, 11, 3, 38, 14])

    # ---------- Synthèse (en premier) ----------
    ws = wb.create_sheet("Synthèse", 0)
    ws["A1"] = f"Orivest · {p['nom']}"
    _style(ws, "A1", Font(name=POLICE, size=15, bold=True, color=NAVY))
    ws["A2"] = (f"Enregistré le {p['enregistre_le']} · stratégie « {p['strategie_nom']} » · "
                f"indice de référence : {p['indice_nom']}")
    ws["A2"].font = F_NOTE
    _entete(ws, 4, 1, ["Action", "ISIN", "Poids", "Montant (€)"])
    for i, a in enumerate(actions, 5):
        ws.cell(row=i, column=1, value=a["nom"]).font = F_NORMAL
        ws.cell(row=i, column=2, value=a["isin"]).font = F_NORMAL
        ws.cell(row=i, column=3, value=f"=Optimisation!{L(i - 3)}4").number_format = PCT
        ws.cell(row=i, column=4, value=f"=C{i}*Montant").number_format = EUR
    r = 6 + n
    _entete(ws, r, 1, ["Indicateur", "Portefeuille", p["indice_nom"]])
    synth = [("Rendement annualisé", "=Optimisation!B9", "=Suivi!G5", PCT),
             ("Volatilité", "=Optimisation!B10", "=Suivi!G6", PCT),
             ("Ratio de Sharpe", "=Optimisation!B11", "=(Suivi!G5-TauxSansRisque)/Suivi!G6", NUM2),
             ("VaR 95 % à 1 jour (€)", "=Suivi!G12", None, EUR),
             ("Tracking error", "=Suivi!G7", None, PCT),
             ("Bêta", "=Suivi!G10", None, NUM2),
             ("Indice battu ?", "=Suivi!G13", None, None)]
    for i, (lib, fp, fi, fmt) in enumerate(synth, r + 1):
        ws.cell(row=i, column=1, value=lib).font = F_GRAS
        c = ws.cell(row=i, column=2, value=fp)
        c.font, c.fill = F_GRAS, R_CLE
        if fi:
            ws.cell(row=i, column=3, value=fi)
        for col in (2, 3):
            if fmt:
                ws.cell(row=i, column=col).number_format = fmt
    ws.cell(row=r + len(synth) + 2, column=1,
            value="Les chiffres sont recalculés dans ce classeur à partir des cours de l'onglet Données. Les jours retenus "
                  "sont ceux où les actions et l'indice cotent tous : de petits écarts avec l'application sont possibles.").font = F_NOTE
    ws.cell(row=r + len(synth) + 3, column=1,
            value="Simulation sur les cours passés, hors frais et impôts. Les performances passées ne préjugent pas des "
                  "performances futures.").font = F_NOTE
    _largeurs(ws, [34, 18, 14, 16])

    for w in wb.worksheets:
        w.sheet_view.showGridLines = w.title in ("Données", "Rendements", "Suivi")
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()