"""Menú lateral por rol. Para agregar una opción: escribirla en el diccionario del rol."""
import streamlit as st

from . import sesion
from .paginas import actividades as act
from .paginas import cargas, funcionarios, historial, usuarios


def inicio():
    st.title("Bienvenido a la Aplicación de Workload")
    st.write(
        "Workload ofrece un seguimiento eficiente y en tiempo real de las asignaciones laborales, "
        "facilitando la gestión de tareas y aumentando la productividad en distintos departamentos "
        "o equipos. Cuenta con una interfaz intuitiva que permite monitorear cargas de trabajo, "
        "asignar responsabilidades y optimizar la distribución de tareas, garantizando así una "
        "operación más organizada y eficaz."
    )
    if sesion.rol() == "Usuario":
        st.markdown(
            "### ¿Qué puedo hacer aquí?\n"
            "- **Mi Carga de Trabajo:** vea su carga (con y sin horas extra) y descárguela.\n"
            "- **Mis Datos y Actividades** (una sola ventana, con secciones arriba): período de estudio, "
            "agregar, modificar o eliminar actividades, y cargar actividades desde Excel."
        )
    else:
        st.markdown(
            "### ¿Dónde está cada cosa?\n"
            "- **📊 Cargas y Funcionarios** (una sola ventana, con secciones arriba):\n"
            "  - *Cargas de trabajo*: todas las cargas; el interruptor *Ver cargas sin horas extra* cambia el "
            "reporte; descarga en Excel.\n"
            "  - *Ficha del funcionario*: carga con y sin horas extra, descarga, datos base y actividades "
            "(editar, agregar, eliminar; el Superadmin también carga por Excel).\n"
            "  - *Ingresar período de estudio* y *Eliminar funcionario*.\n"
            "- **⚙️ Administración**: *Historial de modificaciones* y *Cuentas* (crear / modificar; el cambio de "
            "nombre se refleja en todo)."
        )


def administracion():
    """Historial y cuentas en una sola ventana."""
    st.title("Administración")
    vistas = ["📄 Historial de modificaciones", "🆕 Cuentas (crear / modificar)"]
    if st.session_state.get("vista_admin") not in vistas:
        st.session_state["vista_admin"] = vistas[0]
    vista = st.radio("Sección:", vistas, horizontal=True, key="vista_admin", label_visibility="collapsed")
    st.divider()
    if vista == vistas[0]:
        historial.mostrar_historial_modificaciones()
    else:
        usuarios.crear_cuenta()


_ADMIN = {
    "🏠 Inicio": inicio,
    sesion.ETIQUETA_GESTION: funcionarios.pagina_gestion,
    sesion.ETIQUETA_ADMIN: administracion,
}

def mis_datos():
    """Rol Usuario: período de estudio y actividades propias en una sola ventana."""
    st.title("Mis Datos y Actividades")
    vistas = ["➕ Período de estudio", "📝 Agregar actividad", "✏️ Modificar actividad",
              "🗑️ Eliminar actividad", "📤 Cargar desde Excel"]
    if st.session_state.get("vista_usuario") not in vistas:
        st.session_state["vista_usuario"] = vistas[0]
    vista = st.radio("Sección:", vistas, horizontal=True, key="vista_usuario", label_visibility="collapsed")
    st.divider()
    if vista == vistas[0]:
        funcionarios.agregar_funcionario(propio=True, titulo=False)
    elif vista == vistas[1]:
        act.agregar_actividad(propio=True, titulo=False)
    elif vista == vistas[2]:
        act.modificar_actividad(propio=True, titulo=False)
    elif vista == vistas[3]:
        act.eliminar_actividad(propio=True, titulo=False)
    else:
        act.cargar_excel_propio(titulo=False)


_USUARIO = {
    "🏠 Inicio": inicio,
    "🔍 Mi Carga de Trabajo": cargas.mi_carga,
    "📝 Mis Datos y Actividades": mis_datos,
}

MENUS = {"Superadmin": _ADMIN, "Administrador": _ADMIN, "Usuario": _USUARIO}


def menu_principal():
    rol = sesion.rol()
    st.sidebar.title("Menú Principal")
    st.sidebar.markdown(f"👤 **Usuario:** {sesion.nombre_usuario()}")
    st.sidebar.markdown(f"🔑 **Rol:** {rol}")

    opciones = MENUS.get(rol)
    if opciones is None:
        st.error("Rol no reconocido.")
    else:
        elegida = st.sidebar.radio("Selecciona una opción:", list(opciones), key=sesion.CLAVE_MENU)
        sesion.mostrar_aviso()
        opciones[elegida]()

    if st.sidebar.button("🔁 Cerrar sesión"):
        sesion.cerrar()
        st.rerun()
