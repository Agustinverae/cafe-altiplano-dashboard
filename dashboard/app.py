"""Dashboard del Taller II sobre el caso 7A de Café Altiplano.

Se ejecuta desde la carpeta taller 2 con el comando que sigue.

    streamlit run dashboard/app.py

El dashboard no recalcula resultados. Solo lee los archivos que exporta
Taller2_G7A_Notebook.ipynb en datos_limpios y aplica filtros y sumas simples.
Si cambia el notebook, hay que volver a ejecutarlo para refrescar estos archivos.

Los capítulos siguen el mismo orden que el notebook, salvo el primero, que
resume la respuesta al directorio para abrir la presentación.
"""
import html
import re
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATOS = Path(__file__).resolve().parent.parent / "datos_limpios"

st.set_page_config(page_title="Café Altiplano", page_icon="☕", layout="wide", initial_sidebar_state="collapsed")

# ----------------------------------------------------------------- tema
# Misma identidad que la presentación. Fondo blanco, Arial y tonos de café en lugar del azul de la referencia.
# El café marca la cifra principal, el espresso lo más fuerte, el caramelo y el latte las comparaciones y el rojo lo negativo.
PALETAS = {
    "light": dict(bg="#FFFFFF", surface="#FFFFFF", surface2="#F7F2EC", ink="#1F2329", muted="#5B6270", line="#E2D9CF",
                  accent="#8A5A35", accent_soft="#F4EEE8", accent2="#B9824F", good="#8A5A35", bad="#C93C3C", warn="#B9824F",
                  blue="#4B2E1E", neutral="#CDB497", taupe="#9C8B7A", slate="#7A7F87", pale="#D5D0CA",
                  heat_lo="#F7F1EA", heat_hi="#C9A27A", quote="#1F2329",
                  band="#FFFFFF", band_ink="#1F2329", band_muted="#5B6270", bean="#8A5A35"),
    "dark": dict(bg="#15110E", surface="#1D1814", surface2="#27201A", ink="#F1EBE4", muted="#ADA399", line="#3A3129",
                 accent="#D2A06F", accent_soft="#33261C", accent2="#E0B483", good="#D2A06F", bad="#E8665B", warn="#E0B483",
                 blue="#EBD8C0", neutral="#7D6A58", taupe="#A89A8B", slate="#9AA0A8", pale="#5A5550",
                 heat_lo="#241C16", heat_hi="#9C6B3E", quote="#F1EBE4",
                 band="#15110E", band_ink="#F1EBE4", band_muted="#ADA399", bean="#D2A06F"),
}

if "tema" not in st.session_state:
    st.session_state.tema = "Sistema"
if "vista" not in st.session_state:
    st.session_state.vista = "Presentación"
PRES = st.session_state.vista != "Detalle"     # la vista de presentación deja cada capítulo en una pantalla


def tema_resuelto() -> str | None:
    """Devuelve light o dark, o None si el tema del sistema todavía no se conoce."""
    if st.session_state.tema == "Claro":
        return "light"
    if st.session_state.tema == "Oscuro":
        return "dark"
    tema_ctx = getattr(getattr(st.context, "theme", None), "type", None)
    return tema_ctx if tema_ctx in PALETAS else None


MODO = tema_resuelto()
P = PALETAS[MODO or "light"]


def variables_css(p: dict) -> str:
    return ";".join(f"--{k.replace('_', '-')}:{v}" for k, v in p.items())


if MODO:
    bloque_vars = f":root{{{variables_css(PALETAS[MODO])}}}"
else:
    bloque_vars = (f":root{{{variables_css(PALETAS['light'])}}}"
                   f"@media (prefers-color-scheme: dark){{:root{{{variables_css(PALETAS['dark'])}}}}}")

TIT = "Arial, Helvetica, sans-serif"
ETQ = "Arial, Helvetica, sans-serif"

CSS_PRES = ("""
[data-testid="stHeader"], [data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display:none !important; }
.stApp .block-container { padding-top: 1rem !important; padding-bottom: 1.5rem !important; }
""" if PRES else "")

st.markdown(f"""
<style>
{bloque_vars}
{CSS_PRES}
html, body, .stApp, [data-testid="stAppViewContainer"] {{ background: var(--bg) !important; color: var(--ink) !important; }}
.stApp, .stApp p, .stApp li, .stApp label, .stApp [data-testid="stMarkdownContainer"], .stApp [data-testid="stExpander"] summary, .stApp button, .stApp input {{ font-family: {ETQ}; }}
.stApp p, .stApp li, .stApp label, [data-testid="stMarkdownContainer"] {{ color: var(--ink); }}
[data-testid="stHeader"] {{ background: var(--bg) !important; }}
[data-testid="stAppDeployButton"] {{ display:none !important; }}
[data-testid="stToolbar"] button, [data-testid="stHeader"] button {{ color: var(--muted) !important; }}
.block-container {{ padding: 2.6rem clamp(1rem, 3.2vw, 3.2rem) 4rem !important; max-width: 1640px; }}
[data-testid="stSidebar"] {{ background: var(--surface) !important; border-right: 1px solid var(--line); }}
[data-testid="stSidebar"] * {{ color: var(--ink); }}
[data-testid="stCaptionContainer"], .stApp small {{ color: var(--muted) !important; }}
hr {{ border-color: var(--line) !important; }}
.stMarkdown, .stMarkdown > div {{ max-width:100%; }}

/* fila superior y portada */
.marca {{ display:flex; align-items:center; gap:.55rem; font-family:{ETQ}; font-size:.85rem; color: var(--muted); padding-top:.35rem; }}
.marca svg {{ width:20px; height:20px; color: var(--accent); flex:none; }}
.kicker {{ font-family:{ETQ}; font-size:.85rem; color: var(--accent); font-weight:700; }}
.letrero {{ display:grid; grid-template-columns: auto 1fr; gap: clamp(1rem, 2.4vw, 2rem); align-items:center; margin:.6rem 0 1.4rem;
           padding: .4rem 0 1.2rem; border-bottom: 1px solid var(--line); }}
.sello {{ width: clamp(56px, 6vw, 76px); height:auto; color: var(--accent); flex:none; }}
.letrero h1 {{ font-family:{TIT} !important; font-weight:400; letter-spacing:0; font-size: clamp(1.8rem, 3.4vw, 2.9rem); line-height:1.12;
              margin:.25rem 0 .45rem; padding:0; color: var(--ink) !important; }}
.letrero h1 em {{ font-style:normal; color: var(--accent); }}
.letrero .lead {{ color: var(--muted); font-size:1rem; margin:0; max-width: 60rem; line-height:1.45; }}

/* cifras con la línea vertical de la presentación */
.kpis {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap:1.1rem; margin:.6rem 0 1.3rem; }}
.kpi {{ border-left:1.5px solid var(--accent); padding:.1rem 0 .2rem .9rem; min-width:0; }}
.kpi .l {{ font-family:{ETQ}; font-size:.8rem; color: var(--muted); line-height:1.3; }}
.kpi .v {{ font-family:{TIT}; font-size:2rem; font-weight:400; color: var(--accent); line-height:1.1; margin-top:.25rem;
          font-variant-numeric: tabular-nums; overflow-wrap:anywhere; }}
.kpi .s {{ font-size:.82rem; color: var(--ink); margin-top:.25rem; line-height:1.35; }}
.kpi.acc {{ border-left-width:3px; border-left-color: var(--blue); }}
.kpi.acc .v {{ color: var(--blue); }}
.kpi.neg {{ border-left-color: var(--bad); }}
.kpi.neg .v {{ color: var(--bad); }}
.kpi .v small, .prop .v small {{ font-family:{ETQ}; font-size:.75rem; font-weight:400; color: var(--muted); }}

/* titulo de capitulo, igual que el de cada diapositiva */
.cap {{ margin:.6rem 0 1rem; }}
.cap h2 {{ font-family:{TIT} !important; font-weight:400; font-size: clamp(1.4rem, 2.3vw, 1.95rem); line-height:1.2; margin:0; color: var(--ink) !important; padding:0; }}
.cap p {{ color: var(--muted); margin:.35rem 0 0; max-width: 64rem; font-size:1rem; line-height:1.5; }}
.sec {{ font-family:{TIT}; font-weight:700; font-size:1.05rem; color: var(--ink); margin: 1.5rem 0 .5rem; display:flex; align-items:center; gap:.6rem; }}
.sec::after {{ content:""; flex:1; border-top:1px solid var(--line); }}

/* tarjetas con la línea superior de la presentación */
[class*="st-key-card"] {{ background: var(--surface) !important; border:none !important; border-top:2px solid var(--accent) !important; border-radius:0 !important;
                         padding: .75rem .1rem .4rem !important; overflow:hidden; }}
.ct {{ font-family:{TIT}; font-weight:700; font-size:1rem; color: var(--ink); line-height:1.25; }}
.cs {{ font-size:.82rem; color: var(--muted); margin-top:.2rem; line-height:1.4; }}
.nota {{ font-size:.86rem; color: var(--muted); line-height:1.5; margin:.25rem 0 .5rem; padding-left:.7rem; border-left:2px solid var(--line); }}
.cuerpo {{ font-size:.96rem; line-height:1.6; color: var(--ink); }}

.cita {{ border-left:2px solid var(--accent); padding:.4rem 0 .4rem 1.1rem; margin:.4rem 0 1.1rem; font-size:1.08rem; line-height:1.5; color: var(--quote); }}
.cita span {{ display:block; font-family:{ETQ}; font-size:.82rem; color: var(--muted); margin-top:.4rem; }}

.trio {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap:1.4rem; margin:.4rem 0 1.1rem; }}
.bloque {{ border-top:2px solid var(--c, var(--accent)); padding:.7rem 0 0; }}
.bloque .t {{ font-family:{TIT}; font-size:1rem; font-weight:700; margin-bottom:.3rem; color: var(--ink); }}
.bloque p {{ margin:0; font-size:.94rem; line-height:1.55; color: var(--ink); }}
.t-good, .t-bad, .t-acc {{ color: var(--ink); }}

/* personas */
.personas {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap:1.2rem; margin:.4rem 0 1rem; }}
.persona {{ border-top:3px solid var(--c); min-width:0; }}
.persona .cab {{ padding:.6rem 0 0; }}
.persona .nm {{ font-family:{TIT}; font-weight:700; font-size:1rem; color: var(--ink); line-height:1.2; }}
.persona .cuer {{ padding:.35rem 0 .6rem; }}
.persona .big {{ font-family:{TIT}; font-size:1.7rem; font-weight:400; color: var(--accent); line-height:1.1; }}
.persona .big small {{ font-family:{ETQ}; font-size:.75rem; color: var(--muted); font-weight:400; }}
.persona p {{ font-size:.88rem; line-height:1.5; color: var(--ink); margin:.5rem 0 0; }}
.persona .acc {{ color: var(--muted); font-size:.84rem; border-top:1px solid var(--line); padding-top:.5rem; margin-top:.6rem; }}

/* propuestas */
.props {{ display:grid; grid-template-columns: repeat(auto-fit, minmax(230px, 1fr)); gap:1.2rem; margin:.4rem 0 1rem; }}
.prop {{ border-top:2px solid var(--accent); padding:.7rem 0 0; min-width:0; }}
.prop .id {{ display:inline-block; font-family:{ETQ}; font-weight:700; font-size:.8rem; color: var(--muted); }}
.prop .nm {{ font-family:{TIT}; font-weight:700; margin:.3rem 0 .2rem; color: var(--ink); line-height:1.2; }}
.prop .v {{ font-family:{TIT}; font-size:1.9rem; font-weight:400; }}
.prop p {{ font-size:.86rem; line-height:1.5; color: var(--muted); margin:.3rem 0 0; }}

/* tablas con encabezado claro y líneas finas */
.tw {{ overflow:auto; border:1px solid var(--line); background: var(--surface); margin:.3rem 0 .6rem; max-width:100%; }}
.tw table {{ border-collapse:collapse; width:100%; font-size:.86rem; }}
.tw th {{ position:sticky; top:0; background: var(--accent-soft); color: var(--ink); text-align:left; font-family:{ETQ}; font-weight:400;
         font-size:.84rem; padding:.5rem .7rem; white-space:nowrap; z-index:1; border-bottom:1px solid var(--line); border-right:1px solid var(--line); }}
.tw td {{ min-width:4.5rem; padding:.45rem .7rem; border-bottom:1px solid var(--line); border-right:1px solid var(--line); color: var(--ink); vertical-align:top; }}
.tw th:last-child, .tw td:last-child {{ border-right:none; }}
.tw td.n, .tw th.n {{ text-align:right; font-family:{ETQ}; font-size:.84rem; white-space:nowrap; }}
.tw tr:last-child td {{ border-bottom:none; }}
.tw tr.tot td {{ font-weight:700; background: var(--accent-soft); }}

/* pestañas sobrias */
.stTabs [role="tablist"] {{ gap:.2rem; flex-wrap:wrap; background: transparent !important; border-radius:0; padding:0 !important;
                             box-shadow:none !important; border:none !important; border-bottom:1px solid var(--line) !important; margin-bottom:.6rem; }}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before {{ display:none !important; }}
.stTabs [data-testid="stTab"] {{ background: transparent !important; border:none !important; border-bottom:2px solid transparent !important; border-radius:0 !important;
                                 padding:.45rem .7rem !important; margin:0 !important; box-shadow:none !important; height:auto !important; }}
.stTabs [data-testid="stTab"] p {{ font-family:{ETQ} !important; font-size:.92rem !important; font-weight:400 !important; color: var(--muted) !important; }}
.stTabs [data-testid="stTab"]:hover p {{ color: var(--ink) !important; }}
.stTabs [data-testid="stTab"][aria-selected="true"] {{ border-bottom-color: var(--accent) !important; }}
.stTabs [data-testid="stTab"][aria-selected="true"] p {{ color: var(--accent) !important; font-weight:700 !important; }}
.stTabs [data-testid="stTab"]::after, .stTabs [data-testid="stTab"]::before, .stTabs .react-aria-SelectionIndicator {{ display:none !important; }}

/* controles nativos */
[data-testid="stButtonGroup"] [role="radiogroup"], [data-testid="stButtonGroup"] > div {{ flex-wrap:wrap !important; max-width:100%; }}
[data-testid="stButtonGroup"] button[role="radio"] {{ background: var(--surface) !important; border-color: var(--line) !important; border-radius:3px !important; }}
[data-testid="stButtonGroup"] button[role="radio"] p {{ color: var(--muted) !important; font-family:{ETQ} !important; font-size:.8rem !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] {{ background: var(--accent) !important; border-color: var(--accent) !important; }}
[data-testid="stButtonGroup"] button[aria-checked="true"] p {{ color: var(--bg) !important; }}
[data-testid="stWidgetLabel"] p {{ color: var(--muted) !important; font-family:{ETQ} !important; font-size:.8rem !important; }}
[data-testid="stMultiSelect"] [role="group"] {{ background: var(--surface2) !important; border-color: var(--line) !important; border-radius:3px !important; }}
[data-testid="stMultiSelect"] input {{ color: var(--ink) !important; }}
[data-testid="stMultiSelect"] svg {{ color: var(--muted) !important; }}
[data-testid="stMultiSelect"] [data-tag] {{ background: var(--surface) !important; border:1px solid var(--accent) !important; border-radius:3px !important; }}
[data-testid="stMultiSelect"] [data-tag] span, [data-testid="stMultiSelect"] [data-tag] button {{ color: var(--accent) !important; }}
[role="listbox"] {{ background: var(--surface) !important; border:1px solid var(--line) !important; }}
[role="listbox"] [role="option"], [role="listbox"] [role="option"] * {{ color: var(--ink) !important; background: transparent; }}
[role="listbox"] [role="option"]:hover, [role="listbox"] [role="option"][data-focused] {{ background: var(--accent-soft) !important; }}
[data-testid="stSidebarCollapseButton"] button, [data-testid="stExpandSidebarButton"] {{ color: var(--muted) !important; }}
[data-testid="stExpander"] details {{ background: var(--surface) !important; border:1px solid var(--line) !important; border-radius:3px !important; }}
[data-testid="stExpander"] summary, [data-testid="stExpander"] summary p {{ color: var(--ink) !important; font-weight:700; }}
[data-testid="stExpander"] svg {{ fill: var(--muted) !important; color: var(--muted) !important; }}
.stPlotlyChart {{ background: transparent; max-width:100%; }}
.st-key-tema_box {{ align-items:flex-end !important; flex-wrap:wrap; row-gap:.3rem; }}
.st-key-tema_box [data-testid="stButtonGroup"] {{ align-items:flex-end; }}
.st-key-tema_box [data-testid="stButtonGroup"] button[role="radio"] {{ padding:.25rem .6rem !important; min-height:2rem !important; }}

/* vista de presentación */
.franja {{ display:flex; align-items:center; gap:.8rem; margin:.1rem 0 .55rem; padding:.35rem 0 .6rem; border-bottom:1px solid var(--line); }}
.franja svg {{ width:26px; height:26px; color: var(--accent); flex:none; }}
.franja .tt {{ font-family:{TIT}; font-weight:400; font-size: clamp(1.05rem, 1.5vw, 1.35rem); line-height:1.2; color: var(--ink); }}
.franja .tt em {{ font-style:normal; color: var(--accent); }}
@media (max-width: 1500px) {{ .franja .sub {{ display:none; }} }}
.franja .sub {{ margin-left:auto; font-family:{ETQ}; font-size:.82rem; color: var(--muted); white-space:nowrap; }}
.cap.comp {{ margin:.35rem 0 .6rem; }}
.cap.comp h2 {{ font-size: clamp(1.25rem, 2vw, 1.7rem); }}
.kpis.comp {{ margin:.2rem 0 .7rem; gap:.9rem; }}
.kpis.comp .kpi {{ padding:.05rem 0 .1rem .8rem; }}
.kpis.comp .kpi .l {{ font-size:.76rem; }}
.kpis.comp .kpi .v {{ font-size:1.65rem; margin-top:.15rem; }}
.kpis.comp .kpi .s {{ font-size:.76rem; margin-top:.1rem; }}
.persona .mini {{ font-family:{ETQ}; font-size:.86rem; color: var(--muted); margin-top:.45rem; line-height:1.5; }}
.persona .mini b {{ color: var(--ink); font-weight:700; }}
.props.dos {{ grid-template-columns: repeat(2, minmax(0, 1fr)); margin:0; gap:1rem; }}
.props.dos .prop {{ padding:.6rem 0 0; }}
.props.dos .prop .nm {{ font-size:.95rem; }}
.prop .rg {{ font-family:{ETQ}; font-size:.78rem; color: var(--muted); margin-top:.2rem; }}
[class*="st-key-cardp_"] {{ padding:.6rem .1rem .2rem !important; }}
[class*="st-key-cardp_"] .cs {{ font-size:.78rem; }}
@media (max-width: 640px) {{
  .letrero {{ grid-template-columns: 1fr; }}
  .sello {{ display:none; }}
}}
</style>
""", unsafe_allow_html=True)

GRANO = ("<svg viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.5' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M10 2v2'/><path d='M14 2v2'/><path d='M6 2v2'/><path d='M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1'/></svg>")
SELLO = ("<svg class='sello' viewBox='0 0 24 24' fill='none' stroke='currentColor' stroke-width='1.1' stroke-linecap='round' stroke-linejoin='round' aria-hidden='true'><path d='M10 2v2'/><path d='M14 2v2'/><path d='M6 2v2'/><path d='M16 8a1 1 0 0 1 1 1v8a4 4 0 0 1-4 4H7a4 4 0 0 1-4-4V9a1 1 0 0 1 1-1h14a4 4 0 1 1 0 8h-1'/></svg>")

# ----------------------------------------------------------------- nombres y colores
NOMBRE = {
    "google_maps_local": "Google Maps local", "meta_ads": "Meta", "tiktok_ads": "TikTok", "influencers": "Influencers",
    "via_publica": "Vía pública", "push_email_app": "Push y email", "reserva_condicional": "Reserva condicional",
    "google_search_marca": "Búsqueda de marca", "directo": "Directo", "organico": "Orgánico", "referido": "Referido",
    "desconocido": "Desconocido", "app_pickup": "App con retiro", "delivery_apps": "Apps de delivery", "local": "Local",
    "calidad_cafe": "Calidad del café", "cafe_de_origen": "Café de origen", "app_y_beneficios": "App y beneficios",
    "precio": "Precio", "rapidez": "Rapidez", "ambiente": "Ambiente",
}


def nombre(k) -> str:
    k = str(k).strip()
    if k in NOMBRE:
        return NOMBRE[k]
    t = k.replace("_", " ")
    t = re.sub(r"\bcafe\b", "café", t)
    t = re.sub(r"\bcercania\b", "cercanía", t)
    return t[:1].upper() + t[1:]


ORDEN_SEG = ["Cliente bueno", "Cliente a trabajar", "Cliente por rescatar", "Cliente en peligro"]
COLOR_SEG = {"Cliente bueno": P["blue"], "Cliente a trabajar": P["accent"], "Cliente por rescatar": P["warn"], "Cliente en peligro": P["neutral"]}
COLOR_SOCIO = {"Socio Altiplano+": P["accent"], "No socio": P["neutral"]}
CAFE = P["accent"]
PALETA_PER = [P["blue"], P["accent"], P["warn"], P["taupe"], P["neutral"]]
COL_MED = {"google_maps_local": P["accent"], "meta_ads": P["blue"], "tiktok_ads": P["warn"], "influencers": P["taupe"],
           "via_publica": P["neutral"], "push_email_app": P["slate"], "reserva_condicional": P["pale"]}


# ----------------------------------------------------------------- utilidades de formato
def num(x: float, dec: int = 0) -> str:
    """Escribe la cifra con punto de miles y coma decimal."""
    s = f"{abs(x):,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return ("−" if x < 0 and float(s.replace(".", "").replace(",", ".")) != 0 else "") + s


def clp(x: float) -> str:
    return ("−" if x < 0 else "") + "$" + num(abs(x))


def mm(x: float, dec: int = 1) -> str:
    return f"{num(x / 1e6, dec)} MM"


def pct(x: float, dec: int = 0) -> str:
    return f"{num(x * 100, dec)} %"


def signo(x: float, txt: str) -> str:
    """Antepone + a las cifras positivas que no se redondean a cero."""
    return ("+" if x > 0 and any(ch in "123456789" for ch in txt) else "") + txt


def _es_num(v) -> bool:
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def sin_ref(s) -> str:
    """Quita las referencias a secciones del notebook, que en el dashboard no aplican."""
    return re.sub(r"\s*\(secci[oó]n \d+(\.\d+)?\)", "", str(s))


# ----------------------------------------------------------------- componentes
def kpis(items: list[tuple]) -> None:
    """Fila de tarjetas. Cada ítem es (etiqueta, valor, subtítulo, destacado). En presentación se compactan."""
    cel = []
    for it in items:
        l, v, s, a = (list(it) + [None, False])[:4]
        neg = str(v).strip()[:1] in ("−", "-")
        v = str(v).replace(" CLP", "<small> CLP</small>")
        cel.append(f"<div class='kpi{' neg' if neg else (' acc' if a else '')}'><div class='l'>{l}</div><div class='v'>{v}</div>"
                   + (f"<div class='s'>{s}</div>" if s else "") + "</div>")
    st.markdown(f"<div class='kpis{' comp' if PRES else ''}'>{''.join(cel)}</div>", unsafe_allow_html=True)


def capitulo(n: str, titular: str, bajada: str) -> None:
    """Encabezado del capítulo. En presentación queda solo el titular, que ya es la conclusión."""
    st.markdown(f"<div class='cap{' comp' if PRES else ''}'>"
                f"<h2>{titular}</h2>" + ("" if PRES else f"<p>{bajada}</p>") + "</div>", unsafe_allow_html=True)


def H(pres: int, detalle: int) -> int:
    """Alto del gráfico según la vista."""
    return pres if PRES else detalle


def plegable(titulo: str):
    """Sección secundaria. Dentro del respaldo de presentación no se pueden anidar desplegables, así que va abierta con su título."""
    if PRES:
        seccion(titulo)
        return st.container()
    return st.expander(titulo)


_en_respaldo = [False]


@contextmanager
def respaldo():
    """En presentación, lo secundario queda plegado para mostrarlo solo si preguntan, con sus notas completas."""
    if not PRES:
        with st.container():
            yield
        return
    with st.expander("Respaldo, tablas y gráficos complementarios"):
        _en_respaldo[0] = True
        try:
            yield
        finally:
            _en_respaldo[0] = False


def seccion(t: str) -> None:
    st.markdown(f"<div class='sec'>{t}</div>", unsafe_allow_html=True)


def nota(t: str, siempre: bool = False) -> None:
    """Texto de apoyo. En presentación solo aparece si se pide expresamente."""
    if PRES and not siempre and not _en_respaldo[0]:
        return
    st.markdown(f"<div class='nota'>{t}</div>", unsafe_allow_html=True)


_n_card = [0]


def tarjeta(titulo: str, sub: str = ""):
    """Contenedor con borde y encabezado. Se usa con with."""
    _n_card[0] += 1
    c = st.container(key=f"card{'p' if PRES else ''}_{_n_card[0]}")
    c.markdown(f"<div class='ct'>{titulo}</div>" + (f"<div class='cs'>{sub}</div>" if sub else ""), unsafe_allow_html=True)
    return c


def tabla(df: pd.DataFrame, fmt: dict | None = None, alto: int | None = None, indice: bool = True, total: str | None = None) -> None:
    """Tabla HTML con el estilo del tema. fmt asocia columnas con funciones de formato."""
    fmt = fmt or {}
    d = df.copy()
    cols = list(d.columns)
    es_num = {c: (c in fmt) or pd.api.types.is_numeric_dtype(d[c]) for c in cols}
    cab = (f"<th>{html.escape(str(d.index.name or ''))}</th>" if indice else "") + "".join(
        f"<th class='{'n' if es_num[c] else ''}'>{html.escape(str(c))}</th>" for c in cols)
    filas = []
    for idx, r in d.iterrows():
        celdas = (f"<td>{html.escape(str(idx))}</td>" if indice else "")
        for c in cols:
            v = r[c]
            if pd.isna(v) if not isinstance(v, (list, dict)) else False:
                txt = "sin dato"
            elif c in fmt:
                try:
                    txt = fmt[c](float(v)) if isinstance(v, str) and _es_num(v) else fmt[c](v)
                except (TypeError, ValueError):
                    txt = sin_ref(v)
            elif isinstance(v, (int, np.integer)):
                txt = num(v)
            elif isinstance(v, (float, np.floating)):
                txt = num(v, 2)
            else:
                txt = sin_ref(v)
            celdas += f"<td class='{'n' if es_num[c] else ''}'>{html.escape(str(txt))}</td>"
        clase = " class='tot'" if total is not None and str(idx) == total else ""
        filas.append(f"<tr{clase}>{celdas}</tr>")
    estilo = f" style='max-height:{alto}px'" if alto else ""
    st.markdown(f"<div class='tw'{estilo}><table><thead><tr>{cab}</tr></thead><tbody>{''.join(filas)}</tbody></table></div>",
                unsafe_allow_html=True)


def lienzo(fig: go.Figure, alto: int = 380, leyenda: bool = True, margen: dict | None = None) -> go.Figure:
    m = dict(l=8, r=18, t=40 if leyenda else 14, b=8)
    m.update(margen or {})
    fig.update_layout(
        height=alto, margin=m, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", separators=",.",
        font=dict(family="Arial, Helvetica, sans-serif", color=P["ink"], size=13),
        hoverlabel=dict(bgcolor=P["surface"], bordercolor=P["line"], font=dict(color=P["ink"], family="Arial, Helvetica, sans-serif", size=12)),
        legend=dict(orientation="h", yanchor="bottom", y=1.01, xanchor="left", x=0, title_text="", font=dict(color=P["muted"], size=12),
                    bgcolor="rgba(0,0,0,0)"),
        showlegend=leyenda, title=None, bargap=0.28,
    )
    eje = dict(gridcolor=P["line"], zerolinecolor=P["line"], linecolor=P["line"], tickfont=dict(color=P["muted"]),
               title_font=dict(color=P["muted"], size=12), automargin=True, exponentformat="none", separatethousands=True)
    fig.update_xaxes(**eje)
    fig.update_yaxes(**eje)
    return fig


def envolver(t: str, n: int = 24) -> str:
    """Parte una etiqueta larga en líneas de hasta n caracteres para que no se salga del gráfico."""
    lineas, act = [], ""
    for w in str(t).split():
        if act and len(act) + 1 + len(w) > n:
            lineas.append(act); act = w
        else:
            act = f"{act} {w}".strip()
    lineas.append(act)
    return "<br>".join(lineas)


def grafico(fig: go.Figure) -> None:
    st.plotly_chart(fig, width="stretch", theme=None, config={"displayModeBar": False})


def escala_calor() -> list:
    return [[0, P["heat_lo"]], [1, P["heat_hi"]]]


def calor(z: pd.DataFrame, fmt: str = ".0f", zmin=None, zmax=None, alto: int = 360, sufijo: str = "") -> go.Figure:
    fig = go.Figure(go.Heatmap(z=z.values, x=list(z.columns), y=list(z.index), colorscale=escala_calor(), zmin=zmin, zmax=zmax,
                               texttemplate="%{z:" + fmt + "}" + sufijo, textfont=dict(color=P["ink"], size=12), showscale=False,
                               xgap=3, ygap=3, hovertemplate="%{y}<br>%{x}<br>%{z:" + fmt + "}" + sufijo + "<extra></extra>"))
    lienzo(fig, alto, leyenda=False)
    fig.update_xaxes(side="top", showgrid=False)
    fig.update_yaxes(autorange="reversed", showgrid=False)
    return fig


# ----------------------------------------------------------------- datos
@st.cache_data
def cargar():
    leer = lambda nombre_, **kw: pd.read_csv(DATOS / nombre_, encoding="utf-8-sig", **kw)
    rfm = leer("rfm_clientes.csv", parse_dates=["ultima_compra", "fecha_alta"])
    trx = leer("transacciones_limpias.csv", parse_dates=["fecha"])
    desc_cliente = trx[trx.tipo == "venta"].groupby("cliente_id").descuento_clp.sum()
    rfm["descuento_clp"] = rfm.cliente_id.map(desc_cliente).fillna(0)
    rfm["segmento_rfm"] = pd.Categorical(rfm.segmento_rfm, categories=ORDEN_SEG, ordered=True)
    clv = leer("clv_clientes.csv").set_index("cliente_id")
    rfm = rfm.join(clv[["margen_anual", "r", "CLV", "CLV_simple_clase"]], on="cliente_id")
    rfm = rfm.join(leer("clusters_clientes.csv").set_index("cliente_id")[["persona", "compras_mes", "pct_digital"]], on="cliente_id")
    return {
        "rfm": rfm,
        "clv_seg": leer("clv_por_segmento.csv"),
        "clv_sens": leer("clv_sensibilidad.csv"),
        "retencion": leer("retencion_por_segmento.csv"),
        "plan_anual": leer("plan_medios_anual.csv").set_index("clave"),
        "plan_mes": leer("plan_medios_mensual.csv").set_index("clave"),
        "plan_esp": leer("plan_esperado.csv").set_index("clave"),
        "plan_b": leer("plan_b.csv").set_index("clave"),
        "plan_pot": leer("plan_potencia.csv").set_index("clave").valor,
        "plan_kpis": leer("plan_kpis.csv"),
        "prop": leer("propuestas_escenarios.csv").set_index("propuesta"),
        "prop_sup": leer("propuestas_supuestos.csv"),
        "prop_clv": leer("propuestas_clv.csv").set_index("medida"),
        "p_did": leer("programa_did.csv").set_index("W_dias"),
        "p_placebo": leer("programa_placebo.csv").set_index("medida").valor,
        "p_econ": leer("programa_economia.csv").set_index("medida").valor,
        "p_esc": leer("programa_escenarios_gerencia.csv").set_index("medida"),
        "p_meta": leer("programa_meta.csv").set_index("medida").valor,
        "f_lc": leer("fuentes_last_click.csv").set_index("clave"),
        "f_credito": leer("fuentes_credito.csv").set_index("clave"),
        "f_marginal": leer("fuentes_marginal.csv").set_index("clave"),
        "f_mmm": leer("fuentes_mmm_especificaciones.csv").set_index("clave"),
        "f_resumen": leer("fuentes_resumen.csv").set_index("clave"),
        "per_perfil": leer("clusters_perfil.csv").set_index("persona"),
        "per_motivos": leer("clusters_motivos.csv").set_index("persona"),
        "per_acciones": leer("clusters_acciones.csv").set_index("persona").accion,
        "per_k": leer("clusters_eleccion_k.csv"),
        "per_val": leer("clusters_validacion.csv").set_index("medida").valor,
        "motivos": leer("motivos_por_grupo.csv").set_index("clave"),
        "nps": leer("nps_por_grupo.csv").set_index("clave"),
        "canal_venta": leer("canal_venta.csv").set_index("clave"),
        "estacionalidad": leer("estacionalidad.csv").set_index("clave"),
        "frecuencia": leer("frecuencia_declarada_vs_real.csv").set_index("clave"),
        "perc": leer("percepcion_marcas_promedio.csv").set_index("clave"),
        "mapa": leer("mapa_perceptual_marcas.csv").set_index("clave"),
        "cargas": leer("mapa_perceptual_cargas.csv").set_index("clave"),
        "ipa": leer("importancia_desempeno.csv").set_index("clave"),
        "mapa_meta": leer("mapa_perceptual_meta.csv").set_index("clave").valor,
        "res_rfm": leer("rfm_resumen_segmentos.csv"),
        "impacto": leer("impacto_limpieza.csv"),
        "mensual": leer("venta_mensual_antes_despues.csv", parse_dates=["mes"]),
        "validacion": leer("validacion_caja_agencia.csv", parse_dates=["semana"]),
        "resumen_limpieza": leer("resumen_limpieza.csv"),
        "bitacora": leer("bitacora_limpieza.csv"),
    }


try:
    D = cargar()
except FileNotFoundError as e:
    st.error(f"Falta el archivo de datos {e.filename}. Se debe ejecutar primero Taller2_G7A_Notebook.ipynb de principio a fin.")
    st.stop()

rfm_total = D["rfm"]
ORDEN_PER = D["per_perfil"].index.tolist()
COLOR_PER = {p: PALETA_PER[i % len(PALETA_PER)] for i, p in enumerate(ORDEN_PER)}

# Cifras que se repiten en varios capítulos
imp = D["impacto"].set_index("grupo")
res = D["res_rfm"].set_index("segmento_rfm")
bueno = res.loc["Cliente bueno"]
cs = D["clv_seg"].set_index("segmento_rfm")
pp = D["per_perfil"]
rs = D["f_resumen"]
W_BASE = int(D["p_meta"]["W_BASE"])
did0 = D["p_did"].loc[W_BASE]
econ = D["p_econ"]
escg = D["p_esc"]
col_dup, col_todos = escg.columns[0], escg.columns[1]
pr = D["prop"]
tot_g = pr.loc["Total propuestas del grupo"]
fila_dup = [i for i in pr.index if "duplicar" in i.lower()][0]
fila_todos = [i for i in pr.index if "inscribir" in i.lower()][0]
autoseleccion = did0["compras_mes · socio antes"] / did0["compras_mes · control antes"]
ef_frec = did0["compras_mes · DiD"] / did0["compras_mes · socio antes"]
pct_igual = econ["% de compras de socios que habrían ocurrido igual"]

# ----------------------------------------------------------------- filtros (panel lateral)
with st.sidebar:
    st.markdown("<div class='kicker'>Filtros de clientes</div>", unsafe_allow_html=True)
    f_seg = st.multiselect("Segmento RFM", ORDEN_SEG, default=ORDEN_SEG)
    f_per = st.multiselect("Persona", ORDEN_PER, default=ORDEN_PER)
    f_socio = st.multiselect("Programa", list(COLOR_SOCIO), default=list(COLOR_SOCIO))
    regiones = sorted(rfm_total.region.unique())
    f_region = st.multiselect("Región", regiones, default=regiones)
    st.caption("Los filtros cambian los gráficos por cliente de los capítulos de valor y de personas. Las tablas resumen muestran el total, igual que el notebook.")
    st.divider()
    st.caption("Los datos vienen de Caso7A_Café_Altiplano.xlsx, con ventas entre enero de 2024 y diciembre de 2025, y se limpiaron en "
               "Taller2_G7A_Notebook.ipynb. El margen supone un costo fijo por café, que en toda la base da el 62 % de la venta neta.")

rfm = rfm_total[rfm_total.segmento_rfm.isin(f_seg) & rfm_total.persona.isin(f_per)
                & rfm_total.socio.isin(f_socio) & rfm_total.region.isin(f_region)]
filtrado = len(rfm) < len(rfm_total)


def aviso_filtro() -> bool:
    """Muestra el estado del filtro y avisa si no quedan clientes."""
    if rfm.empty:
        st.warning("No hay clientes con esa combinación de filtros. Se pueden cambiar en el panel lateral.")
        return False
    if filtrado:
        nota(f"Vista filtrada con {num(len(rfm))} de {num(len(rfm_total))} clientes. Los filtros están en el panel lateral.")
    return True


# ----------------------------------------------------------------- encabezado
def controles(etiquetas: bool) -> None:
    """Selectores de vista y de tema."""
    vis = "visible" if etiquetas else "collapsed"
    with st.container(key="tema_box", horizontal=True, horizontal_alignment="right", gap="small"):
        st.segmented_control("Vista", ["Presentación", "Detalle"], key="vista", selection_mode="single", label_visibility=vis,
                             help="Presentación deja cada capítulo en una pantalla y pliega el respaldo. Detalle muestra todo el análisis.")
        st.segmented_control("Tema", ["Sistema", "Claro", "Oscuro"], key="tema", selection_mode="single", label_visibility=vis,
                             help="Sistema sigue el modo claro u oscuro del computador.")
    if st.session_state.tema is None or st.session_state.vista is None:
        st.session_state.tema = st.session_state.tema or "Sistema"
        st.session_state.vista = st.session_state.vista or "Presentación"
        st.rerun()


if PRES:
    c_fr, c_ct = st.columns([3, 2], vertical_alignment="center", gap="small")
    with c_fr:
        st.markdown(f"<div class='franja'>{GRANO}<div class='tt'>¿Altiplano+ genera compras o <em>premia a quienes ya compraban?</em></div>"
                    "<div class='sub'>Caso 7A, Grupo 7A</div></div>", unsafe_allow_html=True)
    with c_ct:
        controles(False)
else:
    c_tit, c_tema = st.columns([2.2, 1.6], vertical_alignment="center")
    with c_tit:
        st.markdown(f"<div class='marca'>{GRANO}<span>Taller II, Marketing Analytics, UAI</span></div>", unsafe_allow_html=True)
    with c_tema:
        controles(True)
    st.markdown(f"<div class='letrero'>{SELLO}<div>"
                "<h1>¿Altiplano+ genera compras o <em>premia a quienes ya compraban?</em></h1>"
                "<p class='lead'>Consultoría para el directorio de Café Altiplano con las ventas, el CRM, los medios y la encuesta de 2024 y 2025.</p>"
                "</div></div>", unsafe_allow_html=True)

if not PRES:
  kpis([
    ("Clientes", num(len(rfm_total)), "en el CRM limpio, incluidos los dormidos"),
    ("Venta neta", f"{mm(rfm_total.M.sum())} CLP", "enero de 2024 a diciembre de 2025"),
    ("Margen bruto", f"{mm(rfm_total.margen.sum())} CLP", "62 % de la venta neta, con costo fijo por café"),
    ("Socios Altiplano+", pct(rfm_total.socio_altiplano_plus.mean()), "de los clientes"),
    ("Descuento entregado", f"{mm(rfm_total.descuento_clp.sum())} CLP", "costo directo del 10 %"),
    ("CLV total", f"{mm(rfm_total.CLV.sum())} CLP", "margen futuro a tres años"),
])

tabs = st.tabs(["01 Respuesta", "02 Datos", "03 Valor", "04 Consumidor", "05 Personas", "06 Fuentes", "07 Programa",
                "08 Propuestas", "09 Plan 2026"])

# ================================================================= 01 respuesta
with tabs[0]:
    capitulo("01 · Respuesta al directorio", "La gerencia confunde correlación con causalidad",
             "Los socios sí gastan el doble, pero ya compraban más antes de inscribirse. El descuento premia compras que habrían ocurrido igual, "
             "así que duplicarlo o dárselo a todos amplifica una pérdida de margen.")
    kpis([
        ("Socios frente a no socios", f"{num(imp.loc['Socio / No socio', 'Base limpia · mean'], 1)} veces", "gasto promedio en dos años, base limpia"),
        ("Antes de inscribirse", f"{num(autoseleccion, 1)} veces", "más compras que los no socios en las mismas fechas"),
        ("Efecto en la frecuencia", signo(ef_frec, pct(ef_frec, 1)), "con un intervalo que incluye el 0"),
        ("Efecto en el margen", f"{clp(did0['margen_mes · DiD'])}", "por socio al mes", True),
        ("Compras que ocurrirían igual", pct(pct_igual), "de las compras de socios con descuento"),
    ])
    trio_html = f"""<div class='trio'>
      <div class='bloque' style='--c:var(--good)'><div class='t t-good'>En qué tiene razón</div><p>Los socios gastan {num(imp.loc['Socio / No socio', 'Base limpia · mean'], 1)} veces
      lo que los no socios y son el núcleo del negocio. Los habituales de oficina, que en un {pct(pp.loc['Habituales de oficina', 'pct_socios'])} son socios,
      reúnen el {pct(pp.loc['Habituales de oficina', '%_CLV_total'])} del CLV. Hay que cuidarlos.</p></div>
      <div class='bloque' style='--c:var(--bad)'><div class='t t-bad'>En qué se equivoca</div><p>Confunde correlación con causalidad. El 10 % no cambia la frecuencia de forma medible
      y resta {clp(-did0['margen_mes · DiD'])} de margen por socio al mes. Duplicarlo costaría {mm(-escg.loc['pérdida de margen si la conducta no cambia (CLP)', col_dup])} CLP
      al año e inscribir a todos {mm(-escg.loc['pérdida de margen si la conducta no cambia (CLP)', col_todos])} CLP.</p></div>
      <div class='bloque' style='--c:var(--accent2)'><div class='t t-acc'>Qué se propone</div><p>Rediseñar el programa con un 5 % y beneficios de rapidez, activar a los ocasionales de
      ticket alto, rescatar a los nuevos que no vuelven y mover medios hacia Google Maps local. Juntas suman {signo(tot_g['Base'], mm(tot_g['Base']))} CLP de margen
      en el primer año.</p></div></div>"""

    if not PRES:
        st.markdown(trio_html, unsafe_allow_html=True)
    c1, c2 = st.columns([1, 1], gap="medium")
    with c1:
        with tarjeta("Cambio de margen en el primer año", "Escenario base, con la línea entre el pesimista y el optimista (MM CLP)"):
            comp = pd.DataFrame({"Propuestas del grupo": tot_g, "Duplicar el descuento": pr.loc[fila_dup],
                                 "Inscribir a todos": pr.loc[fila_todos]}).T / 1e6
            fig = go.Figure()
            colores = [P["good"] if v >= 0 else P["bad"] for v in comp.Base]
            fig.add_bar(y=[envolver(i, 18) for i in comp.index], x=comp.Base, orientation="h", marker_color=colores, width=0.5,
                        error_x=dict(type="data", symmetric=False, array=comp.Optimista - comp.Base, arrayminus=comp.Base - comp.Pesimista,
                                     color=P["muted"], thickness=1.5, width=6),
                        hovertemplate="%{y}<br>%{x:.1f} MM<extra></extra>")
            for y, r_ in zip([envolver(i, 18) for i in comp.index], comp.itertuples()):
                lejos = r_.Optimista if r_.Base >= 0 else r_.Pesimista
                fig.add_annotation(x=lejos, y=y, text=f"<b>{signo(r_.Base, num(r_.Base, 1))}</b>", showarrow=False,
                                   xanchor="left" if r_.Base >= 0 else "right", xshift=10 if r_.Base >= 0 else -10,
                                   font=dict(color=P["ink"], size=14))
            fig.add_vline(x=0, line_color=P["muted"], line_width=1)
            lim = max(abs(comp.values.min()), abs(comp.values.max())) * 1.35
            lienzo(fig, H(290, 300), leyenda=False, margen=dict(r=40))
            fig.update_xaxes(range=[-lim, lim], title="MM CLP")
            fig.update_yaxes(autorange="reversed")
            grafico(fig)
    with c2:
        with tarjeta("¿A quién se le entrega el descuento?", "Peso de cada segmento RFM en clientes y en el descuento del programa"):
            d = res.reindex(ORDEN_SEG)
            fig = go.Figure()
            fig.add_bar(x=d.index, y=d["%_clientes"] * 100, name="% de clientes", marker_color=P["neutral"],
                        text=[pct(v) for v in d["%_clientes"]], textposition="outside", cliponaxis=False)
            fig.add_bar(x=d.index, y=d["%_del_descuento"] * 100, name="% del descuento", marker_color=P["accent"],
                        text=[pct(v) for v in d["%_del_descuento"]], textposition="outside", cliponaxis=False)
            lienzo(fig, H(290, 300))
            fig.update_layout(barmode="group")
            fig.update_yaxes(range=[0, max(d["%_del_descuento"].max(), d["%_clientes"].max()) * 118], ticksuffix=" %")
            grafico(fig)
    nota(f"Los clientes buenos son el {pct(bueno['%_clientes'])} de la base y reciben el {pct(bueno['%_del_descuento'])} del descuento. "
         "La evidencia del programa es cuasiexperimental, por lo que el rediseño se confirma con un experimento aleatorio antes de aplicarlo a todos.")
    with respaldo():
        if PRES:
            st.markdown(trio_html, unsafe_allow_html=True)
        st.markdown("<div class='cita'>«Los socios del programa Altiplano+ gastan el doble que los no socios. El programa es un éxito, por eso propongo "
                    "duplicar los descuentos y hacer una campaña para inscribir a todos los clientes.»<span>Carta de la gerencia al directorio</span></div>",
                    unsafe_allow_html=True)

# ================================================================= 02 datos
with tabs[1]:
    capitulo("02 · Calidad de los datos", "Con la base sucia, la conclusión se invierte",
             "Antes de analizar se auditaron las ocho hojas. Las cuentas de prueba, los duplicados y los montos registrados en miles cambian por completo "
             "la comparación entre socios y no socios.")
    val = D["validacion"]
    rl = D["resumen_limpieza"].set_index("hoja")
    kpis([
        ("Socio sobre no socio, base original", f"{num(imp.loc['Socio / No socio', 'Base original · mean'], 2)} veces",
         "las cuentas de prueba inflan a los no socios"),
        ("Socio sobre no socio, base limpia", f"{num(imp.loc['Socio / No socio', 'Base limpia · mean'], 2)} veces", "la cifra de la gerencia se reproduce", True),
        ("Error semanal caja y agencia", pct(val.error_venta.abs().mean(), 2), "en la venta neta, después de limpiar"),
        ("Transacciones eliminadas", num(rl.loc["transacciones", "eliminadas"]), "duplicados, pruebas y fechas fuera del período"),
        ("Registros en la bitácora", num(len(D["bitacora"])), "cada uno separa lo verificado de la hipótesis"),
    ])
    with tarjeta("Venta neta mensual antes y después de limpiar", "MM CLP. Sin corregir los montos en miles, marzo y abril de 2025 parecen una caída"):
        m = D["mensual"].set_index("mes") / 1e6
        MES_CORTO = ["ene", "feb", "mar", "abr", "may", "jun", "jul", "ago", "sep", "oct", "nov", "dic"]
        etiqueta_mes = [f"{MES_CORTO[f.month - 1]} {f.year}" for f in m.index]
        fig = go.Figure()
        estilos = [("dot", P["bad"], 2.5, 1), ("solid", P["accent"], 7, 0.45), ("dash", P["blue"], 2.5, 1)]
        for col, (dash, color, ancho, opac) in zip(m.columns, estilos):
            fig.add_scatter(x=m.index, y=m[col], name=col, mode="lines+markers", line=dict(dash=dash, color=color, width=ancho), opacity=opac,
                            marker=dict(size=6), customdata=etiqueta_mes, hovertemplate="%{customdata}<br>%{y:.1f} MM<extra>" + col + "</extra>")
        lienzo(fig, H(295, 360))
        marcas = [f for f in m.index if f.month in (1, 4, 7, 10)]
        fig.update_xaxes(tickvals=marcas, ticktext=[f"{MES_CORTO[f.month - 1]} {f.year}" for f in marcas])
        fig.update_yaxes(title="MM CLP")
        grafico(fig)
        nota("La caja limpia y la agencia coinciden casi exactamente, por eso sus líneas se ven superpuestas.")
    with respaldo():
        HOJAS = {"todas": "Todas", "clientes": "Clientes (CRM)", "transacciones": "Transacciones (caja)", "medios_semanal": "Medios (agencia)",
                 "trafico_web": "Tráfico web", "encuesta": "Encuesta", "percepcion_marcas": "Percepción de marcas"}
        c1, c2 = st.columns([1.25, 2], gap="medium")
        with c1:
            with tarjeta("Registros antes y después de limpiar"):
                rl_t = D["resumen_limpieza"].set_index("hoja").rename(index=lambda h: HOJAS.get(h, h)).rename_axis("Hoja").rename(columns=str.capitalize)
                tabla(rl_t, fmt={c: num for c in ["Original", "Limpia", "Eliminadas"]})
        with c2:
            with tarjeta("Bitácora de limpieza", "Anexo del informe"):
                b = D["bitacora"][["Hoja", "Problema", "Registros afectados", "Decisión", "Justificación"]].copy()
                b["Hoja"] = b["Hoja"].map(lambda h: HOJAS.get(h, h.capitalize()))
                b.index = pd.RangeIndex(1, len(b) + 1, name="N.º")
                b = b.rename(columns={"Registros afectados": "Registros"})
                tabla(b, fmt={"Registros": num}, alto=430)

# ================================================================= 03 valor
with tabs[2]:
    capitulo("03 · Clientes más valiosos", "Uno de cada cuatro clientes explica la mitad de la venta",
             f"Los clientes buenos del RFM son el {pct(bueno['%_clientes'])} de la base y explican el {pct(bueno['%_venta'])} de la venta. "
             "Su valor futuro sobre margen sigue el mismo patrón, y el descuento del programa también se concentra en ellos.")
    if aviso_filtro():
        kpis([
            ("Clientes", num(len(rfm)), "en la vista"),
            ("Venta neta", f"{mm(rfm.M.sum())} CLP", None),
            ("Margen", f"{mm(rfm.margen.sum())} CLP", None),
            ("CLV promedio", clp(rfm.CLV.mean()), "margen futuro a tres años", True),
            ("Socios", pct(rfm.socio_altiplano_plus.mean()), None),
        ])
        c1, c2 = st.columns(2, gap="medium")
        with c1:
            with tarjeta("Peso de cada segmento en el total", "Score R × 100 + F × 10 + M con puntajes por quintiles. El margen se reparte igual que la venta"):
                d = res.reindex(ORDEN_SEG)
                fig = go.Figure()
                for col, nm, color in [("%_clientes", "% de clientes", P["neutral"]), ("%_venta", "% de la venta neta", P["accent"])]:
                    fig.add_bar(x=d.index, y=d[col] * 100, name=nm, marker_color=color, text=[pct(v) for v in d[col]],
                                textposition="outside", cliponaxis=False)
                lienzo(fig, H(310, 360))
                fig.update_layout(barmode="group")
                fig.update_yaxes(range=[0, d[["%_clientes", "%_venta"]].values.max() * 118], ticksuffix=" %")
                grafico(fig)
        with c2:
            with tarjeta("CLV promedio por segmento", "Con la retención anual medida en cada uno"):
                g = rfm.groupby("segmento_rfm", observed=True).CLV.mean().reindex(ORDEN_SEG).dropna()
                ret = D["retencion"].set_index("segmento_2024").r
                fig = go.Figure(go.Bar(x=g.index, y=g.values, marker_color=[COLOR_SEG[s] for s in g.index],
                                       text=[f"{clp(v)}<br>r = {pct(ret[s])}" for s, v in g.items()], textposition="outside", cliponaxis=False,
                                       hovertemplate="%{x}<br>$%{y:,.0f}<extra></extra>"))
                lienzo(fig, H(310, 360), leyenda=False, margen=dict(t=24))
                fig.update_yaxes(range=[0, g.max() * 1.3], title="CLP")
                grafico(fig)
        nota("El CLV es el margen anual por la suma de rᵗ/(1+d)ᵗ, con t de 1 a 3 años y d de 10 %. La retención r de cada segmento se mide con los datos, "
             "como la proporción de clientes de cada segmento al cierre de 2024 que volvió a comprar en 2025.")
        with respaldo():
            c5, c6 = st.columns(2, gap="medium")
            with c5:
                with tarjeta("Recency y frecuencia de cada cliente", "El tamaño es la venta neta. A la derecha están las compras más recientes"):
                    fig = go.Figure()
                    for s in ORDEN_SEG:
                        g = rfm[rfm.segmento_rfm == s]
                        if g.empty:
                            continue
                        fig.add_scatter(x=g.R, y=g.F, mode="markers", name=s, customdata=np.stack([g.cliente_id, g.M], axis=1),
                                        marker=dict(color=COLOR_SEG[s], size=np.clip(np.sqrt(g.M.clip(lower=0)) / 22, 3, 18), opacity=0.55,
                                                    line=dict(width=0)),
                                        hovertemplate="%{customdata[0]}<br>%{x} días, %{y} compras<br>$%{customdata[1]:,.0f}<extra></extra>")
                    lienzo(fig, 360)
                    fig.update_xaxes(autorange="reversed", title="Días desde la última compra")
                    fig.update_yaxes(title="N.º de compras")
                    grafico(fig)

            with c6:
                with tarjeta("CLV promedio por fuente de adquisición", "Entre paréntesis, el número de clientes"):
                    g = rfm.groupby("fuente_adquisicion").agg(CLV=("CLV", "mean"), n=("CLV", "size")).sort_values("CLV")
                    fig = go.Figure(go.Bar(y=[f"{nombre(f)} ({n})" for f, n in zip(g.index, g.n)], x=g.CLV, orientation="h",
                                           marker_color=P["accent"], text=[clp(v) for v in g.CLV], textposition="outside", cliponaxis=False,
                                           hovertemplate="%{y}<br>$%{x:,.0f}<extra></extra>"))
                    lienzo(fig, 360, leyenda=False, margen=dict(r=70))
                    fig.update_xaxes(range=[0, g.CLV.max() * 1.15], title="CLP")
                    grafico(fig)

            c3, c4 = st.columns(2, gap="medium")
            with c3:
                with tarjeta("¿En qué segmento están los socios y los no socios?", "% de cada grupo"):
                    tab = pd.crosstab(rfm.segmento_rfm, rfm.socio, normalize="columns").reindex(ORDEN_SEG).fillna(0)
                    fig = go.Figure()
                    for s in ORDEN_SEG:
                        fig.add_bar(y=tab.columns, x=tab.loc[s] * 100, name=s, orientation="h", marker_color=COLOR_SEG[s],
                                    text=[pct(v) if v >= 0.06 else "" for v in tab.loc[s]], textposition="inside", insidetextanchor="middle",
                                    textfont=dict(color="#FFFFFF"), hovertemplate="%{y}<br>" + s + " %{x:.0f} %<extra></extra>")
                    lienzo(fig, 300)
                    fig.update_layout(barmode="stack", legend=dict(traceorder="normal"))
                    fig.update_xaxes(range=[0, 100], ticksuffix=" %")
                    grafico(fig)
            with c4:
                with tarjeta("Segmentos dentro de cada fuente de adquisición", "% de los clientes de cada fuente. Con menos de 50 clientes la lectura es frágil"):
                    tab = pd.crosstab(rfm.fuente_adquisicion, rfm.segmento_rfm, normalize="index").reindex(columns=ORDEN_SEG).fillna(0)
                    tab = tab.sort_values("Cliente bueno", ascending=False)
                    n = rfm.fuente_adquisicion.value_counts()
                    tab.index = [f"{nombre(i)} ({n[i]})" for i in tab.index]
                    tab.columns = [c.replace("Cliente ", "") for c in tab.columns]
                    grafico(calor(tab * 100, ".0f", 0, 70, alto=330, sufijo=" %"))
            nota("La lectura por fuente todavía no considera lo que cuesta adquirir a cada cliente.")

            with plegable("Sensibilidad del CLV a los supuestos"):
                sens = D["clv_sens"].set_index("escenario").rename_axis("Escenario")
                nota("El monto del CLV cambia según los supuestos, por eso se informa como rango. Sin embargo, el orden de los segmentos se mantiene en los tres "
                     "escenarios. El pesimista usa 2 años, d de 12 % y una retención 10 puntos más baja, el base 3 años y d de 10 %, y el optimista 5 años, "
                     "d de 8 % y una retención 10 puntos más alta.")
                tabla(sens, fmt={"H": num, "d": pct, "Δr": lambda v: signo(v, pct(v)), "CLV_total_MM": lambda v: num(v, 1),
                                 **{c: num for c in sens.columns if c.startswith("CLV ") or c == "CLV_prom"}})
            with plegable("Tabla por segmento RFM"):
                mostrar = D["res_rfm"].set_index("segmento_rfm").rename_axis("Segmento")[
                    ["clientes", "R_prom_dias", "F_prom", "M_prom", "%_clientes", "%_venta", "%_margen", "%_del_descuento", "% socios en el segmento"]]
                tabla(mostrar, fmt={"clientes": num, "R_prom_dias": num, "F_prom": lambda v: num(v, 1), "M_prom": num,
                                    **{c: pct for c in mostrar.columns if c.startswith("%")}})

# ================================================================= 04 consumidor y marca
with tabs[3]:
    mo = D["motivos"]
    meta = D["mapa_meta"]
    capitulo("04 · Consumidor y marca", "Al socio lo mueve la conveniencia, no el descuento",
             f"Socios y no socios dan casi la misma importancia a puntos y descuentos ({num(mo.loc['puntos y descuentos', 'socio_vs_no · Socio Altiplano+'], 2)} "
             f"frente a {num(mo.loc['puntos y descuentos', 'socio_vs_no · No socio'], 2)}). Café Altiplano se diferencia por producto y ambiente, y pierde "
             "en precio, rapidez y beneficios.")
    nota("Se usan la encuesta, con 600 respuestas válidas de las que 450 se unen a clientes del CRM, y las transacciones. Todas las tablas son totales.")
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with tarjeta("Motivos de compra de socios y no socios", "Importancia de 1 a 7. El asterisco marca una diferencia significativa (Kruskal-Wallis, p < 0,05)"):
            d = mo[["socio_vs_no · No socio", "socio_vs_no · Socio Altiplano+", "socio_vs_no · p_kruskal"]].copy()
            d.columns = ["No socio", "Socio Altiplano+", "p"]
            d = d.sort_values("Socio Altiplano+")
            etiquetas = [f"{nombre(m)}{' *' if p < 0.05 else ''}" for m, p in zip(d.index, d.p)]
            fig = go.Figure()
            for grupo in ["No socio", "Socio Altiplano+"]:
                fig.add_bar(y=etiquetas, x=d[grupo], name=grupo, orientation="h", marker_color=COLOR_SOCIO[grupo],
                            hovertemplate="%{y}<br>%{x:.2f}<extra>" + grupo + "</extra>")
            lienzo(fig, H(400, 420))
            fig.update_layout(barmode="group", bargap=0.25)
            fig.update_xaxes(range=[1, 7], title="Importancia (de 1 a 7)")
            grafico(fig)
    with c2:
        with tarjeta("Mapa perceptual con PCA", f"Las dos primeras componentes explican el {pct(float(meta['var_PC1']) + float(meta['var_PC2']))} de la varianza. "
                     "Las flechas indican hacia dónde crece cada atributo"):
            mapa, cargas = D["mapa"], D["cargas"]
            radio_marcas = np.hypot(mapa.PC1, mapa.PC2).max()
            esc = radio_marcas / np.hypot(cargas.PC1, cargas.PC2).max() * 0.85
            r_etiqueta = radio_marcas * 1.3          # las etiquetas de atributos quedan fuera de la nube de marcas
            fig = go.Figure()
            angulos = np.arctan2(cargas.PC2, cargas.PC1)
            orden_ang = angulos.sort_values()
            ajuste = {}
            for a_prev, a_sig in zip(orden_ang.index[:-1], orden_ang.index[1:]):
                if orden_ang[a_sig] - orden_ang[a_prev] < 0.25:      # dos atributos casi en la misma dirección se separan
                    ajuste[a_prev], ajuste[a_sig] = -12, 12
            for a, r_ in cargas.iterrows():
                fig.add_annotation(x=r_.PC1 * esc, y=r_.PC2 * esc, ax=0, ay=0, xref="x", yref="y", axref="x", ayref="y", text="",
                                   showarrow=True, arrowhead=2, arrowsize=1, arrowwidth=1.5, arrowcolor=P["muted"], opacity=0.8)
                ang = angulos[a]
                xl, yl = np.cos(ang) * r_etiqueta, np.sin(ang) * r_etiqueta
                fig.add_scatter(x=[r_.PC1 * esc, xl], y=[r_.PC2 * esc, yl], mode="lines", line=dict(color=P["line"], width=1, dash="dot"),
                                hoverinfo="skip", showlegend=False)
                fig.add_annotation(x=xl, y=yl, text=nombre(a), showarrow=False, xanchor="left" if xl >= 0 else "right",
                                   xshift=4 if xl >= 0 else -4, yshift=ajuste.get(a, 0), font=dict(color=P["muted"], size=12))
            fig.add_scatter(x=mapa.PC1, y=mapa.PC2, mode="markers", showlegend=False, hovertext=mapa.index, hoverinfo="text",
                            marker=dict(size=18, color=[P["accent"] if m_ == "Café Altiplano" else P["blue"] for m_ in mapa.index],
                                        line=dict(color=P["surface"], width=2)))
            for m_, r_ in mapa.iterrows():
                fig.add_annotation(x=r_.PC1, y=r_.PC2, text=f"<b>{m_}</b>", showarrow=False, yshift=-21,
                                   font=dict(color=P["accent"] if m_ == "Café Altiplano" else P["ink"], size=13))
            lim = r_etiqueta * 1.12
            lienzo(fig, H(400, 440), leyenda=False, margen=dict(l=70, r=70))
            fig.update_xaxes(range=[-lim, lim], title=f"PC1 ({pct(float(meta['var_PC1']))} de la varianza)", zeroline=True, showgrid=False,
                             showticklabels=False)
            fig.update_yaxes(range=[-lim, lim], title=f"PC2 ({pct(float(meta['var_PC2']))})", zeroline=True, showgrid=False,
                             showticklabels=False, scaleanchor="x", scaleratio=1)
            grafico(fig)

    def eje_txt(s: str) -> tuple[str, str]:
        pos, neg = [re.sub(r"\s*\([+−-]\)\s*", "", p).strip() for p in str(s).split("↔")]
        unir = lambda t: " y ".join(nombre(x.strip()).lower() for x in t.split("·"))
        return unir(pos), unir(neg)

    e1p, e1n = eje_txt(meta["eje1"])
    e2p, e2n = eje_txt(meta["eje2"])
    nota(f"El eje horizontal va de {e1n}, a la izquierda, a {e1p}, a la derecha. El vertical va de {e2n}, abajo, a {e2p}, arriba. "
         f"El competidor más cercano en la percepción es {meta['competidor_cercano']}. El mapa sirve para leer quién está cerca de quién, no para "
         "interpretar distancias exactas.")
    nota("Como declaración de posicionamiento, para los habituales de oficina que buscan un café rápido y cerca del trabajo, Café Altiplano es la "
         "cafetería de especialidad que combina café de origen y calidad con retiro por la app. A diferencia de Starmont, su vecino más cercano en el mapa, lidera en "
         "café de origen (+1,18) y calidad (+0,93) frente al mejor competidor. La rapidez se promete solo cuando el rediseño del programa funcione.", True)

    with respaldo():
        c3, c4 = st.columns(2, gap="medium")
        with c3:
            with tarjeta("Importancia y desempeño para los socios", "Arriba a la derecha están las fortalezas que importan. Abajo a la derecha, las brechas prioritarias"):
                ipa = D["ipa"]
                v = ipa["ventaja vs mejor competidor"]
                fig = go.Figure(go.Scatter(
                    x=ipa["importancia socios"], y=v, mode="markers+text", text=[nombre(a) for a in ipa.index],
                    textposition=["top center" if x >= 0 else "bottom center" for x in v],
                    marker=dict(size=16, color=[P["good"] if x >= 0 else P["bad"] for x in v], line=dict(color=P["surface"], width=2)),
                    textfont=dict(color=P["ink"], size=12), customdata=ipa["mejor competidor"],
                    hovertemplate="%{text}<br>importancia %{x:.2f}<br>ventaja %{y:+.2f} frente a %{customdata}<extra></extra>", cliponaxis=False))
                fig.add_hline(y=0, line_color=P["muted"], line_width=1)
                lienzo(fig, 380, leyenda=False)
                fig.update_xaxes(title="Importancia para los socios (de 1 a 7)", range=[ipa["importancia socios"].min() - 0.5, ipa["importancia socios"].max() + 0.5])
                fig.update_yaxes(title="Ventaja frente al mejor competidor", range=[v.min() - 0.45, v.max() + 0.45])
                grafico(fig)
        with c4:
            with tarjeta("Percepción promedio de cada marca", "Escala de 1 a 7, solo entre quienes conocen la marca"):
                perc = D["perc"].drop(columns="% que la evalúa").rename(columns=nombre)
                grafico(calor(perc, ".1f", 1, 7, alto=380))

        c5, c6, c7 = st.columns([1.3, 1, 1], gap="medium")
        with c5:
            with tarjeta("Estacionalidad de las ventas por cliente", "Índice en que 1 es el mes promedio de 2024 y 2025"):
                est = D["estacionalidad"].iloc[:, 0]
                meses = ["Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic"]
                fig = go.Figure(go.Bar(x=meses, y=est.values, marker_color=[P["accent"] if x >= 1 else P["neutral"] for x in est.values],
                                       hovertemplate="%{x}<br>%{y:.2f}<extra></extra>"))
                fig.add_hline(y=1, line_color=P["muted"], line_width=1, line_dash="dot")
                lienzo(fig, 300, leyenda=False)
                fig.update_yaxes(range=[min(0.75, est.min() - 0.05), est.max() + 0.06])
                grafico(fig)
        with c6:
            with tarjeta("Venta por canal", "El ticket es casi igual en los tres"):
                cv = D["canal_venta"]
                fig = go.Figure(go.Pie(values=cv["%_venta"], labels=[nombre(i) for i in cv.index], hole=0.6, sort=False,
                                       marker=dict(colors=[P["accent"], P["warn"], P["blue"]][: len(cv)], line=dict(color=P["surface"], width=2)),
                                       textinfo="percent", texttemplate="%{percent:.0%}", textfont=dict(color="#FFFFFF", size=13)))
                lienzo(fig, 300)
                fig.update_layout(legend=dict(orientation="h", y=-0.05, yanchor="top"), margin=dict(t=10, b=10))
                grafico(fig)
        with c7:
            with tarjeta("NPS entre clientes", "Promotores menos detractores"):
                tabla(D["nps"].rename_axis("Grupo"), fmt={"NPS": num, "n": num}, alto=300)

        with plegable("Frecuencia declarada y frecuencia real"):
            nota("Quien dice comprar más seguido compra más seguido, pero la encuesta sobrestima a los más frecuentes. Por eso la demanda se dimensiona con la caja.")
            fr = D["frecuencia"].rename_axis("Frecuencia declarada")
            tabla(fr, fmt={"clientes": num, **{c: (lambda v: num(v, 2)) for c in fr.columns if c != "clientes"}})

# ================================================================= 05 personas
with tabs[4]:
    val = D["per_val"]
    pm, acc = D["per_motivos"], D["per_acciones"]
    capitulo("05 · Personas", "El programa coincide casi por completo con una sola persona",
             f"Los habituales de oficina son socios en un {pct(pp.loc['Habituales de oficina', 'pct_socios'])} y se llevan el "
             f"{pct(pp.loc['Habituales de oficina', '%_descuento'])} del descuento. Los ocasionales de ticket alto tienen el "
             f"{pct(pp.loc['Ocasionales de ticket alto', '%_CLV_total'])} del CLV y casi no están en el programa.")
    nota(f"Se eligió K = {int(float(val['K elegido']))} con K-Means por tener la mayor silhouette ({num(float(val['silhouette']), 2)}) y porque el quinto grupo, los digitales, "
         "se alcanza por otro canal. Las bases, que agrupan, son la recencia, las compras por mes, el ticket, el porcentaje digital y la antigüedad, todas estandarizadas. "
         "La condición de socio, la demografía y la encuesta son descriptores, que no entran al modelo y sirven para perfilar y alcanzar a cada grupo.")
    cartas = []
    for p, r_ in pp.iterrows():
        mot = pm.loc[p].drop(["n_encuestados", "NPS"]).astype(float).sort_values(ascending=False)
        cartas.append(
            f"<div class='persona' style='--c:{COLOR_PER[p]}'><div class='cab'><div class='nm'>{p}</div></div><div class='cuer'>"
            f"<div class='big'>{clp(r_.CLV_prom)} <small>CLV promedio</small></div>"
            + (f"<div class='mini'><b>{pct(r_['%_clientes'])}</b> clientes, <b>{pct(r_['%_CLV_total'])}</b> CLV<br>"
               f"<b>{pct(r_.pct_socios)}</b> socios, <b>{pct(r_['%_descuento'])}</b> descuento</div></div></div>"
               if PRES else
            f"<p>Son el <b>{pct(r_['%_clientes'])}</b> de los clientes y tienen el <b>{pct(r_['%_CLV_total'])}</b> del CLV. Compran {num(r_.compras_mes, 1)} "
            f"veces al mes con un ticket de {clp(r_.ticket_neto)}. El {pct(r_.pct_socios)} son socios y reciben el {pct(r_['%_descuento'])} del descuento. "
            f"Lo que más les importa es {nombre(mot.index[0]).lower()} ({num(mot.iloc[0], 1)}).</p>"
            f"<div class='acc'>{html.escape(sin_ref(acc.get(p, '')))}</div></div></div>"))
    st.markdown(f"<div class='personas'>{''.join(cartas)}</div>", unsafe_allow_html=True)

    def _burbuja():
        with tarjeta("Tamaño y valor de cada persona", "La burbuja es la venta neta"):
            g = rfm.groupby("persona").agg(clientes=("CLV", "size"), CLV_prom=("CLV", "mean"), venta=("M", "sum")).reindex(ORDEN_PER).dropna()
            g["%_clientes"] = g.clientes / g.clientes.sum() * 100
            fig = go.Figure()
            for p, r_ in g.iterrows():
                fig.add_scatter(x=[r_["%_clientes"]], y=[r_.CLV_prom], mode="markers+text", text=[envolver(p, 14)], name=p,
                                textposition="top center", cliponaxis=False, textfont=dict(color=P["ink"], size=12),
                                marker=dict(size=max(14, np.sqrt(r_.venta / g.venta.max()) * 70), color=COLOR_PER[p], opacity=0.8,
                                            line=dict(color=P["surface"], width=2)),
                                hovertemplate=p + "<br>%{x:.0f} % de los clientes<br>$%{y:,.0f}<extra></extra>")
            lienzo(fig, H(300, 400), leyenda=False, margen=dict(l=30, r=40))
            fig.update_xaxes(title="% de los clientes de la vista", range=[0, g["%_clientes"].max() * 1.25])
            fig.update_yaxes(title="CLV promedio (CLP)", range=[-g.CLV_prom.max() * 0.08, g.CLV_prom.max() * 1.45])
            grafico(fig)

    def _calor_motivos():
        with tarjeta("¿Qué le importa a cada persona?", "Encuesta, escala de 1 a 7. Cada persona tiene entre 34 y 120 encuestados"):
            mot = pm.drop(columns=["n_encuestados", "NPS"]).astype(float)
            mot.columns = [nombre(c) for c in mot.columns]
            grafico(calor(mot.T, ".1f", 1, 7, alto=H(210, 400)))

    hay_datos = aviso_filtro()
    if hay_datos and not PRES:
        c7, c8 = st.columns(2, gap="medium")
        with c7:
            _burbuja()
        with c8:
            _calor_motivos()
    elif hay_datos:
        _calor_motivos()
    with respaldo():
        if PRES and hay_datos:
            _burbuja()
        with plegable("Elección de K y robustez"):
            tabla(D["per_k"].set_index("K"), fmt={"inercia": num, "silhouette": lambda v: num(v, 3), "mejora_inercia_%": lambda v: pct(v, 1)})
            nota(f"El ARI con otras semillas es de {num(float(val['ARI promedio vs otras semillas']), 2)}, así que los grupos son estables. En cambio, el ARI "
                 f"frente a la versión con logaritmo es de {num(float(val['ARI vs versión con log']), 2)}, porque la transformación cambia parte de las asignaciones.")

# ================================================================= 06 fuentes
with tabs[5]:
    capitulo("06 · Fuentes y medios", "El último clic premia a quien no trae clientes",
             f"Búsqueda de marca, directo, orgánico y push se llevan el {pct(rs.loc[['google_search_marca', 'directo', 'organico', 'push_email_app'], '%_conversiones_last_click'].sum(), 1)} "
             f"de las conversiones, casi todas recompras. Google Maps local trae los clientes más rentables, con un CLV/CAC marginal de "
             f"{num(rs.loc['google_maps_local', 'CLV/CAC_marginal'], 1)}.")
    fm_ = D["f_marginal"]
    nota("El gasto es el que reporta la agencia en dos años, ya corregido. El CAC marginal es 100.000 CLP dividido por los clientes adicionales que trae "
         "cada 100.000 CLP de gasto semanal, con una pendiente estimada por bootstrap e intervalo del 90 %. Con controles de tendencia, estacionalidad, "
         f"eventos y los otros medios, la pendiente de Google Maps local pasa de {num(fm_.loc['google_maps_local', 'clientes_por_100mil'], 2)} a "
         f"{num(fm_.loc['google_maps_local', 'clientes_por_100mil_con_controles'], 2)}, así que no está inflada.")
    lc_, cr = D["f_lc"], D["f_credito"]
    c1, c2 = st.columns(2, gap="medium")
    with c1:
        with tarjeta("¿Sus conversiones son clientes nuevos o recompras?", "% de las conversiones digitales de cada fuente"):
            d = cr[["pct_primeras_compras", "pct_recompras"]].sort_values("pct_primeras_compras")
            fig = go.Figure()
            fig.add_bar(y=[nombre(i) for i in d.index], x=d.pct_primeras_compras * 100, name="Primera compra", orientation="h", marker_color=P["good"],
                        text=[pct(v) if v >= 0.1 else "" for v in d.pct_primeras_compras], textposition="inside", textfont=dict(color="#FFFFFF"))
            fig.add_bar(y=[nombre(i) for i in d.index], x=d.pct_recompras * 100, name="Recompra", orientation="h", marker_color=P["neutral"],
                        text=[pct(v) if v >= 0.1 else "" for v in d.pct_recompras], textposition="inside", textfont=dict(color="#FFFFFF"))
            lienzo(fig, H(380, 380))
            fig.update_layout(barmode="stack")
            fig.update_xaxes(range=[0, 100], ticksuffix=" %")
            grafico(fig)

    with c2:
        with tarjeta("Clientes adicionales por cada 100.000 CLP extra", "Pendiente con intervalo del 90 %. Si el intervalo cruza el 0, no hay evidencia de efecto"):
            mg = D["f_marginal"].sort_values("clientes_por_100mil")
            fig = go.Figure(go.Scatter(
                y=[nombre(i) for i in mg.index], x=mg.clientes_por_100mil, mode="markers",
                marker=dict(size=14, color=[P["good"] if lo > 0 else P["neutral"] for lo in mg.IC90_inf], line=dict(color=P["surface"], width=2)),
                error_x=dict(type="data", symmetric=False, array=mg.IC90_sup - mg.clientes_por_100mil, arrayminus=mg.clientes_por_100mil - mg.IC90_inf,
                             color=P["muted"], thickness=1.5, width=5),
                hovertemplate="%{y}<br>%{x:.2f} clientes<extra></extra>"))
            fig.add_vline(x=0, line_color=P["muted"], line_width=1)
            lienzo(fig, 400, leyenda=False)
            fig.update_xaxes(title="Clientes por 100.000 CLP")
            grafico(fig)
    with respaldo():
        c3, c4 = st.columns(2, gap="medium")
        pag = rs[rs.gasto_2_anios > 0].copy()
        with c4:
            with tarjeta("Crédito y gasto según la analítica web", "% de las conversiones de último clic y % del gasto en medios"):
                d = lc_[["%_conversiones", "%_gasto"]].fillna(0).sort_values("%_conversiones")
                fig = go.Figure()
                fig.add_bar(y=[nombre(i) for i in d.index], x=d["%_gasto"] * 100, name="% del gasto", orientation="h", marker_color=P["neutral"])
                fig.add_bar(y=[nombre(i) for i in d.index], x=d["%_conversiones"] * 100, name="% de conversiones", orientation="h", marker_color=P["accent"])
                lienzo(fig, 380)
                fig.update_layout(barmode="group", bargap=0.22)
                fig.update_xaxes(ticksuffix=" %")
                grafico(fig)
        with c3:
            with tarjeta("¿Se recupera lo que cuesta cada cliente?", "CLV promedio frente al CAC promedio y al CAC marginal (CLP)"):
                d = pag[["CLV_prom", "CAC_promedio", "CAC_marginal"]].dropna(how="all").sort_values("CLV_prom")
                fig = go.Figure()
                for col, nm, color in [("CAC_marginal", "CAC marginal", P["bad"]), ("CAC_promedio", "CAC promedio", P["warn"]),
                                       ("CLV_prom", "CLV promedio", P["good"])]:
                    fig.add_bar(y=[nombre(i) for i in d.index], x=d[col], name=nm, orientation="h", marker_color=color,
                                hovertemplate="%{y}<br>$%{x:,.0f}<extra>" + nm + "</extra>")
                lienzo(fig, 400)
                fig.update_layout(barmode="group", bargap=0.2, legend=dict(traceorder="reversed"))
                grafico(fig)
        nota("La vía pública se compara contra el total de altas, porque no tiene una fuente propia en el CRM.")

        seccion("Veredicto por fuente")
        t = rs[["gasto_2_anios", "%_conversiones_last_click", "%_recompras_en_su_credito", "clientes_CRM", "CLV_prom", "CAC_promedio",
                "CAC_marginal", "CLV/CAC_marginal", "veredicto"]].copy()
        t.index = [nombre(i) for i in t.index]
        t = t.rename_axis("Fuente").rename(columns={"gasto_2_anios": "Gasto en dos años", "%_conversiones_last_click": "% conversiones último clic",
                                                    "%_recompras_en_su_credito": "% recompras", "clientes_CRM": "Clientes CRM", "CLV_prom": "CLV promedio",
                                                    "CAC_promedio": "CAC promedio", "CAC_marginal": "CAC marginal", "CLV/CAC_marginal": "CLV/CAC marginal",
                                                    "veredicto": "Veredicto"})
        tabla(t, fmt={"Gasto en dos años": num, "% conversiones último clic": lambda v: pct(v, 1), "% recompras": pct, "Clientes CRM": num,
                      "CLV promedio": num, "CAC promedio": num, "CAC marginal": num, "CLV/CAC marginal": lambda v: num(v, 2)})
        with plegable("¿Por qué el MMM con adstock y saturación no se usa para repartir el presupuesto?"):
            nota("El MMM se estimó con cuatro especificaciones razonables y el medio que más aporta cambia de una a otra. Por lo tanto, con estos datos el modelo "
                 "no es estable y se usa solo como hipótesis que hay que calibrar con experimentos.")
            mmm = D["f_mmm"].rename(columns=nombre).rename_axis("Especificación")
            tabla(mmm, fmt={c: (lambda v: num(v, 2)) for c in mmm.columns})

# ================================================================= 07 programa
with tabs[6]:
    capitulo("07 · Programa Altiplano+", "El programa no genera compras, solo las premia",
             f"Antes de inscribirse, los socios ya compraban {num(autoseleccion, 1)} veces más que los no socios. Después de inscribirse su frecuencia "
             f"no cambia de forma medible, y el {pct(pct_igual)} de sus compras con descuento habría ocurrido igual.")
    nota("Se usa una diferencia en diferencias. Cada socio se compara consigo mismo W días antes y después de su inscripción, y a ese cambio se le resta "
         "el de los no socios en las mismas fechas. El margen supone un costo fijo por café, así que el descuento sale entero del margen. Un control con "
         "solo no socios activos falla la prueba placebo por regresión a la media, por lo que se usa el control amplio.")
    did_t, pl = D["p_did"], D["p_placebo"]
    if "ventana" not in st.session_state:
        st.session_state.ventana = W_BASE
    with st.container(horizontal=True, horizontal_alignment="right"):
        st.segmented_control("Ventana antes y después de inscribirse", list(did_t.index), key="ventana", selection_mode="single",
                             format_func=lambda w: f"{w} días")
    W = st.session_state.ventana or W_BASE
    r_ = did_t.loc[W]
    kpis([
        ("Socios frente a no socios, antes", f"{num(r_['compras_mes · socio antes'] / r_['compras_mes · control antes'], 1)} veces",
         "es autoselección, porque ya existía antes del programa"),
        ("Efecto en la frecuencia", f"{signo(r_['compras_mes · DiD'], num(r_['compras_mes · DiD'], 2))} compras al mes",
         f"intervalo entre {num(r_['compras_mes · IC90 inf'], 2)} y {num(r_['compras_mes · IC90 sup'], 2)}"),
        ("Efecto en el margen", f"{clp(r_['margen_mes · DiD'])} al mes",
         f"por socio, con intervalo entre {clp(r_['margen_mes · IC90 inf'])} y {clp(r_['margen_mes · IC90 sup'])}", True),
        ("Placebo antes de inscribirse", f"{num(float(pl['DiD_placebo_compras_mes']), 3)} compras",
         "cercano a 0, así que el control es comparable"),
    ])
    nota(f"Se usan {int(r_['socios'])} socios con al menos {W} días de historia antes y después de inscribirse.")

    cols = st.columns(3, gap="medium")
    for col, (nm, titulo, es_clp) in zip(cols, [("compras_mes", "Compras por mes", False), ("venta_neta_mes", "Venta neta por mes", True),
                                                ("margen_mes", "Margen por mes", True)]):
        with col:
            with tarjeta(titulo, f"La diferencia en diferencias es {clp(r_[f'{nm} · DiD']) if es_clp else num(r_[f'{nm} · DiD'], 2)}"):
                fig = go.Figure()
                for grupo, color, etiqueta in [("socio", P["accent"], "Socios"), ("control", P["neutral"], "No socios")]:
                    ys = [r_[f"{nm} · {grupo} antes"], r_[f"{nm} · {grupo} después"]]
                    fig.add_scatter(x=["Antes", "Después"], y=ys, mode="lines+markers+text", line=dict(color=color, width=4),
                                    marker=dict(size=11), name=etiqueta, cliponaxis=False,
                                    text=[clp(y) if es_clp else num(y, 2) for y in ys], textposition=["middle left", "middle right"],
                                    textfont=dict(color=P["ink"], size=12))
                lienzo(fig, H(222, 320), margen=dict(l=12, r=12))
                fig.update_xaxes(range=[-0.6, 1.6], showgrid=False)
                fig.update_yaxes(rangemode="tozero")
                grafico(fig)

    with respaldo():
        c1, c2 = st.columns([1.25, 1], gap="medium")
        with c1:
            with tarjeta("Las dos propuestas de la gerencia con el margen de 2025"):
                filas = ["pérdida de margen si la conducta no cambia (CLP)", "alza de frecuencia necesaria para no perder",
                         "alza de frecuencia medida con el 10 % actual (DiD)", "límite superior del IC90 del alza medida"]
                t_ = escg.loc[filas].copy()
                t_.index = ["Pérdida de margen si la conducta no cambia", "Alza de frecuencia necesaria para no perder",
                            "Alza medida con el 10 % actual", "Límite superior del intervalo del alza medida"]
                t_.columns = ["Duplicar el descuento", "Inscribir a todos"]
                fmt_fila = {i: (clp if "Pérdida" in i else (lambda v: pct(v, 1))) for i in t_.index}
                tabla(pd.DataFrame({c: [fmt_fila[i](v) for i, v in t_[c].items()] for c in t_.columns}, index=t_.index).rename_axis("Medida"))
                nec = escg.loc["alza de frecuencia necesaria para no perder"]
                nota(f"Para no perder margen, la frecuencia tendría que subir entre {pct(nec.min())} y {pct(nec.max())}. Con el 10 % actual se midió un alza de "
                     f"{pct(escg.loc['alza de frecuencia medida con el 10 % actual (DiD)'].iloc[0], 1)}, con un límite superior de "
                     f"{pct(escg.loc['límite superior del IC90 del alza medida'].iloc[0], 1)}. Los no socios se miden en las mismas fechas que cada socio.")
        with c2:
            with tarjeta("Costo y retorno del programa actual"):
                st.markdown(f"<div class='cuerpo'>En dos años se entregaron <b>{mm(econ['Descuento entregado a socios (2 años, CLP)'])} CLP</b> de descuento a los socios, "
                            f"equivalentes a {clp(econ['Descuento por socio al mes (CLP)'])} por socio al mes. El efecto total estimado en el margen es de "
                            f"<b>{mm(econ['Efecto total estimado en el margen (CLP)'])} CLP</b>, porque el <b>{pct(pct_igual)}</b> de las compras de los socios "
                            "habría ocurrido igual.<br><br>Con todo, la inscripción no fue aleatoria y la evidencia es cuasiexperimental. Por eso conviene "
                            "confirmarla con un experimento aleatorio antes de cambiar el programa.</div>", unsafe_allow_html=True)

# ================================================================= 08 propuestas
with tabs[7]:
    capitulo("08 · Propuestas", f"Cuatro cambios que suman {signo(tot_g['Base'], mm(tot_g['Base']))} CLP de margen en el primer año",
             f"Según el escenario, el cambio de margen de las propuestas del grupo va de {signo(tot_g['Pesimista'], mm(tot_g['Pesimista']))} a "
             f"{signo(tot_g['Optimista'], mm(tot_g['Optimista']))} CLP, mientras que las de la gerencia lo reducen incluso en su mejor caso.")
    nota("Los parámetros que vienen de los datos quedan fijos, y lo que no se puede medir es un supuesto explícito con valor pesimista, base y optimista. "
         "Para la gerencia, el pesimista es que la conducta no cambie, el base es el alza medida por la DiD y el optimista es el límite superior del intervalo.")
    DESC = {
        "Rediseño de Altiplano+ (5 % + rapidez)": ("Rediseñar Altiplano+", "Pasar del 10 % plano a un 5 % con beneficios de rapidez, como el pedido anticipado y el retiro prioritario, ya descontado su costo."),
        "Activar ocasionales de ticket alto": ("Activar a los ocasionales de ticket alto", "Un beneficio por visitas y comunicación sobre el ambiente y el café de origen."),
        "Rescate a los 30 días": ("Rescate a los 30 días", "Un recordatorio y un incentivo único para la segunda compra de los nuevos que no han vuelto."),
        "Presupuesto a Google Maps": ("Google Maps local en vez de TikTok e influencers", "Mover presupuesto hacia la fuente con mejor CLV/CAC marginal, sin gastar más."),
    }
    faltan = [k for k in DESC if k not in pr.index]
    if faltan:
        st.error(f"Faltan propuestas en propuestas_escenarios.csv, que son {', '.join(faltan)}. Se debe volver a ejecutar el notebook.")
    cartas = []
    for n_, i in enumerate([k for k in DESC if k in pr.index], start=1):
        r_ = pr.loc[i]
        color = P["good"] if r_.Base > 0 else (P["bad"] if r_.Base < 0 else P["muted"])
        cartas.append(f"<div class='prop'><span class='id'>{n_}</span><div class='nm'>{DESC[i][0]}</div>"
                      f"<div class='v' style='color:{color}'>{signo(r_.Base, mm(r_.Base))}<small> CLP</small></div>"
                      + (f"<div class='rg'>de {mm(r_.Pesimista)} a {mm(r_.Optimista)}</div></div>" if PRES else
                         f"<p>Entre {mm(r_.Pesimista)} y {mm(r_.Optimista)} CLP. {DESC[i][1]}</p></div>"))
    if PRES:
        c_props, c_graf = st.columns([1, 1.55], gap="medium")
        with c_props:
            st.markdown(f"<div class='props dos'>{''.join(cartas)}</div>", unsafe_allow_html=True)
        zona_graf = c_graf
    else:
        st.markdown(f"<div class='props'>{''.join(cartas)}</div>", unsafe_allow_html=True)
        zona_graf = st.container()

    with zona_graf, tarjeta("Cambio de margen en el primer año por propuesta", "El punto es el escenario base y la línea va del pesimista al optimista (MM CLP)"):
        d = pr / 1e6
        etiquetas = []
        for i in d.index:
            if i in DESC:
                etiquetas.append(envolver(DESC[i][0], 24))
            elif i.startswith("Total"):
                etiquetas.append("<b>Total del grupo</b>")
            else:
                etiquetas.append(envolver(i.replace(" · ", ", "), 24))
        fig = go.Figure()
        for y, (_, r_) in zip(etiquetas, d.iterrows()):
            color = P["good"] if r_.Base >= 0 else P["bad"]
            fig.add_scatter(x=[r_.Pesimista, r_.Optimista], y=[y, y], mode="lines", line=dict(color=color, width=6), opacity=0.35,
                            showlegend=False, hoverinfo="skip")
            fig.add_scatter(x=[r_.Base], y=[y], mode="markers+text", marker=dict(size=15, color=color, line=dict(color=P["surface"], width=2)),
                            text=[f"<b>{signo(r_.Base, num(r_.Base, 1))}</b>"], textposition="top center", textfont=dict(color=P["ink"], size=13),
                            showlegend=False, cliponaxis=False,
                            hovertemplate=f"{y.replace('<br>', ' ')}<br>base %{{x:.1f}} MM<br>de {num(r_.Pesimista, 1)} a {num(r_.Optimista, 1)} MM<extra></extra>")
        fig.add_vline(x=0, line_color=P["muted"], line_width=1)
        lienzo(fig, H(380, 470), leyenda=False, margen=dict(t=20))
        fig.update_xaxes(title="MM CLP", range=[d.values.min() - 1.2, d.values.max() + 1.2])
        fig.update_yaxes(autorange="reversed", showgrid=False)
        grafico(fig)
    pc = D["prop_clv"]
    nota(f"Más allá del primer año, el presupuesto a Google Maps suma en el escenario base {mm(pc.loc['Google Maps · Δ CLV', 'Base'])} CLP de CLV a "
         f"tres años, con {num(pc.loc['Google Maps · Δ clientes', 'Base'])} clientes nuevos más al año. El rescate a los 30 días suma "
         f"{mm(pc.loc['Rescate · Δ CLV', 'Base'])} CLP en el mismo escenario. En el primer año, cada cliente nuevo aporta solo medio año de margen, porque las "
         "altas llegan repartidas en el año. El rediseño de Altiplano+, la activación de los ocasionales y el rescate "
         "se validan con experimentos con grupo de control antes de aplicarlos a todos.")
    with respaldo():
        c1, c2 = st.columns([1, 1.3], gap="medium")
        with c1:
            with plegable("Tabla de escenarios (MM CLP)"):
                tabla((pr / 1e6).rename_axis("Propuesta"), fmt={c: (lambda v: num(v, 2)) for c in pr.columns}, total="Total propuestas del grupo")
        with c2:
            with plegable("Supuestos de cada propuesta"):
                sup = D["prop_sup"].set_index("propuesta").rename_axis("Propuesta")
                tabla(sup, fmt={c: (lambda v: num(v, 3)) for c in ["Pesimista", "Base", "Optimista"] if c in sup.columns}, alto=420)

# ================================================================= 09 plan 2026
with tabs[8]:
    pa, pmes, esp, pot = D["plan_anual"], D["plan_mes"], D["plan_esp"], D["plan_pot"]
    capitulo("09 · Plan de medios 2026", "Invertir donde la evidencia es sólida y experimentar donde no lo es",
             f"El plan reparte CLP {num(pa['plan 2026'].sum())}. Google Maps local más que duplica su inversión, TikTok, influencers y la vía pública bajan, "
             "y una reserva condicional espera los resultados de los experimentos del primer semestre.")
    nota("Con el modelo PESO, todos los medios del plan son pagados salvo el push y email, que es propio. El ICP es quien busca un café cerca de su oficina, "
         "el perfil del habitual de oficina y de los clientes que llegan por Google Maps local, la fuente con mayor CLV. El CAC del plan es el CPA, "
         "medido sobre el alta en el CRM, y la meta de Maps es 1,3 veces su CAC promedio porque al escalar cada cliente adicional cuesta más.")
    kpis([
        ("Presupuesto 2026", f"{mm(pa['plan 2026'].sum())} CLP", f"frente a {mm(pa['histórico anual (2024-25 ÷ 2)'].sum())} de histórico anual"),
        ("Altas esperadas", f"{num(esp.loc['TOTAL', 'altas (CAC marginal)'])} a {num(esp.loc['TOTAL', 'altas (CAC promedio)'])}",
         "del CAC marginal, prudente, al CAC promedio"),
        ("CLV de esas altas", f"{mm(esp.loc['TOTAL', 'CLV generado (CAC marginal)'])} a {mm(esp.loc['TOTAL', 'CLV generado (CAC promedio)'])}", "CLP"),
        ("Efecto detectable del experimento del rediseño", pct(pot["efecto mínimo detectable · margen/mes"]),
         f"en margen en seis meses con ajuste por período previo, frente a un efecto esperado de {signo(1, pct(pot['efecto esperado en margen si la frecuencia no cambia (rediseño)']))}", True),
    ])
    c1, c2 = st.columns([1, 1.5], gap="medium")
    with c1:
        with tarjeta("Plan 2026 frente al histórico anual", "MM CLP por medio"):
            d = pa.copy()
            etiquetas = [nombre(i) for i in d.index]
            fig = go.Figure()
            fig.add_bar(y=etiquetas, x=d["histórico anual (2024-25 ÷ 2)"].fillna(0) / 1e6, orientation="h", name="Histórico anual", marker_color=P["surface2"],
                        marker_line=dict(color=P["neutral"], width=1))
            fig.add_bar(y=etiquetas, x=d["plan 2026"] / 1e6, orientation="h", name="Plan 2026", marker_color=[COL_MED.get(m_, P["accent"]) for m_ in d.index],
                        text=[num(v / 1e6, 2) for v in d["plan 2026"]], textposition="outside", cliponaxis=False)
            lienzo(fig, H(300, 440))
            fig.update_layout(barmode="group", bargap=0.25)
            fig.update_xaxes(range=[0, max(d["plan 2026"].max(), d["histórico anual (2024-25 ÷ 2)"].max()) / 1e6 * 1.22], title="MM CLP")
            fig.update_yaxes(autorange="reversed")
            grafico(fig)
    with c2:
        with tarjeta("Inversión por mes", "La adquisición sigue la estacionalidad de las altas y la vía pública va en dos olas de experimento geográfico (MM CLP)"):
            meses = [c for c in pmes.columns if c != "TOTAL"]
            fig = go.Figure()
            for m_ in pmes.drop("TOTAL").index:
                fig.add_bar(x=meses, y=pmes.loc[m_, meses] / 1e6, name=nombre(m_), marker_color=COL_MED.get(m_, P["accent"]),
                            hovertemplate="%{x}<br>%{y:.2f} MM<extra>" + nombre(m_) + "</extra>")
            lienzo(fig, H(300, 440))
            fig.update_layout(barmode="stack", bargap=0.3)
            grafico(fig)
    with respaldo():
        with plegable("Tabla por medio y mes, que suma exactamente CLP 9.000.000"):
            t = pmes.copy()
            t.index = [nombre(i) if i != "TOTAL" else "Total" for i in t.index]
            tabla(t.rename_axis("Medio"), fmt={c: num for c in t.columns}, total="Total")

        c3, c4 = st.columns([1.35, 1], gap="medium")
        with c3:
            with tarjeta("Indicadores del plan", "Ninguno se mide con el último clic"):
                tabla(D["plan_kpis"].set_index("KPI"), alto=420)
        with c4:
            with tarjeta("Experimento principal, el rediseño de Altiplano+"):
                st.markdown("<div class='cuerpo'>La hipótesis es que si se baja el descuento del 10 % al 5 %, entonces el margen por socio aumentará, porque el descuento "
                            "casi no genera compras y el socio compra por rapidez y cercanía. Los socios se reparten al azar en dos mitades, una con el 10 % como control "
                            "y otra con el 5 % como tratamiento. La rapidez se activa en ambas, así que el descuento es la única variable que cambia y el efecto propio "
                            "de la rapidez queda sin medir. La métrica "
                            "principal es el margen por socio al mes, y la frecuencia funciona como resguardo, con una caída máxima aceptada de 4 %.<br><br>"
                            f"El experimento dura seis meses, de abril a septiembre de 2026, con una revisión del resguardo en julio. Con el ajuste por el margen previo de cada socio, "
                            f"su potencia para el efecto esperado es de {pct(pot['potencia para el efecto esperado (seis meses, ajustado)'])}. Lo complementan un experimento "
                            "geográfico de vía pública, un grupo de control sin push y pruebas A/B de la activación de ocasionales y del rescate a los 30 días.</div>", unsafe_allow_html=True)
            with tarjeta("Plan B con un recorte del 20 %", "Se corta primero lo que tiene menos evidencia de retorno"):
                pb = D["plan_b"].copy()
                pb.index = [nombre(i) if i != "TOTAL" else "Total" for i in pb.index]
                tabla(pb.rename_axis("Medio").rename(columns=lambda c: c[:1].upper() + c[1:]),
                      fmt={c: num for c in ["Plan 2026", "Plan B (−20 %)", "Corte"]}, total="Total")
