# Orivest

Application Streamlit de construction de portefeuille. L'utilisateur saisit librement des ISIN ; Orivest
vérifie chacun, récupère trois ans de cours sur Yahoo Finance, teste toutes les combinaisons, propose le
portefeuille le moins risqué pour un rendement élevé, et le compare à l'indice qui correspond à ses marchés.

## Lancer l'application sur son ordinateur

Il faut Python 3.11 ou plus récent.

```bash
pip install -r requirements.txt
streamlit run app.py
```

L'application s'ouvre dans le navigateur (http://localhost:8501).

**Mode démonstration** (secours si Yahoo ne répond pas, par exemple le jour de la soutenance) : il utilise
des cours Yahoo enregistrés le 25/11/2026 pour 10 actions françaises et l'ETF CAC 40.

```bash
ORIVEST_DEMO=1 streamlit run app.py          # Mac / Linux
set ORIVEST_DEMO=1 && streamlit run app.py   # Windows
```

## Mettre l'application en ligne (gratuit)

1. Créer un dépôt GitHub et y déposer tout le dossier.
2. Aller sur https://share.streamlit.io, se connecter avec GitHub.
3. « Create app » : choisir le dépôt, la branche, et le fichier `app.py`.
4. Le lien de l'application peut ensuite être partagé.

## Organisation du code

| Fichier | Rôle |
| --- | --- |
| `app.py` | Les 8 écrans : Saisie, Vos actions, Combinaisons, Notre proposition, Frontière, Face à l'indice, Actualités, Méthode |
| `orivest/isin.py` | Contrôle du format de l'ISIN (chiffre de contrôle) et choix de la place de cotation principale |
| `orivest/donnees.py` | Yahoo Finance : recherche par ISIN, cours ajustés, conversion en euros, les 6 contrôles |
| `orivest/calculs.py` | Statistiques, VaR (méthode du cours), Solveur (scipy SLSQP), combinaisons, stratégies, indice |
| `orivest/marches.py` | Les 23 pays du MSCI World, les places de cotation Yahoo, les indices de référence |
| `orivest/ui.py` | Couleurs, logo, formats français (21,8 %, 1 366 €) |
| `tests/` | Tests du moteur (ils retrouvent les chiffres validés dans notre fichier Excel) |

Lancer les tests : `python tests/test_moteur.py` et `python tests/test_isin.py`.

## À mettre à jour

- **Taux sans risque (€STR)** : dans le panneau « Paramètres » de l'application ; la date affichée est la
  constante `TAUX_DATE` en haut de `app.py`.
- **Grèce** : elle rejoint les pays développés du MSCI World en mai 2027 ; l'ajouter dans
  `PAYS_DEVELOPPES` (`orivest/marches.py`).
- **Codes Yahoo des indices** : dans `INDICES` (`orivest/marches.py`). Pour chaque indice, les codes sont
  essayés dans l'ordre et le premier qui répond est gardé.
