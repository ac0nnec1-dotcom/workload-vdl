"""Inicio de sesión y creación de esquemas (empresas)."""
import streamlit as st

from .. import sesion
from ..config import ESQUEMA_PLANTILLA, permitir_crear_esquemas
from ..db import clonar_esquema, listar_esquemas, sesion_db


def _crear_esquema(nombre: str):
    if not nombre.isidentifier():
        st.warning("El nombre no es válido: use solo letras, números o guion bajo, sin empezar con número.")
        return
    if nombre in listar_esquemas():
        st.warning(f"El esquema '{nombre}' ya existe.")
        return
    try:
        clonar_esquema(ESQUEMA_PLANTILLA, nombre)
        st.success(f"Esquema '{nombre}' creado correctamente ✅")
    except Exception as e:  # noqa: BLE001
        st.error(f"No se pudo crear el esquema: {e}")


def login():
    st.title("🔐 Inicio de Sesión")

    empresas = [e for e in listar_esquemas() if e != ESQUEMA_PLANTILLA]
    empresa = st.selectbox("Selecciona la empresa a la que perteneces", empresas)

    if permitir_crear_esquemas():
        with st.sidebar.expander("➕ Crear nuevo esquema"):
            nuevo = st.text_input("Nombre del nuevo esquema")
            if st.button("Crear esquema"):
                if nuevo:
                    _crear_esquema(nuevo.strip().lower())
                else:
                    st.warning("Debe ingresar un nombre para el esquema.")

    id_usuario = st.text_input("ID de Usuario")
    contrasena = st.text_input("Contraseña", type="password")

    if not st.button("Iniciar Sesión"):
        return
    if not (id_usuario and contrasena):
        st.warning("Por favor, completa todos los campos.")
        return

    if not id_usuario.strip().isdigit():
        st.error("ID o contraseña incorrectos.")
        return

    try:
        with sesion_db(empresa) as cur:
            cur.execute(
                "SELECT usuario, rol FROM tb_usuarios "
                "WHERE id = %s AND contrasena = %s",
                (id_usuario.strip(), contrasena),
            )
            resultado = cur.fetchone()
    except Exception as e:  # noqa: BLE001
        st.error(f"Error al conectar a la base de datos: {e}")
        return

    if not resultado:
        st.error("ID o contraseña incorrectos.")
        return

    nombre, rol = resultado
    st.session_state.update(
        logueado=True, rol=rol, usuario_id=id_usuario.strip(), nombre_usuario=nombre, empresa=empresa
    )
    st.rerun()
