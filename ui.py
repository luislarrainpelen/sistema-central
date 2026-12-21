"""Configuración visual común de la app (guía de diseño, secciones 3 y 4).

Todo el CSS propio vive aquí, en un único bloque. Los colores vienen del tema
(.streamlit/config.toml), nunca del código.
"""
import streamlit as st

_CSS = """
<style>
.block-container { padding-top: 2.5rem; padding-bottom: 3rem; }
h1, h2, h3 { font-weight: 600; letter-spacing: -0.01em; }
[data-testid="stMetricValue"] { font-weight: 600; }
[data-testid="stCaptionContainer"] { opacity: 0.75; }
</style>
"""


def setup_page(title, icon=":material/eco:", wide=False):
    # Primera línea de cada página: título de la pestaña, icono, ancho y CSS mínimo
    st.set_page_config(
        page_title=title,
        page_icon=icon,
        layout="wide" if wide else "centered",
        # Con toolbarMode = "minimal" el menú (⋮) solo aparece si tiene alguna opción;
        # esta opción lo hace visible y con él el selector de tema (Claro, Oscuro, Sistema).
        menu_items={"About": "Centro de control del Sistema de conocimiento. Lee la bóveda y solo escribe en las notas de hábitos."},
    )
    st.html(_CSS)
