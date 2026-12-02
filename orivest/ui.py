"""Identité visuelle d'Orivest : styles, logo, formats français, petits composants HTML."""
import html

import plotly.graph_objects as go

C = {
    "fond": "#F3F5F9", "surface": "#FFFFFF", "ligne": "#E4E9F1", "texte": "#0B1B33", "gris": "#5A6A82",
    "pale": "#8794A8", "navy": "#0A2540", "accent": "#2155E6", "teal": "#0E8C7E", "or": "#B08A4A",
    "indice": "#8E9AAF", "pos": "#0B8A4E", "neg": "#D2382C", "warn": "#B26A00",
}
SERIES = ["#2155E6", "#0E8C7E", "#B08A4A", "#7A4FD6", "#D9930D", "#13386A", "#C2417A", "#4C9AC9", "#6F8F2E", "#8E5A3C"]

LOGO = """<svg viewBox="0 0 40 40" width="34" height="34" aria-hidden="true"><defs>
<linearGradient id="og" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#F8E7BC"/><stop offset=".55" stop-color="#D9B06A"/><stop offset="1" stop-color="#9C7A3C"/></linearGradient>
<linearGradient id="ob" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#13386A"/><stop offset="1" stop-color="#0A2540"/></linearGradient></defs>
<rect x=".5" y=".5" width="39" height="39" rx="11.5" fill="url(#ob)"/>
<path d="M27.3 13.2 A10 10 0 1 0 29.8 21.5" fill="none" stroke="url(#og)" stroke-width="3.4" stroke-linecap="round"/>
<path d="M14.5 24.5 L19.5 19.5 L22.5 22.5 L29.5 15.5" fill="none" stroke="#FFFFFF" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/>
<circle cx="29.5" cy="15.5" r="2.4" fill="#FFFFFF"/></svg>"""

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&family=Sora:wght@500;600;700&display=swap');
html, body, [class*="css"], .stMarkdown, .stText, input, textarea, button { font-family: 'Manrope', system-ui, sans-serif; }
h1, h2, h3, .ov-big { font-family: 'Sora', system-ui, sans-serif !important; letter-spacing: -0.02em; color: #0A2540; }
h1 { font-size: 1.9rem !important; font-weight: 600 !important; }
h2 { font-size: 1.25rem !important; font-weight: 600 !important; }
h3 { font-size: 1.05rem !important; font-weight: 600 !important; }
.block-container { padding-top: 2.2rem; max-width: 1240px; }
[data-testid="stSidebar"] { background: #0A2540; }
[data-testid="stSidebar"] * { color: #DCE4F0; }
[data-testid="stSidebar"] a[data-testid="stSidebarNavLink"] span { color: #DCE4F0 !important; font-weight: 500; }
[data-testid="stSidebar"] a[aria-current="page"] { background: rgba(255,255,255,.10) !important; }
[data-testid="stSidebar"] input, [data-testid="stSidebar"] [data-baseweb="input"] * { color: #0B1B33 !important; }
[data-testid="stSidebar"] [data-testid="stExpander"] { border-color: rgba(255,255,255,.18); }
.ov-brand { display:flex; align-items:center; gap:10px; margin: 2px 0 14px; }
.ov-brand b { font-family:'Sora',sans-serif; font-size:17px; letter-spacing:.14em; color:#FFFFFF; }
.ov-brand small { display:block; font-size:10.5px; letter-spacing:.12em; color:#A9B8D0; text-transform:uppercase; }
.ov-eyebrow { font-size:11.5px; font-weight:700; letter-spacing:.1em; text-transform:uppercase; color:#8794A8; margin-bottom:2px; }
.ov-lead { color:#5A6A82; font-size:14.5px; max-width: 75ch; margin-top:-6px; }
.ov-kpis { display:grid; grid-template-columns:repeat(auto-fit,minmax(170px,1fr)); gap:14px; margin: 8px 0 18px; }
.ov-kpi { background:#FFFFFF; border:1px solid #E4E9F1; border-radius:14px; padding:14px 16px; min-width:0; }
.ov-kpi .l { font-size:12px; color:#5A6A82; font-weight:600; }
.ov-kpi .v { font-family:'Sora',sans-serif; font-size:24px; font-weight:600; color:#0A2540; margin-top:4px; font-variant-numeric: tabular-nums; }
.ov-kpi .x { font-size:12px; color:#8794A8; margin-top:4px; line-height:1.35; }
.ov-kpi.accent { border-color:#2155E6; box-shadow: inset 3px 0 0 #2155E6; }
.ov-note { padding:11px 14px; border-radius:12px; font-size:13.5px; line-height:1.5; margin: 6px 0 10px; border:1px solid transparent; }
.ov-note.info { background:#EAF0FF; color:#13386A; border-color:#CFDCFF; }
.ov-note.warn { background:#FFF3DF; color:#6B4300; border-color:#F3DDB0; }
.ov-note.neg { background:#FCEBE9; color:#8E1F16; border-color:#F4C9C4; }
.ov-note.ok { background:#E5F5EC; color:#0A5C35; border-color:#BFE6CF; }
.ov-card { background:#FFFFFF; border:1px solid #E4E9F1; border-radius:14px; padding:16px 18px; margin-bottom:14px; }
.ov-pill { display:inline-block; padding:2px 9px; border-radius:999px; font-size:11.5px; font-weight:700; }
.ov-pill.rec { background:#EAF0FF; color:#1A44B8; }
.ov-pill.dom { background:#FCEBE9; color:#8E1F16; }
.ov-pill.ok { background:#E5F5EC; color:#0A5C35; }
.ov-pill.no { background:#EEF2F8; color:#5A6A82; }
.ov-table { width:100%; border-collapse:collapse; font-size:13.5px; }
.ov-table th { text-align:left; font-size:11.5px; text-transform:uppercase; letter-spacing:.06em; color:#8794A8; font-weight:700; padding:8px 10px; border-bottom:1px solid #E4E9F1; }
.ov-table td { padding:9px 10px; border-bottom:1px solid #EEF2F8; color:#0B1B33; font-variant-numeric: tabular-nums; vertical-align: top; }
.ov-table tr.rec td { background:#F4F7FF; }
.ov-table td.n, .ov-table th.n { text-align:right; }
.ov-scroll { overflow-x:auto; }
.ov-formula { font-family: ui-monospace, Menlo, Consolas, monospace; font-size:12.5px; background:#F7F9FC; border:1px solid #E4E9F1; border-radius:8px; padding:8px 10px; color:#0A2540; overflow-x:auto; white-space:nowrap; }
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
    return s.replace(".", ",") + NBSP + "%"


def num(x, d=2):
    if x is None or x != x:
        return "–"
    return f"{x:.{d}f}".replace(".", ",")


def eur(x, d=0):
    if x is None or x != x:
        return "–"
    s = f"{x:,.{d}f}".replace(",", NBSP).replace(".", ",")
    return s + NBSP + "€"


def kpis(items):
    """items : liste de (libellé, valeur, explication, accent)."""
    cartes = []
    for it in items:
        l, v, x = it[0], it[1], it[2] if len(it) > 2 else ""
        acc = " accent" if len(it) > 3 and it[3] else ""
        cartes.append(f'<div class="ov-kpi{acc}"><div class="l">{e(l)}</div><div class="v">{e(v)}</div>'
                      f'<div class="x">{e(x)}</div></div>')
    return '<div class="ov-kpis">' + "".join(cartes) + "</div>"


def note(texte, genre="info"):
    return f'<div class="ov-note {genre}">{e(texte)}</div>'


def table(entetes, lignes, num_cols=(), classes_lignes=None):
    """Petit tableau HTML ; les cellules sont échappées sauf si elles commencent par '<span class=\"ov-pill'."""
    def cell(v):
        v = "" if v is None else str(v)
        return v if v.startswith('<span class="ov-pill') else e(v)
    th = "".join(f'<th class="{"n" if i in num_cols else ""}">{e(h)}</th>' for i, h in enumerate(entetes))
    trs = []
    for k, ligne in enumerate(lignes):
        cl = (classes_lignes or {}).get(k, "")
        tds = "".join(f'<td class="{"n" if i in num_cols else ""}">{cell(v)}</td>' for i, v in enumerate(ligne))
        trs.append(f'<tr class="{cl}">{tds}</tr>')
    return f'<div class="ov-scroll"><table class="ov-table"><thead><tr>{th}</tr></thead><tbody>{"".join(trs)}</tbody></table></div>'


def pill(texte, genre):
    return f'<span class="ov-pill {genre}">{e(texte)}</span>'


def entete(surtitre, titre, chapeau=None):
    import streamlit as st
    st.markdown(f'<div class="ov-eyebrow">{e(surtitre)}</div>', unsafe_allow_html=True)
    st.title(titre)
    if chapeau:
        st.markdown(f'<p class="ov-lead">{e(chapeau)}</p>', unsafe_allow_html=True)


def figure(fig, hauteur=420):
    fig.update_layout(
        template="simple_white", height=hauteur, margin=dict(l=10, r=10, t=30, b=10),
        font=dict(family="Manrope, system-ui, sans-serif", size=12.5, color=C["texte"]),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="#FFFFFF",
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0, bgcolor="rgba(0,0,0,0)"),
        separators=", ",
    )
    fig.update_xaxes(gridcolor="#EEF2F8", showgrid=True, linecolor=C["ligne"], zeroline=False)
    fig.update_yaxes(gridcolor="#EEF2F8", showgrid=True, linecolor=C["ligne"], zeroline=False)
    return fig


def go_figure():
    return go.Figure()
