"""Punto de entrada. Ejecutar con:  streamlit run CargaSteam.py"""
import streamlit as st
from PIL import Image

from workload import sesion
from workload.config import ASSETS, ESQUEMA_BANCO_NACIONAL, LOGO_BANCO_NACIONAL_URL
from workload.menu import menu_principal
from workload.paginas.login import login

st.set_page_config(page_title="Workload", page_icon=str(ASSETS / "workload_logo_hd.png"))


def marca():
    """Logos y datos de empresa que se muestran en todas las pantallas."""
    st.image(Image.open(ASSETS / "logo.png"), width=200)

    empresa = sesion.empresa()
    if empresa == ESQUEMA_BANCO_NACIONAL:
        st.sidebar.markdown(
            f"""<div style="display:flex;align-items:center;margin-bottom:10px;">
                <img src="{LOGO_BANCO_NACIONAL_URL}" width="100" style="margin-right:10px;" />
                <span style="font-weight:bold;font-size:22px;">Banco Nacional</span></div>""",
            unsafe_allow_html=True,
        )
    elif empresa:
        st.sidebar.markdown(f"🏢 **Empresa:** {empresa}")
    st.sidebar.image(Image.open(ASSETS / "workload_logo_hd.png"), width=150)


sesion.iniciar()
marca()
if st.session_state.logueado:
    menu_principal()
else:
    login()
