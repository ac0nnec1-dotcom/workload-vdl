"""Estado de sesión (quién está logueado) y avisos que sobreviven a un st.rerun()."""
import streamlit as st

CLAVES = ("logueado", "rol", "usuario_id", "nombre_usuario", "empresa", "menu_opcion", "ficha_sel",
          "vista_gestion", "vista_admin", "vista_usuario", "_ficha_pendiente", "_vista_pendiente", "_ultima_ficha", "_ultima_mi_carga")

# Navegación: la opción elegida del menú lateral vive en st.session_state["menu_opcion"].
CLAVE_MENU = "menu_opcion"
ETIQUETA_GESTION = "📊 Cargas y Funcionarios"
ETIQUETA_ADMIN = "⚙️ Administración"
VISTA_CARGAS = "📋 Cargas de trabajo"
VISTA_FICHA = "🔍 Ficha del funcionario"
VISTA_INGRESAR = "➕ Ingresar período de estudio"
VISTA_ELIMINAR = "❌ Eliminar funcionario"
CLAVE_VISTA = "vista_gestion"


def iniciar():
    st.session_state.setdefault("logueado", False)
    st.session_state.setdefault("rol", None)
    st.session_state.setdefault("usuario_id", None)
    st.session_state.setdefault("nombre_usuario", "")


def empresa():
    return st.session_state.get("empresa")


def usuario_id():
    uid = st.session_state.get("usuario_id")
    return str(uid) if uid is not None else None


def nombre_usuario():
    return st.session_state.get("nombre_usuario") or "Desconocido"


def rol():
    return st.session_state.get("rol")


def cerrar():
    for k in CLAVES:
        st.session_state.pop(k, None)


def avisar(mensaje: str, tipo: str = "success"):
    """Guarda un mensaje para mostrarlo después del próximo st.rerun()."""
    st.session_state["_aviso"] = (tipo, mensaje)


def mostrar_aviso():
    aviso = st.session_state.pop("_aviso", None)
    if aviso:
        getattr(st, aviso[0])(aviso[1])


def abrir_ficha(etiqueta: str):
    """Callback de botón: salta a 'Funcionarios' con la persona ya seleccionada."""
    st.session_state[CLAVE_MENU] = ETIQUETA_GESTION
    st.session_state[CLAVE_VISTA] = VISTA_FICHA
    st.session_state["ficha_sel"] = etiqueta
