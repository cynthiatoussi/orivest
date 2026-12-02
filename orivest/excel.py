"""Classeur Excel complet d'un portefeuille enregistré.

Les onglets suivent l'ordre chronologique du travail de l'application, de l'état initial au résultat :
Sommaire → 1. Saisie (tous les ISIN saisis) → 2. Paramètres → 3. Cours → 4. Rendements → 5. Statistiques
→ 6. Matrices → 7. Combinaisons (choix des actions) → 8. Solveur (poids) → 9. Stratégies → 10. Frontière
→ 11. Face à l'indice → 12. Synthèse → Méthode.
Tout ce qui peut l'être est en formules ; les résultats du Solveur sur les combinaisons et la frontière sont des valeurs.
"""
import io

from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, PieChart, Reference, ScatterChart, Series
from openpyxl.chart.label import DataLabelList
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter as L
from openpyxl.workbook.defined_name import DefinedName

POLICE = "Arial"
NAVY, BLEU, VERT, JAUNE, GRIS, ROUGE = "0A2540", "0000FF", "C6EFCE", "FFF2CC", "F2F2F2", "FCE4E4"
F_TITRE = Font(name=POLICE, size=13, bold=True, color=NAVY)
F_SOUS = Font(name=POLICE, size=11, bold=True, color=NAVY)
F_ENTETE = Font(name=POLICE, size=10, bold=True, color="FFFFFF")
F_NORMAL = Font(name=POLICE, size=10)
F_GRAS = Font(name=POLICE, size=10, bold=True)
F_SAISIE = Font(name=POLICE, size=10, color=BLEU, bold=True)
F_NOTE = Font(name=POLICE, size=9, italic=True, color="595959")
F_LIEN = Font(name=POLICE, size=10, color="2155E6", underline="single", bold=True)
R_ENTETE = PatternFill("solid", fgColor=NAVY)
R_SAISIE = PatternFill("solid", fgColor=JAUNE)
R_CLE = PatternFill("solid", fgColor=VERT)
R_GRIS = PatternFill("solid", fgColor=GRIS)
R_REFUS = PatternFill("solid", fgColor=ROUGE)
PCT, PCT2, NUM2, EUR, DATE = "0.0%", "0.00%", "0.00", '#,##0 "€"', "dd/mm/yyyy"
HAUT = Alignment(vertical="top", wrap_text=True)
COULEURS = ["2155E6", "0B8A4E", "E8A317", "7C3AED", "E5484D", "0EA5E9", "64748B", "D946EF", "14B8A6", "F97316"]

S0, S1, S2, S3, S4 = "Sommaire", "1. Saisie", "2. Paramètres", "3. Cours", "4. Rendements"
S5, S6, S7, S8 = "5. Statistiques", "6. Matrices", "7. Combinaisons", "8. Solveur"
S9, S10, S11, S12, S13 = "9. Stratégies", "10. Frontière", "11. Face à l'indice", "12. Synthèse", "Méthode"


def q(feuille):
    """Nom d'onglet prêt pour une formule (espaces et apostrophes imposent des guillemets simples)."""
    return "'" + feuille.replace("'", "''") + "'"


def _ecrire(ws, ligne, col, valeur, font=F_NORMAL, fmt=None, fill=None):
    c = ws.cell(row=ligne, column=col, value=valeur)
    c.font = font
    if fmt:
        c.number_format = fmt
    if fill:
        c.fill = fill
    return c


def _entete(ws, ligne, col0, valeurs):
    for j, v in enumerate(valeurs):
        c = ws.cell(row=ligne, column=col0 + j, value=v)
        c.font, c.fill = F_ENTETE, R_ENTETE
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)


def _largeurs(ws, largeurs):
    for i, w in enumerate(largeurs, 1):
        ws.column_dimensions[L(i)].width = w


def _titre(ws, texte, note=None):
    ws["A1"] = texte
    ws["A1"].font = F_TITRE
    if note:
        ws["A2"] = note
        ws["A2"].font = F_NOTE


def _nom(wb, nom_def, feuille, cellule):
    wb.defined_names[nom_def] = DefinedName(nom_def, attr_text=f"{q(feuille)}!{cellule}")


def _propre(chart, titre, x=None, y=None):
    """Réglages qui évitent qu'Excel superpose le titre ou la légende, arrondisse le cadre ou masque les axes."""
    chart.title = titre
    chart.roundedCorners = False
    if chart.legend is not None:
        chart.legend.position = "b"
        chart.legend.overlay = False
    if hasattr(chart, "x_axis") and not isinstance(chart, PieChart):
        chart.x_axis.delete = False
        chart.y_axis.delete = False
        if x:
            chart.x_axis.title = x
        if y:
            chart.y_axis.title = y
    return chart


def _etiquettes(val=False, pct=False):
    """Étiquettes de données : seulement la valeur (ou le pourcentage), sans nom de série ni de catégorie."""
    d = DataLabelList()
    d.showVal, d.showPercent = val, pct
    d.showSerName = d.showCatName = d.showLegendKey = d.showLeaderLines = False
    return d


def code(a):
    return a["symbole"].split(".")[0]


def classeur(p):
    """p : dictionnaire d'un portefeuille enregistré (voir app.py, enregistrer())."""
    toutes = p["toutes"]                         # toutes les actions acceptées, dans l'ordre des colonnes de p["prix"]
    sel = p["selection"]                         # symboles des actions retenues
    pos = {a["symbole"]: k for k, a in enumerate(toutes)}
    ks = [pos[s_] for s_ in sel]                 # rang de chaque action retenue parmi toutes
    codes = [code(a) for a in toutes]
    codes_sel = [codes[k] for k in ks]
    na, m = len(toutes), len(sel)
    prix = p["prix"]                             # toutes les actions acceptées + "INDICE", en euros, jours communs
    N = len(prix)
    der = N + 1                                  # dernière ligne de cours / rendements (ligne 2 = premier jour)
    nomi = p["indice_nom"]
    nom_code = dict(zip([a["symbole"] for a in toutes], codes))

    def libelle(groupe):
        return ", ".join(nom_code[s_] for s_ in groupe)

    wb = Workbook()

    # ================= 1. Saisie : l'état initial =================
    ws = wb.active
    ws.title = S1
    _titre(ws, "Étape 1 · Les ISIN saisis par le client (état initial)",
           "Tout ce que le client a saisi, avant tout calcul. Les ISIN refusés restent visibles avec la raison du refus.")
    _ecrire(ws, 4, 1, "Saisies du client", F_SOUS)
    saisies = [("Montant à investir", p["montant"], EUR, "Montant"),
               ("Perte maximale acceptable par jour", p["perte"], EUR, "PerteMax"),
               ("Horizon de placement (années)", p["horizon"], "0", "Horizon"),
               ("Historique de cours demandé (années)", p["annees"], "0", None),
               ("Date de l'analyse", p["enregistre_le"], None, None)]
    for i, (lib, val, fmt, nd) in enumerate(saisies, 5):
        _ecrire(ws, i, 1, lib)
        _ecrire(ws, i, 2, val, F_SAISIE, fmt, R_SAISIE)
        if nd:
            _nom(wb, nd, S1, f"$B${i}")
    r = 5 + len(saisies) + 1
    _ecrire(ws, r, 1, "Les ISIN saisis et le résultat des 6 contrôles", F_SOUS)
    _entete(ws, r + 1, 1, ["N°", "ISIN saisi", "Action trouvée", "Place de cotation", "Pays", "Devise", "Statut",
                           "Raison du refus"])
    par_isin = {a["isin"]: a for a in toutes}
    l0 = r + 2
    for i, l in enumerate(p["saisie"], l0):
        a = par_isin.get(l["ISIN"]) if l["Statut"] == "Acceptée" else None
        vals = [i - l0 + 1, l["ISIN"], l.get("Action") or "", l.get("Place") or "",
                a.get("pays_nom", "") if a else "", a.get("devise", "") if a else "", l["Statut"], l.get("Raison") or ""]
        for j, v in enumerate(vals, 1):
            c = _ecrire(ws, i, j, v, F_GRAS if j == 7 else F_NORMAL, fill=R_CLE if l["Statut"] == "Acceptée" else R_REFUS)
            c.alignment = HAUT
    l1 = l0 + len(p["saisie"]) - 1
    r = l1 + 2
    n_saisis, n_acceptes = r, r + 1                 # lignes des compteurs, reprises dans la Synthèse
    for i, (lib, f) in enumerate([("ISIN saisis", f"=COUNTA(B{l0}:B{l1})"),
                                  ("ISIN acceptés", f'=COUNTIF(G{l0}:G{l1},"Acceptée")'),
                                  ("ISIN refusés", f"=B{r}-B{r + 1}")], r):
        _ecrire(ws, i, 1, lib, F_GRAS)
        _ecrire(ws, i, 2, f, F_GRAS)
    r += 4
    _ecrire(ws, r, 1, "Les 6 contrôles appliqués à chaque ISIN", F_SOUS)
    for i, t in enumerate([
            "1. Format : 12 caractères et chiffre de contrôle juste (algorithme de Luhn).",
            "2. Trouvé sur Yahoo Finance.",
            "3. C'est une action (ni ETF, ni fonds, ni indice, ni obligation), avec une cotation officielle.",
            "4. Place de cotation principale dans l'un des 23 pays développés du MSCI World.",
            f"5. Historique de cours suffisant ({p['annees']} ans) et taux de change disponible.",
            "6. Pas de doublon (même ISIN ou même action), 10 actions au maximum."], r + 1):
        _ecrire(ws, i, 1, t)
    _ecrire(ws, r + 8, 1, "En bleu sur fond jaune : les saisies du client, modifiables. Vert : ISIN accepté. Rouge : refusé.",
            F_NOTE)
    _largeurs(ws, [36, 18, 30, 24, 16, 9, 11, 60])

    # ================= 2. Paramètres =================
    ws = wb.create_sheet(S2)
    _titre(ws, "Étape 2 · Paramètres de calcul et indice de référence",
           "Cellules bleues sur fond jaune : modifiables. Tout le classeur se recalcule.")
    lignes = [
        ("Taux sans risque (€STR)", p["rf"], PCT2, "TauxSansRisque", "BCE, " + p["taux_date"]),
        ("Jours de bourse par an", 252, "0", "JoursAn", "Convention de marché (rendements quotidiens)"),
        ("Plafond par action", p["plafond_saisi"], "0%", "PoidsMax",
         "Relevé à 100 % ÷ nombre d'actions quand il est trop bas pour atteindre 100 %"),
        ("Niveau de la VaR", 0.95, "0%", "NiveauVaR", "Méthode du cours : rang = n × (1 − niveau), arrondi au supérieur"),
        ("Seuil de la suggestion (écart de Sharpe)", p["tolerance"], NUM2, "SeuilSharpe",
         "Moins d'actions suffisent si leur meilleur Sharpe est à moins de ce seuil du meilleur possible"),
    ]
    _entete(ws, 4, 1, ["Paramètre", "Valeur", "Source / remarque"])
    for i, (lib, val, fmt, nd, src) in enumerate(lignes, 5):
        _ecrire(ws, i, 1, lib)
        _ecrire(ws, i, 2, val, F_SAISIE, fmt, R_SAISIE)
        _ecrire(ws, i, 3, src, F_NOTE)
        _nom(wb, nd, S2, f"$B${i}")
    r = 5 + len(lignes) + 1
    _ecrire(ws, r, 1, "Indice de référence", F_SOUS)
    infos = [("Indice", nomi), ("Code Yahoo Finance", p["indice_code"]), ("Raison du choix", p["indice_raison"])]
    if p.get("indice_remplacement"):
        infos.append(("Remarque", p["indice_remplacement"]))
    infos += [("Source des cours", "Yahoo Finance, cours ajustés (dividendes inclus), convertis en euros"),
              ("Période étudiée", f"{prix.index[0]:%d/%m/%Y} au {prix.index[-1]:%d/%m/%Y} ({N} séances communes)")]
    for i, (lib, val) in enumerate(infos, r + 1):
        _ecrire(ws, i, 1, lib, F_GRAS)
        _ecrire(ws, i, 2, val)
    _ecrire(ws, r + len(infos) + 2, 1,
            "L'indice dépend des places de cotation des actions retenues à l'étape 7 : une seule place → l'indice "
            "national, plusieurs → le MSCI World.", F_NOTE)
    _largeurs(ws, [40, 22, 70])

    # ================= 3. Cours =================
    ws = wb.create_sheet(S3)
    _entete(ws, 1, 1, ["Date"] + codes + [nomi])
    for i, (d, ligne) in enumerate(prix.iterrows(), 2):
        ws.cell(row=i, column=1, value=d.to_pydatetime()).number_format = DATE
        for j, v in enumerate(ligne.values, 2):
            ws.cell(row=i, column=j, value=round(float(v), 4))
    ws.freeze_panes = "B2"
    _largeurs(ws, [12] + [12] * (na + 1))

    # ================= 4. Rendements =================
    ws = wb.create_sheet(S4)
    _entete(ws, 1, 1, ["Date"] + codes + [nomi])
    for i in range(3, der + 1):
        ws.cell(row=i, column=1, value=f"={q(S3)}!A{i}").number_format = DATE
        for j in range(2, na + 3):
            c = L(j)
            ws.cell(row=i, column=j, value=f"={q(S3)}!{c}{i}/{q(S3)}!{c}{i - 1}-1").number_format = PCT2
    ws["A2"] = "Rendement du jour = cours du jour ÷ cours de la veille − 1"
    ws["A2"].font = F_NOTE
    ws.freeze_panes = "B3"
    _largeurs(ws, [12] + [12] * (na + 1))

    def plage(j):
        return f"{q(S4)}!${L(j)}$3:${L(j)}${der}"

    col_ind_r = na + 2                           # colonne de l'indice dans 4. Rendements

    # ================= 5. Statistiques (toutes les actions acceptées) =================
    ws = wb.create_sheet(S5)
    _titre(ws, "Étape 5 · Statistiques de chaque action acceptée (annualisées)",
           "Calculées sur toutes les actions acceptées, avant le choix des actions. En vert : les actions retenues à l'étape 7.")
    _entete(ws, 3, 2, ["Indicateur"] + codes + [nomi])
    libs = ["Rendement annualisé", "Volatilité", "Ratio de Sharpe", "Bêta (face à l'indice)", "VaR 95 % à 1 jour",
            "Rentabilité attendue (MEDAF)", "Alpha de Jensen", "Ratio de Treynor", "Écart à la baisse annualisé",
            "Ratio de Sortino", "Rang (Sharpe)", "Retenue pour le portefeuille"]
    for k, lib in enumerate(libs, 4):
        _ecrire(ws, k, 2, lib, F_GRAS)
    der_s = L(2 + na)                            # dernière colonne d'action
    ci = L(3 + na)                               # colonne de l'indice
    for j in range(2, na + 3):
        col = L(j + 1)
        rg = plage(j)
        f = {4: f"=AVERAGE({rg})*JoursAn",
             5: f"=STDEV({rg})*SQRT(JoursAn)",
             6: f"=({col}4-TauxSansRisque)/{col}5",
             7: f"=SLOPE({rg},{plage(col_ind_r)})",
             8: f"=-SMALL({rg},ROUNDUP(COUNT({rg})*(1-NiveauVaR),0))",
             9: f"=TauxSansRisque+{col}7*(${ci}$4-TauxSansRisque)",
             10: f"={col}4-{col}9",
             11: f"=({col}4-TauxSansRisque)/{col}7",
             12: (f"=SQRT(SUMPRODUCT(({rg}<TauxSansRisque/JoursAn)*({rg}-TauxSansRisque/JoursAn)^2)"
                  f"/(COUNT({rg})-1))*SQRT(JoursAn)"),
             13: f"=({col}4-TauxSansRisque)/{col}12"}
        for k, fmt in zip(range(4, 14), [PCT, PCT, NUM2, NUM2, PCT2, PCT, PCT, NUM2, PCT, NUM2]):
            _ecrire(ws, k, j + 1, f[k], fmt=fmt, fill=R_GRIS if j == na + 2 else None)
        if j < na + 2:
            _ecrire(ws, 14, j + 1, f"=RANK({col}6,$C$6:${der_s}$6)")
            retenue = (j - 2) in ks
            _ecrire(ws, 15, j + 1, "Oui" if retenue else "Non", F_GRAS if retenue else F_NORMAL)
            if retenue:
                for k in range(4, 16):
                    ws[f"{col}{k}"].fill = R_CLE
    r = 17
    _ecrire(ws, r, 2, "Les actions", F_GRAS)
    _entete(ws, r + 1, 2, ["Code", "Action", "ISIN", "Place", "Devise"])
    for i, a in enumerate(toutes, r + 2):
        for j, v in enumerate([codes[i - r - 2], a["nom"], a["isin"], a["place"], a["devise"]], 2):
            _ecrire(ws, i, j, v)
    r += na + 3
    for i, t in enumerate([
            "Formules du cours :",
            "• Ratio de Sharpe = (rendement − taux sans risque) ÷ volatilité.",
            "• Bêta = Cov(action, indice) ÷ Var(indice) ; MEDAF : rentabilité attendue = Rf + β × (rendement de l'indice − Rf).",
            "• Alpha de Jensen = rendement observé − rentabilité MEDAF ; Treynor = (rendement − Rf) ÷ β.",
            "• Sortino = (rendement − Rf) ÷ écart à la baisse (seuls les jours sous le taux sans risque comptent).",
            "• VaR (méthode du cours) : on trie les rendements, on prend la valeur au rang n × 5 % arrondi au supérieur."],
            r):
        _ecrire(ws, i, 2, t, F_GRAS if i == r else F_NOTE)
    _largeurs(ws, [3, 32] + [13] * (na + 1))

    # ================= 6. Matrices =================
    ws = wb.create_sheet(S6)
    _titre(ws, "Étape 6 · Matrices de covariance et de corrélation",
           "La covariance alimente le risque du portefeuille ; la corrélation dit quelles actions bougent ensemble.")
    r0 = 4
    _ecrire(ws, r0, 1, "Matrice de covariance annualisée", F_SOUS)
    _entete(ws, r0 + 1, 2, codes)
    for i in range(na):
        _ecrire(ws, r0 + 2 + i, 1, codes[i], F_GRAS)
        for j in range(na):
            c = _ecrire(ws, r0 + 2 + i, 2 + j, f"=_xlfn.COVARIANCE.S({plage(2 + i)},{plage(2 + j)})*JoursAn",
                        fmt="0.0000")
            if i == j:
                c.fill = R_GRIS

    def cov_cell(i, j):
        return f"{q(S6)}!${L(2 + j)}${r0 + 2 + i}"

    r1 = r0 + na + 3
    _ecrire(ws, r1, 1, "Matrice de corrélation", F_SOUS)
    _entete(ws, r1 + 1, 2, codes)
    for i in range(na):
        _ecrire(ws, r1 + 2 + i, 1, codes[i], F_GRAS)
        for j in range(na):
            c = _ecrire(ws, r1 + 2 + i, 2 + j, f"=CORREL({plage(2 + i)},{plage(2 + j)})", fmt=NUM2)
            if i == j:
                c.fill = R_GRIS
    _ecrire(ws, r1 + na + 3, 1, "Corrélation proche de 1 : les actions montent et baissent ensemble. Au-dessus de 0,7, "
                                "elles diversifient peu. Proche de 0 ou négative : elles se compensent.", F_NOTE)
    _largeurs(ws, [14] + [12] * na)

    # ================= 7. Combinaisons (le choix des actions) =================
    ws = wb.create_sheet(S7)
    combis = sorted(p["combis_toutes"], key=lambda c_: (c_["Taille"], -c_["Sharpe"]))
    _titre(ws, "Étape 7 · Quelles actions garder ? Toutes les combinaisons testées",
           f"Pour chacun des {len(combis)} groupes d'au moins 2 actions, l'application a lancé le Solveur (Sharpe maximal, "
           f"plafond relevé à 100 % ÷ taille si besoin). Valeurs calculées par l'application ; chaque ligne peut être "
           f"vérifiée avec l'onglet {S8}.")
    meilleurs = [max((c_ for c_ in combis if c_["Taille"] == t), key=lambda c_: c_["Sharpe"])
                 for t in sorted({c_["Taille"] for c_ in combis})]
    _ecrire(ws, 4, 1, "A. Le meilleur groupe de chaque taille", F_SOUS)
    _entete(ws, 5, 1, ["Taille", "Meilleur groupe", "Meilleur Sharpe", "Rendement", "Volatilité", "Risque minimal possible",
                       "Écart au meilleur Sharpe", "Suffisant ? (taille)"])
    a0, a1 = 6, 6 + len(meilleurs) - 1
    for i, c_ in enumerate(meilleurs, a0):
        for j, (v, fmt) in enumerate([(c_["Taille"], "0"), (libelle(c_["Actions"]), None), (c_["Sharpe"], NUM2),
                                      (c_["Rendement"], PCT), (c_["Volatilité"], PCT), (c_["Risque minimal"], PCT)], 1):
            _ecrire(ws, i, j, v, fmt=fmt)
        _ecrire(ws, i, 7, f"=MAX($C${a0}:$C${a1})-C{i}", fmt="0.000")
        _ecrire(ws, i, 8, f'=IF(G{i}<=SeuilSharpe,A{i},"")', F_GRAS)
    r = a1 + 2
    _ecrire(ws, r, 1, "Taille suggérée", F_GRAS)
    _ecrire(ws, r, 2, f"=MIN(H{a0}:H{a1})", F_GRAS, "0", R_CLE)
    _ecrire(ws, r + 1, 1, "Groupe suggéré", F_GRAS)
    _ecrire(ws, r + 1, 2, f"=INDEX(B{a0}:B{a1},MATCH(B{r},A{a0}:A{a1},0))", F_GRAS, fill=R_CLE)
    _ecrire(ws, r + 2, 1, "Actions retenues pour la suite", F_GRAS)
    choix = "notre suggestion" if p["choix"] == "suggestion" else "toutes les actions acceptées (choix du client)"
    _ecrire(ws, r + 2, 2, f"{libelle(sel)} — {choix}", F_GRAS, fill=R_CLE)
    _ecrire(ws, r + 3, 1, "Règle : la plus petite taille dont le meilleur Sharpe est à moins du seuil (2. Paramètres) du "
                          "meilleur Sharpe toutes tailles confondues. Ajouter une action ne fait jamais baisser le meilleur "
                          "Sharpe, puisque le Solveur peut lui donner un poids nul.", F_NOTE)
    r += 5
    _ecrire(ws, r, 1, f"B. Les {len(combis)} combinaisons testées, par taille puis par Sharpe", F_SOUS)
    _entete(ws, r + 1, 1, ["Taille", "Actions", "Sharpe", "Rendement", "Volatilité", "Risque minimal"]
            + [f"Poids {c_}" for c_ in codes])
    jeu = set(sel)
    for i, c_ in enumerate(combis, r + 2):
        vals = [(c_["Taille"], "0"), (libelle(c_["Actions"]), None), (c_["Sharpe"], NUM2), (c_["Rendement"], PCT),
                (c_["Volatilité"], PCT), (c_["Risque minimal"], PCT)]
        vals += [(round(float(c_["Poids"][a["symbole"]]), 6) if a["symbole"] in c_["Poids"] else None, PCT)
                 for a in toutes]
        retenue = set(c_["Actions"]) == jeu
        for j, (v, fmt) in enumerate(vals, 1):
            _ecrire(ws, i, j, v, F_GRAS if retenue else F_NORMAL, fmt, R_CLE if retenue else None)
    _ecrire(ws, r + len(combis) + 3, 1, "Vert : le groupe d'actions retenu pour la suite.", F_NOTE)
    _largeurs(ws, [32, 44, 15, 12, 12, 16, 16, 14] + [11] * max(0, na - 2))

    # ================= 8. Solveur (les poids des actions retenues) =================
    ws = wb.create_sheet(S8)
    _titre(ws, f"Étape 8 · Le Solveur : stratégie « {p['strategie_nom']} »",
           f"Actions retenues à l'étape 7 : {libelle(sel)}. Le Solveur fait varier les poids en jaune pour maximiser le "
           "ratio de Sharpe (B11).")
    der_col = L(1 + m)
    W = f"$B$4:${der_col}$4"
    _ecrire(ws, 3, 1, "Actions", F_GRAS)
    _ecrire(ws, 4, 1, "Poids", F_GRAS)
    _entete(ws, 3, 2, codes_sel)
    for j, s_ in enumerate(sel, 2):
        _ecrire(ws, 4, j, round(float(p["poids"][s_]), 6), F_SAISIE, PCT, R_SAISIE)
    _ecrire(ws, 3, m + 2, "Total", F_GRAS)
    _ecrire(ws, 4, m + 2, f"=SUM({W})", fmt=PCT)
    _ecrire(ws, 4, m + 3, f'=IF(ABS({L(m + 2)}4-1)<0.0001,"OK","ALERTE")', F_GRAS)
    for i, (lib, row) in enumerate([("Rendement annualisé", 4), ("Volatilité", 5), ("Bêta", 7)], 5):
        _ecrire(ws, i, 1, lib)
        for j, k in enumerate(ks):
            _ecrire(ws, i, 2 + j, f"={q(S5)}!{L(3 + k)}{row}", fmt=PCT if row != 7 else NUM2)
    c0 = 29                                      # matrice de covariance des actions retenues
    cov = f"$B${c0}:${der_col}${c0 + m - 1}"
    res = [("Rendement du portefeuille", f"=SUMPRODUCT({W},B5:{der_col}5)", PCT),
           ("Volatilité du portefeuille √(w Σ w)", f"=SQRT(SUMPRODUCT(MMULT({W},{cov}),{W}))", PCT),
           ("Ratio de Sharpe (objectif du Solveur)", "=(B9-TauxSansRisque)/B10", NUM2),
           ("Poids maximum autorisé", f"=MAX(PoidsMax,1/COUNT({W}))", "0%"),
           ("Bêta du portefeuille", f"=SUMPRODUCT({W},B7:{der_col}7)", NUM2),
           ("Rendement de l'indice", f"={q(S5)}!{ci}4", PCT),
           ("Alpha de Jensen", "=B9-(TauxSansRisque+B13*(B14-TauxSansRisque))", PCT)]
    for i, (lib, f, fmt) in enumerate(res, 9):
        _ecrire(ws, i, 1, lib, F_GRAS)
        _ecrire(ws, i, 2, f, F_GRAS, fmt, R_CLE)
    _ecrire(ws, 18, 1, "Relancer le Solveur dans Excel (Données > Solveur)", F_SOUS)
    for i, t in enumerate([
            "Objectif : B11, case Max (meilleur rapport rendement/risque). Pour le risque minimal : B10, case Min.",
            f"Cellules variables : B4:{der_col}4.",
            f"Contraintes : {L(m + 2)}4 = 1 et B4:{der_col}4 <= B12. Pour battre l'indice : ajouter B9 >= B14.",
            "Cocher « Rendre les variables sans contrainte non négatives ».",
            "Méthode de résolution : GRG non linéaire, option Multidémarrage cochée.",
            "Le Solveur doit retrouver les poids ci-dessus, à quelques dixièmes de point près."], 19):
        _ecrire(ws, i, 1, t)
    _ecrire(ws, c0 - 2, 1, "Matrice de covariance des actions retenues (reprise de l'étape 6)", F_SOUS)
    _entete(ws, c0 - 1, 2, codes_sel)
    for i, ki in enumerate(ks):
        _ecrire(ws, c0 + i, 1, codes_sel[i], F_GRAS)
        for j, kj in enumerate(ks):
            c = _ecrire(ws, c0 + i, 2 + j, f"={cov_cell(ki, kj)}", fmt="0.0000")
            if i == j:
                c.fill = R_GRIS
    _ecrire(ws, c0 + m + 1, 1, "Jaune : poids que le Solveur fait varier. Vert : résultats.", F_NOTE)
    _largeurs(ws, [42] + [13] * (m + 3))

    # ================= 9. Stratégies =================
    ws = wb.create_sheet(S9)
    _titre(ws, "Étape 9 · Comparaison des stratégies",
           "Mêmes actions, poids différents. Rendement, volatilité et Sharpe sont recalculés en formules à partir des poids.")
    _entete(ws, 4, 1, ["Stratégie"] + codes_sel + ["Rendement", "Volatilité", "Sharpe", "VaR 95 % (€)", "Remarque"])
    cr, cv, cs = L(m + 2), L(m + 3), L(m + 4)
    sov = f"{q(S8)}!$B$5:${der_col}$5"
    sovcov = f"{q(S8)}!{cov}"
    s0 = 5
    for i, s in enumerate(p["strategies"], s0):
        _ecrire(ws, i, 1, s["nom"], F_GRAS if s["cle"] == p["strategie_cle"] else F_NORMAL)
        if not s["possible"]:
            _ecrire(ws, i, 2, "Impossible : " + s.get("raison", ""), F_NOTE)
            continue
        w = f"$B{i}:${der_col}{i}"
        for j, s_ in enumerate(sel, 2):
            _ecrire(ws, i, j, round(float(s["poids"][s_]), 6), fmt=PCT)
        _ecrire(ws, i, m + 2, f"=SUMPRODUCT({w},{sov})", fmt=PCT)
        _ecrire(ws, i, m + 3, f"=SQRT(SUMPRODUCT(MMULT({w},{sovcov}),{w}))", fmt=PCT)
        _ecrire(ws, i, m + 4, f"=({cr}{i}-TauxSansRisque)/{cv}{i}", fmt=NUM2)
        _ecrire(ws, i, m + 5, round(float(s["var_euros"]), 2), fmt=EUR)
        rem = ("Mêmes poids que la recommandée" if s.get("identique")
               else f"Dominée par « {s['dominee_par']} »" if s.get("dominee_par") else "")
        _ecrire(ws, i, m + 6, rem, F_NOTE)
        if s["cle"] == p["strategie_cle"]:
            for j in range(1, m + 6):
                ws.cell(row=i, column=j).fill = R_CLE
    s1 = s0 + len(p["strategies"]) - 1
    _ecrire(ws, s1 + 1, 1, nomi, F_GRAS, fill=R_GRIS)
    _ecrire(ws, s1 + 1, m + 2, f"={q(S5)}!{ci}4", fmt=PCT, fill=R_GRIS)
    _ecrire(ws, s1 + 1, m + 3, f"={q(S5)}!{ci}5", fmt=PCT, fill=R_GRIS)
    _ecrire(ws, s1 + 1, m + 4, f"={q(S5)}!{ci}6", fmt=NUM2, fill=R_GRIS)
    for i, t in enumerate([
            "Lecture :",
            "• Meilleur rapport rendement/risque (recommandée) : le Sharpe le plus élevé avec le plafond par action.",
            "• Risque minimal en battant l'indice : la volatilité la plus faible avec un rendement au moins égal à celui "
            "de l'indice (méthode du TP).",
            "• Équipondérée : même poids partout, sans optimisation (témoin).",
            "VaR en euros : calculée par l'application sur les rendements quotidiens de chaque stratégie (valeurs)."],
            s1 + 3):
        _ecrire(ws, i, 1, t, F_GRAS if t == "Lecture :" else F_NOTE)
    ch = _propre(BarChart(), "Ratio de Sharpe par stratégie", y="Sharpe")
    ch.type, ch.legend = "col", None
    ch.add_data(Reference(ws, min_col=m + 4, min_row=s0, max_row=s1 + 1), titles_from_data=False)
    ch.set_categories(Reference(ws, min_col=1, min_row=s0, max_row=s1 + 1))
    ch.series[0].graphicalProperties.solidFill = "2155E6"
    ch.dataLabels = _etiquettes(val=True)
    ch.y_axis.number_format = "0.00"
    ch.height, ch.width = 7.5, 16
    ws.add_chart(ch, f"A{s1 + 10}")
    _largeurs(ws, [44] + [12] * m + [12, 12, 10, 14, 34])

    # ================= 10. Frontière efficiente =================
    ws = wb.create_sheet(S10)
    _titre(ws, "Étape 10 · Frontière efficiente de Markowitz",
           "Pour chaque rendement visé, la volatilité la plus faible possible avec les actions retenues et le plafond "
           "(points calculés par l'application).")
    _entete(ws, 4, 1, ["Volatilité", "Rendement"])
    fr = p["frontiere"]
    for i, pt in enumerate(fr, 5):
        _ecrire(ws, i, 1, round(float(pt["Volatilité"]), 6), fmt=PCT)
        _ecrire(ws, i, 2, round(float(pt["Rendement"]), 6), fmt=PCT)
    f1 = 4 + len(fr)
    _entete(ws, 4, 4, ["Action", "Volatilité", "Rendement"])
    for i, k in enumerate(ks, 5):
        _ecrire(ws, i, 4, codes[k])
        _ecrire(ws, i, 5, f"={q(S5)}!{L(3 + k)}5", fmt=PCT)
        _ecrire(ws, i, 6, f"={q(S5)}!{L(3 + k)}4", fmt=PCT)
    t0 = 5 + m + 2
    _entete(ws, t0, 4, ["Stratégie / indice", "Volatilité", "Rendement"])
    lignes_strat = [i for i, s in enumerate(p["strategies"], s0) if s["possible"]]
    for i, si in enumerate(lignes_strat, t0 + 1):
        _ecrire(ws, i, 4, f"={q(S9)}!A{si}")
        _ecrire(ws, i, 5, f"={q(S9)}!{cv}{si}", fmt=PCT)
        _ecrire(ws, i, 6, f"={q(S9)}!{cr}{si}", fmt=PCT)
    ti = t0 + 1 + len(lignes_strat)
    _ecrire(ws, ti, 4, nomi, fill=R_GRIS)
    _ecrire(ws, ti, 5, f"={q(S5)}!{ci}5", fmt=PCT, fill=R_GRIS)
    _ecrire(ws, ti, 6, f"={q(S5)}!{ci}4", fmt=PCT, fill=R_GRIS)
    ch = _propre(ScatterChart(), "Rendement en fonction du risque", x="Volatilité annualisée", y="Rendement annualisé")
    ch.style = 13
    s_fr = Series(Reference(ws, min_col=2, min_row=5, max_row=f1), Reference(ws, min_col=1, min_row=5, max_row=f1),
                  title="Frontière efficiente")
    s_fr.marker.symbol = "none"
    s_fr.graphicalProperties.line.solidFill = NAVY
    s_fr.graphicalProperties.line.width = 28000
    s_fr.smooth = False
    s_ac = Series(Reference(ws, min_col=6, min_row=5, max_row=4 + m), Reference(ws, min_col=5, min_row=5, max_row=4 + m),
                  title="Actions retenues")
    s_st = Series(Reference(ws, min_col=6, min_row=t0 + 1, max_row=ti - 1),
                  Reference(ws, min_col=5, min_row=t0 + 1, max_row=ti - 1), title="Stratégies")
    s_ix = Series(Reference(ws, min_col=6, min_row=ti, max_row=ti), Reference(ws, min_col=5, min_row=ti, max_row=ti),
                  title=nomi)
    for s_, coul, sym in [(s_ac, "9DB4E8", "circle"), (s_st, "0B8A4E", "diamond"), (s_ix, "64748B", "square")]:
        s_.marker.symbol, s_.marker.size = sym, 8
        s_.marker.graphicalProperties.solidFill = coul
        s_.marker.graphicalProperties.line.solidFill = coul
        s_.graphicalProperties.line.noFill = True
    for s_ in (s_fr, s_ac, s_st, s_ix):
        ch.series.append(s_)
    ch.x_axis.number_format = ch.y_axis.number_format = "0%"
    ch.height, ch.width = 10, 18
    ws.add_chart(ch, "H4")
    _largeurs(ws, [12, 12, 3, 40, 12, 12])

    # ================= 11. Face à l'indice =================
    ws = wb.create_sheet(S11)
    _titre(ws, f"Étape 11 · Le portefeuille jour par jour face au {nomi}",
           f"Rendement quotidien du portefeuille = somme des poids de l'onglet {S8} × rendements des actions.")
    _entete(ws, 3, 1, ["Date", "Portefeuille", nomi, "Écart", "100 € portefeuille", f"100 € {nomi}"])
    _ecrire(ws, 4, 1, f"={q(S3)}!A2", fmt=DATE)
    _ecrire(ws, 4, 5, 100, fmt="0.00")
    _ecrire(ws, 4, 6, 100, fmt="0.00")
    d0, d1 = 5, der + 2                          # ligne i ici ↔ ligne i − 2 de 4. Rendements
    for i in range(d0, d1 + 1):
        rr = i - 2
        somme = "+".join(f"{q(S8)}!${L(2 + j)}$4*{q(S4)}!{L(2 + k)}{rr}" for j, k in enumerate(ks))
        ws.cell(row=i, column=1, value=f"={q(S4)}!A{rr}").number_format = DATE
        ws.cell(row=i, column=2, value=f"={somme}").number_format = PCT2
        ws.cell(row=i, column=3, value=f"={q(S4)}!{L(col_ind_r)}{rr}").number_format = PCT2
        ws.cell(row=i, column=4, value=f"=B{i}-C{i}").number_format = PCT2
        ws.cell(row=i, column=5, value=f"=E{i - 1}*(1+B{i})").number_format = "0.00"
        ws.cell(row=i, column=6, value=f"=F{i - 1}*(1+C{i})").number_format = "0.00"
    B, Cc, D = f"B{d0}:B{d1}", f"C{d0}:C{d1}", f"D{d0}:D{d1}"
    ind_res = [("Rendement annualisé du portefeuille", f"=AVERAGE({B})*JoursAn", PCT),     # I4
               ("Volatilité du portefeuille", f"=STDEV({B})*SQRT(JoursAn)", PCT),           # I5
               ("Rendement annualisé de l'indice", f"=AVERAGE({Cc})*JoursAn", PCT),         # I6
               ("Volatilité de l'indice", f"=STDEV({Cc})*SQRT(JoursAn)", PCT),              # I7
               ("Tracking error", f"=STDEV({D})*SQRT(JoursAn)", PCT),                       # I8
               ("Surperformance annualisée", f"=AVERAGE({D})*JoursAn", PCT),                # I9
               ("Ratio d'information", "=I9/I8", NUM2),                                     # I10
               ("Bêta du portefeuille", f"=SLOPE({B},{Cc})", NUM2),                         # I11
               ("VaR 95 % à 1 jour (%)", f"=-SMALL({B},ROUNDUP(COUNT({B})*(1-NiveauVaR),0))", PCT2),  # I12
               ("VaR 95 % à 1 jour (€)", "=I12*Montant", EUR),                              # I13
               ("Valeur finale de 100 € (portefeuille)", f"=E{d1}", "0.00"),                # I14
               ("Valeur finale de 100 € (indice)", f"=F{d1}", "0.00"),                      # I15
               ("Indice battu ?", '=IF(I4>I6,"Oui","Non")', None),                          # I16
               ("VaR au-dessus de la perte maximale ?", '=IF(I13>PerteMax,"Oui : alerte","Non")', None)]  # I17
    for i, (lib, f, fmt) in enumerate(ind_res, 4):
        _ecrire(ws, i, 8, lib, F_GRAS)
        _ecrire(ws, i, 9, f, F_GRAS, fmt, R_CLE)
    ch = _propre(LineChart(), f"Évolution de 100 € : portefeuille contre {nomi}", y="Valeur (€)")
    ch.add_data(Reference(ws, min_col=5, max_col=6, min_row=3, max_row=d1), titles_from_data=True)
    ch.set_categories(Reference(ws, min_col=1, min_row=4, max_row=d1))
    ch.series[0].graphicalProperties.line.solidFill = "2155E6"
    ch.series[1].graphicalProperties.line.solidFill = "94A3B8"
    for s_ in ch.series:
        s_.graphicalProperties.line.width = 19000
        s_.smooth = False
    ch.x_axis.number_format = "mm/yyyy"
    ch.x_axis.tickLblSkip = max(1, N // 8)
    ch.x_axis.tickMarkSkip = max(1, N // 8)
    ch.height, ch.width = 9, 18
    ws.add_chart(ch, "H20")
    ws.freeze_panes = "A4"
    _largeurs(ws, [12, 13, 13, 11, 16, 16, 3, 38, 14])

    # ================= 12. Synthèse =================
    ws = wb.create_sheet(S12)
    ws["A1"] = f"Étape 12 · Proposition d'investissement : {p['nom']}"
    ws["A1"].font = Font(name=POLICE, size=15, bold=True, color=NAVY)
    ws["A2"] = (f"Enregistré le {p['enregistre_le']} · stratégie « {p['strategie_nom']} » · indice de référence : {nomi}. "
                "Les chiffres viennent des formules des autres onglets.")
    ws["A2"].font = F_NOTE
    _ecrire(ws, 4, 1, "Le parcours", F_SOUS)
    parcours = [("ISIN saisis (étape 1)", f"={q(S1)}!B{n_saisis}", "0"),
                ("ISIN acceptés (étape 1)", f"={q(S1)}!B{n_acceptes}", "0"),
                ("Combinaisons testées (étape 7)", len(combis), "0"),
                ("Actions retenues (étape 7)", f"{m} : {libelle(sel)}", None),
                ("Stratégie (étapes 8 et 9)", p["strategie_nom"], None)]
    for i, (lib, v, fmt) in enumerate(parcours, 5):
        _ecrire(ws, i, 1, lib, F_GRAS)
        _ecrire(ws, i, 2, v, fmt=fmt)
    r = 5 + len(parcours) + 1
    _entete(ws, r, 1, ["Action", "ISIN", "Poids", "Montant (€)", "Dernier cours (€)", "Nombre d'actions"])
    p0 = r + 1
    for i, k in enumerate(ks, p0):
        _ecrire(ws, i, 1, toutes[k]["nom"])
        _ecrire(ws, i, 2, toutes[k]["isin"])
        _ecrire(ws, i, 3, f"={q(S8)}!{L(2 + i - p0)}4", fmt=PCT)
        _ecrire(ws, i, 4, f"=C{i}*Montant", fmt=EUR)
        _ecrire(ws, i, 5, f"={q(S3)}!{L(2 + k)}{der}", fmt="#,##0.00")
        _ecrire(ws, i, 6, f"=ROUNDDOWN(D{i}/E{i},0)", fmt="0")
    p1 = p0 + m - 1
    _ecrire(ws, p1 + 1, 1, "Total", F_GRAS)
    _ecrire(ws, p1 + 1, 3, f"=SUM(C{p0}:C{p1})", F_GRAS, PCT)
    _ecrire(ws, p1 + 1, 4, f"=SUMPRODUCT(E{p0}:E{p1},F{p0}:F{p1})", F_GRAS, EUR)
    _ecrire(ws, p1 + 1, 5, "investis en actions entières", F_NOTE)
    r = p1 + 3
    _entete(ws, r, 1, ["Indicateur", "Portefeuille", nomi])
    synth = [("Rendement annualisé", f"={q(S8)}!B9", f"={q(S11)}!I6", PCT),
             ("Volatilité", f"={q(S8)}!B10", f"={q(S11)}!I7", PCT),
             ("Ratio de Sharpe", f"={q(S8)}!B11", f"=({q(S11)}!I6-TauxSansRisque)/{q(S11)}!I7", NUM2),
             ("VaR 95 % à 1 jour (€)", f"={q(S11)}!I13", None, EUR),
             ("Tracking error", f"={q(S11)}!I8", None, PCT),
             ("Ratio d'information", f"={q(S11)}!I10", None, NUM2),
             ("Bêta", f"={q(S8)}!B13", None, NUM2),
             ("Alpha de Jensen", f"={q(S8)}!B15", None, PCT),
             ("Valeur atteinte par le montant investi", f"=Montant*{q(S11)}!I14/100", f"=Montant*{q(S11)}!I15/100", EUR),
             ("Indice battu ?", f"={q(S11)}!I16", None, None),
             ("VaR au-dessus de la perte maximale ?", f"={q(S11)}!I17", None, None)]
    for i, (lib, fp, fi, fmt) in enumerate(synth, r + 1):
        _ecrire(ws, i, 1, lib, F_GRAS)
        _ecrire(ws, i, 2, fp, F_GRAS, fmt, R_CLE)
        if fi:
            _ecrire(ws, i, 3, fi, fmt=fmt)
    r2 = r + len(synth) + 2
    _ecrire(ws, r2, 1, f'=IF({q(S11)}!I16="Oui","Le portefeuille a fait mieux que l\'indice sur la période.",'
                       f'"Le portefeuille a fait moins bien que l\'indice sur la période.")', F_GRAS)
    _ecrire(ws, r2 + 1, 1, "Les jours retenus sont ceux où toutes les actions acceptées et l'indice cotent : de petits "
                           "écarts avec l'application sont possibles.", F_NOTE)
    _ecrire(ws, r2 + 2, 1, "Simulation sur les cours passés, hors frais et impôts. Les performances passées ne préjugent "
                           "pas des performances futures.", F_NOTE)
    ch = _propre(PieChart(), "Répartition du portefeuille")
    ch.add_data(Reference(ws, min_col=3, min_row=p0, max_row=p1), titles_from_data=False)
    ch.set_categories(Reference(ws, min_col=1, min_row=p0, max_row=p1))
    ch.dataLabels = _etiquettes(pct=True)
    ch.height, ch.width = 8, 11
    ws.add_chart(ch, "H4")
    _largeurs(ws, [40, 40, 14, 16, 16, 16])

    # ================= Méthode =================
    ws = wb.create_sheet(S13)
    _titre(ws, "Méthode et justification", "D'après le cours de gestion de portefeuille.")
    texte = [
        ("1. Les données", True),
        (f"Cours de clôture quotidiens ajustés sur {p['annees']} ans, Yahoo Finance, convertis en euros ; "
         "seuls les jours où toutes les places cotent sont gardés.", False),
        ("2. Le contrôle des ISIN", True),
        ("6 contrôles : format, présence sur Yahoo, type action, pays développé du MSCI World, historique, doublons.", False),
        ("3. Les statistiques", True),
        ("Rendement = moyenne des rendements quotidiens × 252 ; volatilité = écart-type × √252 ; "
         "Sharpe = (rendement − Rf) ÷ volatilité.", False),
        ("4. La théorie de Markowitz", True),
        ("Rendement du portefeuille = Σ poids × rendement ; volatilité = √(w Σ w), qui dépend des covariances : "
         "c'est l'effet de la diversification.", False),
        ("Frontière efficiente : pour chaque rendement, la volatilité la plus faible possible.", False),
        ("5. Le choix des actions", True),
        ("Toutes les combinaisons d'au moins 2 actions sont optimisées ; on garde la plus petite dont le meilleur "
         "Sharpe est à moins de 0,02 du meilleur possible.", False),
        ("6. L'optimisation", True),
        ("Recommandée : maximiser le Sharpe, sans vente à découvert, poids ≤ plafond. Comparaisons : risque minimal "
         "en battant l'indice (méthode du TP) et poids égaux.", False),
        ("7. Le MEDAF et les ratios", True),
        ("Bêta = Cov(R, indice) ÷ Var(indice) ; rentabilité MEDAF = Rf + β × (R indice − Rf) ; alpha de Jensen, "
         "Treynor, Sortino, tracking error, ratio d'information.", False),
        ("8. La VaR", True),
        ("Méthode historique du cours : la perte au rang n × 5 % arrondi au supérieur, en % puis × montant.", False),
        ("9. Limites", True),
        ("Calculs sur le passé ; répartition supposée constante ; hors frais et impôts ; pas un conseil en "
         "investissement personnalisé.", False)]
    for i, (t, titre) in enumerate(texte, 4):
        c = _ecrire(ws, i, 1, t, F_GRAS if titre else F_NORMAL)
        c.alignment = Alignment(wrap_text=True, vertical="top")
    _largeurs(ws, [120])

    # ================= Sommaire (premier onglet) =================
    ws = wb.create_sheet(S0, 0)
    ws["A1"] = f"Orivest · {p['nom']}"
    ws["A1"].font = Font(name=POLICE, size=15, bold=True, color=NAVY)
    ws["A2"] = ("Les onglets suivent l'ordre du travail, des ISIN saisis au portefeuille final. Cliquez sur un onglet "
                "pour y aller.")
    ws["A2"].font = F_NOTE
    _entete(ws, 4, 1, ["Étape", "Onglet", "Ce qu'on y fait"])
    etapes = [
        (S1, "L'état initial : tous les ISIN saisis par le client, acceptés ou refusés, et ses saisies"),
        (S2, "Le taux sans risque, le plafond, la VaR, le seuil de suggestion et l'indice de référence"),
        (S3, "Les cours quotidiens en euros de toutes les actions acceptées et de l'indice"),
        (S4, "Les rendements quotidiens, en formules"),
        (S5, "Rendement, volatilité, Sharpe, bêta, VaR, MEDAF, Jensen, Treynor, Sortino de chaque action"),
        (S6, "Les matrices de covariance et de corrélation"),
        (S7, "Toutes les combinaisons testées, le meilleur groupe de chaque taille et le choix des actions"),
        (S8, "Les poids des actions retenues, prêts pour le Solveur d'Excel"),
        (S9, "Les trois stratégies comparées"),
        (S10, "La frontière efficiente, les actions, les stratégies et l'indice sur un graphique"),
        (S11, "Le portefeuille jour par jour face à l'indice : 100 € investis, tracking error, VaR"),
        (S12, "Le résultat : répartition, nombre d'actions à acheter et indicateurs clés"),
        (S13, "Les formules et les limites"),
    ]
    for i, (onglet, txt) in enumerate(etapes, 5):
        _ecrire(ws, i, 1, i - 4 if onglet != S13 else "", F_GRAS, "0")
        c = _ecrire(ws, i, 2, onglet, F_LIEN)
        c.hyperlink = f"#{q(onglet)}!A1"
        _ecrire(ws, i, 3, txt)
    _ecrire(ws, 5 + len(etapes) + 1, 1, "Code couleur : bleu sur fond jaune = cases modifiables ; vert = résultats et "
                                        "choix retenus ; gris = indice de référence ; rouge = ISIN refusé.", F_NOTE)
    _largeurs(ws, [8, 22, 96])

    for w in wb.worksheets:
        w.sheet_view.showGridLines = w.title in (S3, S4, S11)
    wb.active = 0
    out = io.BytesIO()
    wb.save(out)
    return out.getvalue()