"""Identité visuelle d'Orivest Private Wealth : styles, logo, formats français, composants HTML et graphiques."""
import html
import math

import pandas as pd
import plotly.graph_objects as go

C = {
    "fond": "#F3F5F9", "surface": "#FFFFFF", "surface2": "#F7F9FC", "ligne": "#E4E9F1", "ligne2": "#CBD4E2",
    "texte": "#0B1B33", "gris": "#5A6A82", "pale": "#8794A8", "navy": "#0A2540", "navy2": "#13386A",
    "accent": "#2155E6", "accent_soft": "#EAF0FF", "teal": "#0E8C7E", "or": "#B08A4A", "orange": "#D9930D",
    "indice": "#8E9AAF", "pos": "#0B8A4E", "neg": "#D2382C", "warn": "#B26A00",
}
# Couleurs des actions, dans l'ordre (les 4 premières sont celles de l'Orivest d'origine)
SERIES = ["#2155E6", "#0E8C7E", "#D9930D", "#7C5CD6", "#13386A", "#C2417A", "#4C9AC9", "#6F8F2E", "#B08A4A", "#8E5A3C"]

LOGO = """<svg viewBox="0 0 40 40" width="40" height="40" aria-hidden="true"><defs>
<linearGradient id="og" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F8E7BC"/><stop offset=".55" stop-color="#D9B06A"/><stop offset="1" stop-color="#9C7A3C"/></linearGradient>
<linearGradient id="ob" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#13386A"/><stop offset="1" stop-color="#0A2540"/></linearGradient></defs>
<rect x=".5" y=".5" width="39" height="39" rx="11.5" fill="url(#ob)"/>
<path d="M27.3 13.2 A10 10 0 1 0 29.8 21.5" fill="none" stroke="url(#og)" stroke-width="3.4" stroke-linecap="round"/>
<path d="M14.5 24.5 L19.5 19.5 L22.5 22.5 L29.5 15.5" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="29.5" cy="15.5" r="2.4" fill="#FFFFFF"/></svg>"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Sora:wght@400;500;600;700&family=Manrope:wght@400;500;600;700;800&display=swap');
:root { --f-display:"Sora",system-ui,-apple-system,"Segoe UI",sans-serif; --f-body:"Manrope",system-ui,-apple-system,"Segoe UI",sans-serif; }
html, body, .stApp, .stApp p, .stApp li, .stApp label, .stApp input, .stApp textarea, .stApp button, .stApp td, .stApp th { font-family: var(--f-body); }

/* Fond clair imposé, même si l'ordinateur est en mode sombre */
.stApp, [data-testid="stAppViewContainer"], [data-testid="stMain"] { background:#F3F5F9 !important; color:#0B1B33 !important; }
[data-testid="stHeader"] { background:transparent !important; }
[data-testid="stHeader"] * { color:#0A2540 !important; }
[data-testid="stToolbarActions"], [data-testid="stMainMenu"], [data-testid="stAppDeployButton"] { display:none; }
.block-container { padding-top:1.6rem !important; padding-bottom:3rem !important; max-width:1320px; }
[data-testid="stMain"] h1, [data-testid="stMain"] h2, [data-testid="stMain"] h3 { font-family:var(--f-display) !important; color:#0A2540 !important; letter-spacing:-.02em; }
[data-testid="stMain"] [data-testid="stMarkdownContainer"] p, [data-testid="stMain"] [data-testid="stMarkdownContainer"] li { color:#0B1B33; }
[data-testid="stMain"] [data-testid="stCaptionContainer"], [data-testid="stMain"] [data-testid="stCaptionContainer"] * { color:#5A6A82 !important; }
[data-testid="stMain"] [data-testid="stWidgetLabel"], [data-testid="stMain"] [data-testid="stWidgetLabel"] * { color:#0B1B33 !important; font-weight:600; }
[data-testid="stMain"] [data-baseweb="input"], [data-testid="stMain"] [data-baseweb="base-input"], [data-testid="stMain"] [data-baseweb="textarea"],
[data-testid="stMain"] input, [data-testid="stMain"] textarea { background:#FFFFFF !important; color:#0B1B33 !important; -webkit-text-fill-color:#0B1B33; }
[data-testid="stMain"] [data-baseweb] { border-color:#CBD4E2; }
[data-testid="stMain"] [data-testid="stNumberInput"] button { background:#FFFFFF !important; color:#0B1B33 !important; }
[data-testid="stMain"] [data-testid="stNumberInput"] button svg { fill:#0B1B33 !important; }
[data-testid="stMain"] button[kind="secondary"] { background:#FFFFFF !important; color:#0A2540 !important; border:1px solid #CBD4E2 !important; border-radius:10px; font-weight:600; }
[data-testid="stMain"] button[kind="secondary"] * { color:#0A2540 !important; }
[data-testid="stMain"] button[kind="primary"] { background:#0A2540 !important; border-color:#0A2540 !important; color:#FFFFFF !important; border-radius:10px; font-weight:600; }
[data-testid="stMain"] button[kind="primary"] * { color:#FFFFFF !important; }
[data-testid="stMain"] [data-testid="stRadio"] label, [data-testid="stMain"] [data-testid="stRadio"] label * { color:#0B1B33 !important; }
[data-testid="stMain"] [data-testid="stRadio"] label > div:first-child { background:#FFFFFF !important; border:2px solid #CBD4E2 !important; }
[data-testid="stMain"] [data-testid="stRadio"] label > div:first-child > div { background:#FFFFFF !important; }
[data-testid="stMain"] [data-testid="stRadio"] label:has(input:checked) > div:first-child { background:#2155E6 !important; border-color:#2155E6 !important; }
[data-testid="stMain"] [data-testid="stButtonGroup"] button { background:#FFFFFF !important; border:1px solid #CBD4E2 !important; color:#5A6A82 !important; font-weight:600; }
[data-testid="stMain"] [data-testid="stButtonGroup"] button * { color:inherit !important; }
[data-testid="stMain"] [data-testid="stButtonGroup"] button[kind*="Active"], [data-testid="stMain"] [data-testid="stButtonGroup"] button[aria-checked="true"] { background:#EAF0FF !important; border-color:#2155E6 !important; color:#0A2540 !important; }
[data-testid="stMain"] [data-testid="stExpander"] details { background:#FFFFFF !important; border-color:#E4E9F1 !important; border-radius:14px; }
[data-testid="stMain"] [data-testid="stExpander"] summary, [data-testid="stMain"] [data-testid="stExpander"] summary * { color:#0A2540 !important; font-weight:600; }
[data-testid="stMain"] [data-testid="stPageLink"] a p { color:#2155E6 !important; font-weight:700; font-size:13px; }
[data-testid="stMain"] [data-testid="stSpinner"] * { color:#0B1B33 !important; }
[data-testid="stMain"] [data-testid="stDownloadButton"] button { background:#0A2540 !important; border:1px solid #0A2540 !important; border-radius:10px; }
[data-testid="stMain"] [data-testid="stDownloadButton"] button * { color:#FFFFFF !important; font-weight:600; }
[data-testid="stMain"] button:disabled, [data-testid="stMain"] button:disabled * { opacity:.55; }

/* Barre latérale blanche, comme l'Orivest d'origine */
[data-testid="stSidebar"] { background:#FFFFFF !important; border-right:1px solid #E4E9F1; }
[data-testid="stSidebar"] > div:first-child { background:#FFFFFF !important; }
[data-testid="stSidebar"] * { color:#5A6A82; }
[data-testid="stSidebarHeader"] { padding-bottom:0; }
[data-testid="stSidebarUserContent"] { padding-top:0 !important; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a { padding:9px 14px; border-radius:9px; position:relative; }
[data-testid="stSidebar"] [data-testid="stPageLink"] a:hover { background:#F7F9FC; }
[data-testid="stSidebar"] [data-testid="stPageLink"] p { color:#5A6A82 !important; font-weight:600; font-size:13.5px; }
[data-testid="stSidebar"] .st-key-nav_actif a { background:#EAF0FF !important; box-shadow: inset 3px 0 0 #2155E6; }
[data-testid="stSidebar"] .st-key-nav_actif p { color:#0A2540 !important; }
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.15rem; }
[data-testid="stSidebar"] [data-testid="stExpander"] details { background:#FFFFFF !important; border:1px solid #CBD4E2 !important; border-radius:12px; }
[data-testid="stSidebar"] [data-testid="stExpander"] summary * { color:#0A2540 !important; font-weight:600; }
[data-testid="stSidebar"] input { background:#FFFFFF !important; color:#0B1B33 !important; -webkit-text-fill-color:#0B1B33; }
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] * { color:#0B1B33 !important; }
.ov-brand { display:flex; align-items:center; gap:12px; padding:2px 6px 18px; }
.ov-brand .wm { font:600 17px var(--f-display); letter-spacing:.26em; color:#0A2540 !important; line-height:1; }
.ov-brand small { display:block; font:700 9.5px var(--f-body); letter-spacing:.24em; color:#B08A4A !important; margin-top:6px; }
.ov-navlbl { font-size:10px; font-weight:700; letter-spacing:.2em; text-transform:uppercase; color:#8794A8 !important; padding:6px 14px 0; margin-bottom:12px; }
.ov-side { margin:18px 0 14px; border-radius:12px; padding:16px;
  background:linear-gradient(135deg,#0A2540 0%,#13386A 100%); border:1px solid #0A2540; }
.ov-side .l { font-size:10px; font-weight:700; letter-spacing:.2em; text-transform:uppercase; color:#E3C88F !important; }
.ov-side .v { font:600 18px/1.25 var(--f-display); color:#FFFFFF !important; margin-top:6px; letter-spacing:-.01em; }
.ov-side .s { font-size:12px; color:#A9B8D0 !important; margin-top:6px; }

/* En-tête de page */
.ov-top { display:flex; flex-wrap:wrap; gap:14px; align-items:flex-start; justify-content:space-between; margin-bottom:6px; }
.ov-crumb { font-size:13px; color:#5A6A82; }
.ov-crumb b { color:#0A2540; font-weight:700; }
.ov-meta { color:#5A6A82; font-size:12px; margin-top:6px; display:flex; gap:10px; flex-wrap:wrap; align-items:center; }
.ov-title { font:600 26px var(--f-display); color:#0A2540; letter-spacing:-.025em; margin:10px 0 2px; }
.ov-lead, [data-testid="stMarkdownContainer"] p.ov-lead { color:#5A6A82 !important; font-size:14px !important; max-width:78ch; margin:2px 0 8px !important; line-height:1.5 !important; }

/* Bandeau bleu nuit */
.st-key-hero { padding:26px 28px 20px !important; border-radius:14px; color:#FFFFFF;
  background:radial-gradient(700px 300px at 85% 0%,rgba(33,85,230,.45),transparent 65%),linear-gradient(135deg,#0A2540 0%,#0F2E55 55%,#13386A 100%);
  box-shadow:0 18px 40px -22px rgba(10,37,64,.6); }
.st-key-hero * { color:#FFFFFF; }
.ov-eyebrow { font-size:11px; font-weight:700; letter-spacing:.2em; text-transform:uppercase; color:#A9B8D0 !important; }
.ov-big { font:600 clamp(36px,5.4vw,54px)/1.05 var(--f-display); letter-spacing:-.035em; margin-top:8px; font-variant-numeric:tabular-nums; color:#FFFFFF !important; }
.ov-hsub { color:#A9B8D0 !important; font-size:13px; margin-top:8px; max-width:62ch; line-height:1.5; }
.ov-chips { display:flex; gap:8px; flex-wrap:wrap; align-items:center; margin-top:12px; }
.ov-chip { display:inline-flex; align-items:center; gap:6px; padding:5px 11px; border-radius:999px; font-size:12.5px; font-weight:700; font-variant-numeric:tabular-nums; }
.ov-chip.up { background:rgba(52,211,153,.16); color:#6EE7B7 !important; }
.ov-chip.down { background:rgba(248,113,113,.18); color:#FCA5A5 !important; }
.ov-chip.ghost { background:rgba(255,255,255,.08); border:1px solid rgba(255,255,255,.18); color:#FFFFFF !important; }
.ov-chip .t-up { color:#6EE7B7 !important; } .ov-chip .t-down { color:#FCA5A5 !important; }
.ov-hright { display:flex; flex-direction:column; gap:12px; align-items:flex-end; }
.ov-tag { display:inline-flex; gap:8px; align-items:center; padding:5px 12px; border-radius:999px; background:rgba(255,255,255,.10); border:1px solid rgba(255,255,255,.18); font-size:12.5px; font-weight:700; }
.ov-tag b { color:#E3C88F !important; }
.ov-legend { display:flex; gap:16px; font-size:12px; color:#A9B8D0 !important; align-items:center; flex-wrap:wrap; justify-content:flex-end; }
.ov-legend span { color:#A9B8D0 !important; }
.ov-legend i { display:inline-block; width:18px; height:3px; border-radius:2px; margin-right:6px; vertical-align:middle; }
.ov-hfoot { display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); margin-top:4px; padding-top:16px; border-top:1px solid rgba(255,255,255,.12); }
.ov-hfoot > div { padding:0 18px; border-left:1px solid rgba(255,255,255,.12); min-width:0; }
.ov-hfoot > div:first-child { border-left:0; padding-left:0; }
.ov-hfoot .k { font-size:11.5px; color:#A9B8D0 !important; font-weight:600; }
.ov-hfoot .v { font:600 16px var(--f-display); margin-top:4px; overflow-wrap:anywhere; color:#FFFFFF !important; }

/* Cartes : espace régulier entre les blocs */
[data-testid="stMain"] [data-testid="stVerticalBlock"] { row-gap:18px; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] { column-gap:18px; row-gap:18px; }
.st-key-hero { margin-bottom:4px; }
[class*="st-key-card"] [data-testid="stVerticalBlock"] { row-gap:10px; }
/* Pied de carte : quand une carte est étirée à la hauteur de sa voisine, son dernier bloc (boutons de choix,
   légende, chiffres clés) descend en bas de la carte au lieu de laisser un vide dessous. */
[class*="st-key-card"] > :last-child { margin-top:auto; }
/* Carte Répartition : quand elle est étirée, l'anneau se centre dans l'espace libre au lieu de laisser un vide. */
.st-key-card_rep > [data-testid="stElementContainer"]:has([data-testid="stPlotlyChart"]) { flex:1 1 auto !important; height:auto !important; display:flex; flex-direction:column; justify-content:center; }
.st-key-card_rep [data-testid="stFullScreenFrame"] { margin-top:auto; margin-bottom:auto; }
/* Carte Stratégies : quand elle est étirée, le tableau s'allonge (lignes plus hautes) au lieu de laisser un vide. */
.st-key-card_strat > [data-testid="stElementContainer"]:has(.ov-table) { flex:1 1 auto !important; display:flex; flex-direction:column; }
.st-key-card_strat > [data-testid="stElementContainer"]:has(.ov-table) > [data-testid="stMarkdown"],
.st-key-card_strat > [data-testid="stElementContainer"]:has(.ov-table) [data-testid="stMarkdownContainer"],
.st-key-card_strat > [data-testid="stElementContainer"]:has(.ov-table) > [data-testid="stMarkdown"] > div,
.st-key-card_strat .ov-scroll { flex:1 1 auto; display:flex; flex-direction:column; }
.st-key-card_strat .ov-table { flex:1 1 auto; height:100%; }
.st-key-card_strat .ov-table thead tr { height:1px; }
/* Deux cartes côte à côte : même hauteur */
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> [class*="st-key-card"]):last-child { flex:1 1 auto; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [class*="st-key-card"] { height:100%; }
/* Barre latérale : la carte « Objectif du client » en bas, comme l'Orivest d'origine */
[data-testid="stSidebarContent"] { display:flex; flex-direction:column; }
[data-testid="stSidebarUserContent"] { flex:1 1 auto; display:flex; flex-direction:column; padding-bottom:22px !important; }
[data-testid="stSidebarUserContent"] > div { flex:1 1 auto; display:flex; flex-direction:column; }
[data-testid="stSidebarUserContent"] > div > [data-testid="stVerticalBlock"] { flex:1 1 auto; }
[data-testid="stSidebarUserContent"] [data-testid="stLayoutWrapper"]:has(> .st-key-side_bas) { margin-top:auto; padding-top:22px; }
.st-key-side_bas .ov-side { margin:0; }
/* Cartes */
[class*="st-key-card"] { background:#FFFFFF; border:1px solid #E4E9F1; border-radius:14px; padding:20px 22px !important;
  box-shadow:0 1px 2px rgba(11,27,51,.04),0 6px 20px -12px rgba(11,27,51,.10); }
.ov-h3 { font:600 14px var(--f-display); color:#0A2540; letter-spacing:-.005em; display:flex; justify-content:space-between; gap:8px; align-items:baseline; margin-bottom:6px; }
.ov-h3 small { font:500 12px var(--f-body); color:#5A6A82; }
.ov-kpis { display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:16px; margin:8px 0 20px; }
.ov-kpi { background:#FFFFFF; border:1px solid #E4E9F1; border-radius:14px; padding:18px 18px 14px; min-width:0;
  box-shadow:0 1px 2px rgba(11,27,51,.04),0 6px 20px -12px rgba(11,27,51,.10); }
.ov-kpi { border-top:4px solid #2155E6 !important; }
.ov-kpi.bon { border-top-color:#0B8A4E !important; }
.ov-kpi.moyen { border-top-color:#E8A317 !important; }
.ov-kpi.alerte { border-top-color:#E5484D !important; }
.ov-kpi.info { border-top-color:#2155E6 !important; }
.ov-kleg { display:flex; flex-wrap:wrap; gap:6px 18px; font-size:12px; color:#5A6A82; margin:-10px 0 18px; }
.ov-kleg span { display:inline-flex; align-items:center; gap:7px; }
.ov-kleg i { display:inline-block; width:18px; height:4px; border-radius:2px; }
.ov-kleg i.bon { background:#0B8A4E; } .ov-kleg i.moyen { background:#E8A317; } .ov-kleg i.alerte { background:#E5484D; } .ov-kleg i.info { background:#2155E6; }
.ov-kpi .top { display:flex; justify-content:space-between; align-items:center; gap:8px; }
.ov-kpi .k { font-size:12px; font-weight:600; color:#5A6A82; }
.ov-kpi .v { font:600 29px var(--f-display); letter-spacing:-.03em; margin:8px 0 2px; font-variant-numeric:tabular-nums; color:#0A2540; }
.ov-kpi .c { font-size:12.5px; color:#5A6A82; font-variant-numeric:tabular-nums; }
.ov-kpi .x { font-size:12px; color:#8794A8; margin-top:8px; line-height:1.4; }
.ov-tip { position:relative; display:inline-flex; align-items:center; justify-content:center; width:15px; height:15px;
  margin-left:7px; border-radius:50%; border:1px solid #B9C4D6; color:#7A879B; font:600 10px/1 Georgia, serif;
  font-style:italic; cursor:help; vertical-align:middle; flex:none; outline:none; }
.ov-tip:hover, .ov-tip:focus { border-color:#2155E6; color:#2155E6; }
.ov-tip .ov-bulle { display:none; position:absolute; z-index:50; top:calc(100% + 8px); left:50%; transform:translateX(-50%);
  width:max-content; max-width:280px; padding:9px 11px; border-radius:9px; background:#0A2540; color:#FFFFFF;
  font:400 12.5px/1.45 var(--f-body); font-style:normal; letter-spacing:0; text-transform:none;
  text-align:left; white-space:normal; box-shadow:0 8px 24px rgba(10,37,64,.18); }
.ov-tip:hover .ov-bulle, .ov-tip:focus .ov-bulle { display:block; }
.ov-kpi .top .ov-tip .ov-bulle { left:auto; right:-8px; transform:none; }
.ov-h3 .ov-tip .ov-bulle, .ov-title .ov-tip .ov-bulle { left:-8px; transform:none; }
.ov-title .ov-tip { width:18px; height:18px; font-size:12px; margin-left:10px; }
.ov-dot { width:8px; height:8px; border-radius:50%; display:inline-block; }
.ov-dot.up { background:#0B8A4E; } .ov-dot.down { background:#B26A00; }
.ov-note { padding:10px 12px; border-radius:10px; font-size:12.5px; line-height:1.5; border:1px solid transparent; margin:4px 0 8px; }
.ov-note.info { background:#EAF0FF; color:#13386A; border-color:#CFDCFF; }
.ov-note.warn { background:#FFF3DF; color:#6B4300; border-color:#F3DDB0; }
.ov-note.neg { background:#FCEBE9; color:#8E1F16; border-color:#F4C9C4; }
.ov-note.ok { background:#E5F5EC; color:#0A5C35; border-color:#BFE6CF; }
.ov-small, [data-testid="stMarkdownContainer"] p.ov-small, [data-testid="stMarkdownContainer"] ul.ov-small li { font-size:12.5px !important; color:#5A6A82 !important; line-height:1.5 !important; }
.ov-stats { display:grid; grid-template-columns:repeat(3,minmax(0,1fr)); gap:10px 16px; margin-top:10px; padding-top:12px; border-top:1px solid #EEF2F8; }
.ov-stats span { display:block; font-size:11.5px; color:#8794A8; line-height:1.3; }
.ov-stats b { display:block; font:600 14px var(--f-display); color:#0A2540; margin-top:3px; font-variant-numeric:tabular-nums; }
@media (max-width:800px) { .ov-stats { grid-template-columns:minmax(0,1fr); } }
.ov-mini { font-size:11.5px; color:#8794A8; }
.ov-kv { display:grid; grid-template-columns:minmax(0,1fr) auto; gap:7px 14px; font-size:13px; }
.ov-kv span { color:#5A6A82; } .ov-kv b { color:#0A2540; font-variant-numeric:tabular-nums; text-align:right; }
.st-key-card_choix .ov-kv { grid-template-columns:minmax(118px,1fr) minmax(0,1.25fr); }
.st-key-card_choix .ov-kv b { overflow-wrap:anywhere; }
.st-key-card_choix .ov-prof { font-size:18px; }
.ov-prof { font:600 21px/1.25 var(--f-display); color:#0A2540; letter-spacing:-.02em; margin:2px 0 12px; }
.ov-fig { font:600 26px var(--f-display); letter-spacing:-.02em; color:#0A2540; font-variant-numeric:tabular-nums; }
.ov-lg { display:flex; align-items:center; justify-content:space-between; gap:10px; padding:9px 0 3px; font-size:13px; }
.ov-lg .nm { display:flex; align-items:center; gap:9px; min-width:0; color:#0B1B33; }
.ov-lg i { width:10px; height:10px; border-radius:3px; display:inline-block; flex:none; }
.ov-lg b { color:#0A2540; font-variant-numeric:tabular-nums; white-space:nowrap; }
.ov-bar { height:4px; border-radius:3px; background:#EEF2F8; overflow:hidden; } .ov-bar span { display:block; height:100%; border-radius:3px; }
.ov-legend2 { display:flex; flex-wrap:wrap; gap:6px 16px; font-size:12px; color:#5A6A82; margin-top:4px; }
.ov-legend2 span { display:inline-flex; align-items:center; gap:7px; }
.ov-legend2 i { display:inline-block; width:10px; height:10px; border-radius:50%; }
.ov-legend2 i.sq { border-radius:2px; } .ov-legend2 i.ln { width:18px; height:3px; border-radius:2px; }
.ov-legend2 i.dash { width:18px; height:0; border-top:2px dashed #8794A8; border-radius:0; }
.ov-why { display:grid; grid-template-columns:repeat(auto-fit,minmax(210px,1fr)); gap:12px; }
.ov-whyc { background:#F7F9FC; border:1px solid #E4E9F1; border-radius:14px; padding:16px 18px; min-width:0; }
.ov-tk { display:inline-block; font-size:11px; font-weight:800; letter-spacing:.04em; padding:3px 8px; border-radius:6px; background:#EAF0FF; color:#1A44B8; }
.ov-foot { font-size:12px; color:#8794A8; margin-top:14px; line-height:1.5; }

/* Tableaux */
.ov-scroll { overflow-x:auto; }
.ov-table { width:100%; border-collapse:collapse; font-size:13px; background:#FFFFFF; border:none !important; }
.ov-table th { text-align:left; font-size:11px; font-weight:700; letter-spacing:.07em; text-transform:uppercase; color:#8794A8 !important;
  padding:9px 10px; border:none !important; border-bottom:1px solid #E4E9F1 !important; white-space:nowrap; background:#F7F9FC !important; }
.ov-table td { padding:11px 10px; border:none !important; border-bottom:1px solid #E4E9F1 !important; color:#0B1B33 !important;
  font-variant-numeric:tabular-nums; vertical-align:middle; background:#FFFFFF; }
.ov-table tr:last-child td { border-bottom:0 !important; }
.ov-table tr.rec td { background:#EAF0FF; }
.ov-table tr.rec td:first-child { box-shadow:inset 3px 0 0 #2155E6; }
.ov-table td.n, .ov-table th.n { text-align:right; }
.ov-table td b { color:#0A2540; }
.ov-pill { display:inline-flex; align-items:center; gap:6px; font-size:11.5px; font-weight:700; padding:3px 10px; border-radius:999px; background:#EEF2F8; color:#0A2540 !important; white-space:nowrap; }
.ov-pill.pos { background:#E5F5EC; color:#0B8A4E !important; }
.ov-pill.neg { background:#FCEBE9; color:#D2382C !important; }
.ov-pill.calm { background:#EAF0FF; color:#1A44B8 !important; }
.ov-wbar { display:flex; height:8px; border-radius:5px; overflow:hidden; background:#EEF2F8; min-width:84px; }
.st-key-card_strat .ov-table th { font-size:10.5px; }
.st-key-card_strat .ov-table td { padding:10px 8px; }

.st-key-card_compare .ov-table td:nth-child(8) { white-space:nowrap; }
.ov-cell b { color:#0A2540; } .ov-cell .ov-pill { margin-left:6px; vertical-align:1px; }
.ov-wbar span { display:block; height:100%; }
.ov-pillsrc { display:inline-flex; font-size:11.5px; font-weight:700; padding:3px 10px; border-radius:999px; background:#E5F5EC; color:#0B8A4E !important; }
.ov-pillsrc.warn { background:#FFF3DF; color:#B26A00 !important; }

@media (max-width:1180px) { .ov-kpis { grid-template-columns:repeat(3,minmax(0,1fr)); } }
@media (max-width:800px) { .ov-kpis { grid-template-columns:minmax(0,1fr); } .ov-hfoot { grid-template-columns:repeat(2,minmax(0,1fr)); row-gap:12px; }
  .ov-hfoot > div:nth-child(3) { border-left:0; padding-left:0; } .ov-hright { align-items:flex-start; } }
footer { visibility:hidden; }
</style>
"""

NBSP = " "


def e(x):
    return html.escape(str(x))


def pct(x, d=1, signe=False):
    if x is None or x != x:
        return "–"
    s = f"{x * 100:+.{d}f}" if signe else f"{x * 100:.{d}f}"
    return s.replace(".", ",").replace("-", "−") + NBSP + "%"


def num(x, d=2, signe=False):
    if x is None or x != x:
        return "–"
    s = f"{x:+.{d}f}" if signe else f"{x:.{d}f}"
    return s.replace(".", ",").replace("-", "−")


def eur(x, d=0):
    if x is None or x != x:
        return "–"
    s = f"{x:,.{d}f}".replace(",", NBSP).replace(".", ",").replace("-", "−")
    return s + NBSP + "€"


def html_brut(v):
    return isinstance(v, str) and v.startswith('<span class="ov-')


def table(entetes, lignes, num_cols=(), classes_lignes=None, gras_premiere=False):
    """Tableau HTML ; les cellules sont échappées, sauf les petits éléments Orivest (pastilles, barres)."""
    def cell(v, i):
        if v is None:
            return ""
        if html_brut(v):
            return v
        t = e(v)
        return f"<b>{t}</b>" if gras_premiere and i == 0 else t
    th = "".join(f'<th class="{"n" if i in num_cols else ""}">{e(h)}</th>' for i, h in enumerate(entetes))
    trs = []
    for k, ligne in enumerate(lignes):
        cl = (classes_lignes or {}).get(k, "")
        tds = "".join(f'<td class="{"n" if i in num_cols else ""}">{cell(v, i)}</td>' for i, v in enumerate(ligne))
        trs.append(f'<tr class="{cl}">{tds}</tr>')
    return (f'<div class="ov-scroll"><table class="ov-table"><thead><tr>{th}</tr></thead>'
            f'<tbody>{"".join(trs)}</tbody></table></div>')


def pill(texte, genre=""):
    return f'<span class="ov-pill {genre}">{e(texte)}</span>'


def wbar(poids, couleurs):
    parts = "".join(f'<span style="width:{max(w, 0) * 100:.2f}%;background:{c}"></span>' for w, c in zip(poids, couleurs))
    return f'<span class="ov-wbar">{parts}</span>'


def note(texte, genre="info"):
    return f'<div class="ov-note {genre}">{e(texte)}</div>'


def aide(texte):
    """Info-bulle : petit « i » cerclé, l'explication s'affiche au survol (ou au toucher sur mobile)."""
    if not texte:
        return ""
    return f'<span class="ov-tip" tabindex="0" aria-label="{e(texte)}">i<span class="ov-bulle">{e(texte)}</span></span>'


def h3(titre, petit="", aide_=None):
    return f'<div class="ov-h3"><span>{e(titre)}{aide(aide_)}</span><small>{e(petit)}</small></div>'


ETATS = {"bon": "Meilleur que l'indice", "moyen": "À surveiller", "alerte": "Alerte", "info": "Information"}


def kpis(items, legende=False):
    """items : dicts {k, v, c, x, etat} ; etat = bon / moyen / alerte / info (bandeau de couleur en haut de la carte).

    Pour compatibilité : bon=True -> « bon », bon=False -> « moyen », absent -> « info ».
    """
    cartes = []
    for it in items:
        etat = it.get("etat") or ("info" if it.get("bon") is None else ("bon" if it["bon"] else "moyen"))
        cartes.append(f'<div class="ov-kpi {etat}"><div class="top"><span class="k">{e(it["k"])}</span>{aide((it.get("x") or "") + ("" if etat == "info" else f" ({ETATS[etat]})"))}</div>'
                      f'<div class="v">{e(it["v"])}</div><div class="c">{e(it.get("c", ""))}</div></div>')
    style = f' style="grid-template-columns:repeat({len(cartes)},minmax(0,1fr))"' if len(cartes) < 5 else ""
    html_ = f'<div class="ov-kpis"{style}>' + "".join(cartes) + "</div>"
    if legende:
        html_ += ('<div class="ov-kleg"><span><i class="bon"></i>Meilleur que l\'indice</span><span><i class="moyen"></i>'
                  'À surveiller</span><span><i class="alerte"></i>Alerte : au-delà de votre limite</span>'
                  '<span><i class="info"></i>Information</span></div>')
    return html_


def stats(paires):
    """Petits chiffres clés côte à côte, sous un graphique."""
    return '<div class="ov-stats">' + "".join(f'<div><span>{e(k)}</span><b>{e(v)}</b></div>' for k, v in paires) + "</div>"


def kv(paires):
    return '<div class="ov-kv">' + "".join(f"<span>{e(a)}</span><b>{e(b)}</b>" for a, b in paires) + "</div>"


# ---------- Graphiques (style de l'Orivest d'origine) ----------

MOIS = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]


def ticks_mois(index, nombre=7):
    idx = pd.DatetimeIndex(index)
    premiers = idx.to_series().groupby([idx.year, idx.month]).first().values
    pas = max(1, math.ceil(len(premiers) / nombre))
    vals = list(premiers[::pas])
    return vals, [f"{MOIS[pd.Timestamp(v).month - 1]} {pd.Timestamp(v).year % 100:02d}" for v in vals]


def ticks_euros(vmin, vmax, nombre=6):
    brut = (vmax - vmin) / nombre
    p = 10 ** math.floor(math.log10(brut)) if brut > 0 else 1
    pas = next(m * p for m in (1, 2, 2.5, 5, 10) if m * p >= brut)
    debut = math.floor(vmin / pas) * pas
    vals = [debut + i * pas for i in range(int((vmax - debut) / pas) + 2)]
    return vals, [(f"{v / 1000:.0f}".replace(".", ",") + NBSP + "k" + NBSP + "€") if v >= 1000 else eur(v) for v in vals]


def style_clair(fig, hauteur):
    fig.update_layout(
        template="none", height=hauteur, margin=dict(l=64, r=18, t=14, b=52), showlegend=False,
        font=dict(family="Manrope, system-ui, sans-serif", size=12, color=C["gris"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=", ",
        hoverlabel=dict(bgcolor=C["navy"], bordercolor=C["navy"], font=dict(color="#FFFFFF", family="Manrope")),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="", tickfont=dict(color=C["gris"]),
                     automargin=True, title_standoff=12)
    fig.update_yaxes(gridcolor=C["ligne"], zeroline=False, showline=False, ticks="", tickfont=dict(color=C["gris"]),
                     automargin=True, title_standoff=10)
    return fig


def style_bandeau(fig, hauteur):
    fig.update_layout(
        template="none", height=hauteur, margin=dict(l=6, r=70, t=8, b=30), showlegend=False,
        font=dict(family="Manrope, system-ui, sans-serif", size=12, color="#A9B8D0"),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=", ", hovermode="x unified",
        hoverlabel=dict(bgcolor="#FFFFFF", bordercolor="#FFFFFF", font=dict(color=C["navy"], family="Manrope")),
    )
    fig.update_xaxes(showgrid=False, zeroline=False, showline=False, ticks="", tickfont=dict(color="#A9B8D0"))
    fig.update_yaxes(gridcolor="rgba(255,255,255,.09)", zeroline=False, showline=False, ticks="", side="right",
                     tickfont=dict(color="#A9B8D0"))
    return fig


CONFIG = {"displayModeBar": False, "responsive": True}