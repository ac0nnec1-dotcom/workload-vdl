"""Configuración central: rutas, constantes y lectura de secretos."""
import os
from pathlib import Path

import streamlit as st

RAIZ = Path(__file__).resolve().parent.parent
ASSETS = RAIZ / "assets"

ZONA_HORARIA = "America/Costa_Rica"
ESQUEMA_PLANTILLA = "empresa5"        # esquema que se clona al crear una empresa nueva
ESQUEMA_BANCO_NACIONAL = "empresa3"   # esquema que muestra el logo del Banco Nacional
LOGO_BANCO_NACIONAL_URL = (
    "https://i.postimg.cc/cJ5n0Mww/Banco-Nacional-de-Costa-Rica-removebg-preview.png"
)
ROLES_CREABLES = ["Usuario", "Administrador"]


def secreto(nombre, defecto=None):
    """Lee un valor de .streamlit/secrets.toml o de una variable de entorno."""
    try:
        if nombre in st.secrets:
            return st.secrets[nombre]
    except Exception:
        pass
    return os.environ.get(nombre, defecto)


def database_url():
    url = secreto("DATABASE_URL")
    if not url:
        st.error(
            "Falta configurar `DATABASE_URL`. Copie `.streamlit/secrets.toml.example` "
            "a `.streamlit/secrets.toml` y complete la cadena de conexión "
            "(o defina la variable de entorno DATABASE_URL)."
        )
        st.stop()
    return url


def permitir_crear_esquemas():
    """Si es false, se oculta 'Crear nuevo esquema' en la pantalla de login."""
    return str(secreto("PERMITIR_CREAR_ESQUEMAS", "true")).strip().lower() in (
        "1", "true", "yes", "si", "sí",
    )
