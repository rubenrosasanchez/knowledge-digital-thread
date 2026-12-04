"""Punto de entrada de la interfaz web.

Por ahora solo muestra si Fuseki está accesible; las pantallas de explorador,
cobertura e impacto llegan con E5 y E6.
"""

import streamlit as st

from dt import __version__
from dt.store.health import fuseki_is_up, fuseki_url

st.set_page_config(page_title="Digital Thread", layout="wide")
st.title("Digital Thread")
st.caption(f"dt {__version__}")

url = fuseki_url()
if fuseki_is_up(url):
    st.success(f"Fuseki accesible en {url}")
else:
    st.error(f"No se puede conectar con Fuseki en {url}")
