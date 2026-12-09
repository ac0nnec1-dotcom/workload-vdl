"""Agregar, modificar, eliminar y cargar por Excel las actividades de un funcionario.

Cada función recibe `propio`:
  - True  -> el funcionario es el usuario logueado (rol Usuario).
  - False -> Admin/Superadmin escribe el ID del funcionario.
"""
import pandas as pd
import streamlit as st

from .. import sesion
from ..db import sesion_db
from ..servicios import (
    D, MSG_TIEMPOS, a_horas, actualizar_actividad, borrar_actividad, insertar_actividad,
    describir_cambios, recalcular_carga, registrar_historial, tiempo_por_actividad, tiempos_ordenados,
)
from ..ui import con_errores, mostrar_tabla

COLUMNAS_EXCEL = ["funcion", "cantidad", "tiempo_minimo", "tiempo_medio",
                  "tiempo_maximo", "unidad", "comentarios"]


def _pedir_funcionario(propio: bool, key: str):
    """Devuelve el ID del funcionario a trabajar, o None si aún no se puede continuar."""
    if propio:
        return sesion.usuario_id()
    fid = st.text_input("ID del funcionario:", key=key)
    if not fid:
        return None
    if not fid.isdigit():
        st.warning("El ID debe ser un número.")
        return None
    with sesion_db() as cur:
        cur.execute('SELECT 1 FROM tb_funcionarios WHERE "Id" = %s', (fid,))
        if not cur.fetchone():
            st.warning(f"El ID {fid} no existe en la base de datos.")
            return None
    return fid


def _actividades(fid) -> list[tuple]:
    with sesion_db() as cur:
        cur.execute(
            """SELECT numero_actividad, funcion, cantidad, tiempo_minimo, tiempo_medio,
                      tiempo_maximo, tiempo_por_actividad, unidad, comentarios
               FROM tb_actividades WHERE id_funcionario = %s ORDER BY numero_actividad""",
            (fid,),
        )
        return cur.fetchall()


def _mostrar_tabla(filas):
    df = pd.DataFrame(
        filas,
        columns=["Número", "Función", "Cantidad", "Tiempo mínimo (hrs)", "Tiempo medio (hrs)",
                 "Tiempo máximo (hrs)", "Tiempo por actividad (hrs)", "Unidad", "Comentarios"],
    )
    for col in df.columns[2:7]:
        df[col] = df[col].astype(float)
    mostrar_tabla(df)


def _elegir_actividad(propio: bool, key: str):
    """Pide funcionario, muestra sus actividades y devuelve (fid, filas) o (None, None)."""
    fid = _pedir_funcionario(propio, key)
    if not fid:
        return None, None
    filas = _actividades(fid)
    if not filas:
        st.warning("No hay actividades registradas." if propio
                   else f"El funcionario con ID {fid} no tiene actividades registradas.")
        return None, None
    _mostrar_tabla(filas)
    return fid, filas


# ------------------------------------------------ formularios compartidos
def _num(key, n):
    return f"{key}_{n}"


def formulario_nueva_actividad(fid, key: str) -> None:
    """Campos + botón para agregar una actividad al funcionario `fid`.
    Lo usan la pantalla 'Agregar Actividad' y el formulario unificado del funcionario."""
    n = st.session_state.get(f"{key}_n", 0)  # al guardar, n sube y los campos quedan vacíos
    k = _num(key, n)
    funcion = st.text_input("Función de la actividad:", key=f"fn_{k}")
    cantidad = st.number_input("Cantidad de veces realizada:", min_value=1, step=1, key=f"ca_{k}")
    minimo = st.number_input("Tiempo mínimo:", min_value=0.0, step=0.1, key=f"mi_{k}")
    medio = st.number_input("Tiempo medio:", min_value=0.0, step=0.1, key=f"me_{k}")
    maximo = st.number_input("Tiempo máximo:", min_value=0.0, step=0.1, key=f"ma_{k}")
    unidad = st.selectbox("Unidad (minutos u horas):", ["minutos", "horas"], key=f"un_{k}")
    comentarios = st.text_area("Comentarios de la actividad:", key=f"co_{k}")

    if not st.button("Agregar Actividad", key=f"bt_{k}"):
        return
    if not fid:
        st.warning("Indique el ID del funcionario.")
        return
    if not funcion:
        st.warning("La función de la actividad es obligatoria.")
        return
    if not tiempos_ordenados(minimo, medio, maximo):
        st.warning(MSG_TIEMPOS)
        return

    minimo, medio, maximo = (a_horas(v, unidad) for v in (minimo, medio, maximo))
    with sesion_db() as cur:
        numero = insertar_actividad(cur, fid, funcion, cantidad, minimo, medio, maximo, unidad, comentarios)
        recalcular_carga(cur, fid)
        registrar_historial(cur, f"Agregó actividad {numero} para el funcionario con ID {fid}")
    st.session_state[f"{key}_n"] = n + 1
    sesion.avisar(f"Actividad {numero} agregada correctamente y tiempo laborado actualizado.")
    st.rerun()


def formulario_editar_actividad(fid, fila, key: str, texto_guardar: str, con_eliminar: bool = False) -> None:
    """Campos + botones para modificar (y opcionalmente eliminar) una actividad existente.
    `fila` = (numero, funcion, cantidad, min, medio, max, tiempo_por_actividad, unidad, comentarios)."""
    numero, funcion, cantidad, minimo, medio, maximo, _, unidad, comentarios = fila
    k = f"{key}_{fid}_{numero}"  # al cambiar de actividad los campos se reinician con sus valores
    funcion_n = st.text_input("Función", value=funcion or "", key=f"fn_{k}")
    cantidad_n = st.number_input("Cantidad", value=int(cantidad or 0), min_value=0, key=f"ca_{k}")
    minimo_n = st.number_input("Tiempo mínimo (hrs)", value=float(minimo or 0), min_value=0.0, step=0.1, key=f"mi_{k}")
    medio_n = st.number_input("Tiempo medio (hrs)", value=float(medio or 0), min_value=0.0, step=0.1, key=f"me_{k}")
    maximo_n = st.number_input("Tiempo máximo (hrs)", value=float(maximo or 0), min_value=0.0, step=0.1, key=f"ma_{k}")
    unidad_n = st.text_input("Unidad", value=unidad or "", key=f"un_{k}")
    comentarios_n = st.text_area("Comentarios", value=comentarios or "", key=f"co_{k}")

    if st.button(texto_guardar, key=f"gu_{k}"):
        if not funcion_n or not unidad_n:
            st.warning("Por favor, completa todos los campos obligatorios.")
        elif not tiempos_ordenados(minimo_n, medio_n, maximo_n):
            st.warning(MSG_TIEMPOS)
        else:
            with sesion_db() as cur:
                actualizar_actividad(cur, fid, numero, funcion_n, cantidad_n, minimo_n, medio_n,
                                     maximo_n, unidad_n, comentarios_n)
                recalcular_carga(cur, fid)
                detalle = describir_cambios([
                    ("Función", funcion, funcion_n), ("Cantidad", cantidad, cantidad_n),
                    ("Tiempo mínimo (h)", minimo, minimo_n), ("Tiempo medio (h)", medio, medio_n),
                    ("Tiempo máximo (h)", maximo, maximo_n), ("Unidad", unidad, unidad_n),
                    ("Comentarios", comentarios, comentarios_n)])
                registrar_historial(cur, f"Modificó la actividad {numero} del funcionario con ID {fid}"
                                         + (f" ({detalle})" if detalle else " (sin cambios)"))
            sesion.avisar(f"La actividad {numero} ha sido modificada correctamente. Carga laboral actualizada.")
            st.rerun()

    if con_eliminar:
        confirmo = st.checkbox("Confirmo que deseo eliminar esta actividad", key=f"cf_{k}")
        if st.button("Eliminar actividad", key=f"el_{k}"):
            if not confirmo:
                st.warning("Marque la casilla de confirmación para eliminar.")
            else:
                with sesion_db() as cur:
                    borrada = borrar_actividad(cur, fid, numero)
                    if borrada:
                        recalcular_carga(cur, fid)
                        registrar_historial(cur, f"Eliminó la actividad {numero} para el funcionario {fid}")
                if borrada:
                    sesion.avisar(f"La actividad {numero} ha sido eliminada correctamente. Carga laboral actualizada.")
                    st.rerun()
                st.warning(f"No se pudo encontrar la actividad {numero}.")


def mostrar_actividades(filas) -> None:
    _mostrar_tabla(filas)


# ---------------------------------------------------------------- agregar
@con_errores("al agregar la actividad")
def agregar_actividad(propio: bool = False, titulo: bool = True):
    if titulo:
        st.title("Agregar Nueva Actividad")
    fid = _pedir_funcionario(propio, "agregar_act_id")
    formulario_nueva_actividad(fid, "agregar")


# -------------------------------------------------------------- modificar
@con_errores("al modificar la actividad")
def modificar_actividad(propio: bool = False, titulo: bool = True):
    if titulo:
        st.title("Modificar Actividad")
    fid, filas = _elegir_actividad(propio, "modificar_act_id")
    if not fid:
        return
    numero = st.selectbox("Seleccione la actividad a modificar", [f[0] for f in filas])
    fila = next(f for f in filas if f[0] == numero)
    formulario_editar_actividad(fid, fila, "modificar", "Confirmar modificación de actividad seleccionada")


# --------------------------------------------------------------- eliminar
@con_errores("al eliminar la actividad")
def eliminar_actividad(propio: bool = False, titulo: bool = True):
    if titulo:
        st.title("Eliminar Actividad")
    fid, filas = _elegir_actividad(propio, "eliminar_act_id")
    if not fid:
        return

    numero = st.selectbox("Seleccione la actividad a eliminar", [f[0] for f in filas])
    if not st.button("Confirmar eliminación de actividad seleccionada"):
        return

    with sesion_db() as cur:
        borrada = borrar_actividad(cur, fid, numero)
        if borrada:
            recalcular_carga(cur, fid)
            registrar_historial(cur, f"Eliminó la actividad {numero} para el funcionario {fid}")
    if not borrada:
        st.warning(f"No se pudo encontrar la actividad {numero}.")
        return
    st.success(f"La actividad {numero} ha sido eliminada correctamente. Carga laboral actualizada.")


# ------------------------------------------------------------------ excel
@con_errores("al procesar el archivo")
def formulario_excel(fid, key: str, propio: bool = False):
    """Subida de actividades desde Excel para el funcionario `fid`."""
    archivo = st.file_uploader("Sube un archivo Excel con las actividades", type=["xlsx"], key=f"up_{key}")
    if not archivo:
        st.caption("Columnas requeridas: " + ", ".join(COLUMNAS_EXCEL))
        return
    if not fid:
        return

    df = pd.read_excel(archivo)
    faltan = [c for c in COLUMNAS_EXCEL if c not in df.columns]
    if faltan:
        st.error("El archivo debe contener las columnas: " + ", ".join(COLUMNAS_EXCEL))
        return

    df = df.dropna(subset=["funcion"])
    if df.empty:
        st.warning("El archivo no tiene filas con función.")
        return

    if not st.button("Cargar actividades del archivo", key=f"bt_{key}"):
        st.caption(f"El archivo tiene {len(df)} actividades listas para cargar.")
        return

    with sesion_db() as cur:
        for fila in df.itertuples(index=False):
            unidad = str(fila.unidad).strip().lower() if pd.notna(fila.unidad) else "horas"
            cantidad = fila.cantidad if pd.notna(fila.cantidad) else 0
            minimo, medio, maximo = (
                a_horas(v if pd.notna(v) else 0, unidad)
                for v in (fila.tiempo_minimo, fila.tiempo_medio, fila.tiempo_maximo)
            )
            comentarios = fila.comentarios if pd.notna(fila.comentarios) else None
            insertar_actividad(cur, fid, fila.funcion, cantidad, minimo, medio, maximo, unidad, comentarios)

        recalcular_carga(cur, fid)
        prefijo = "Subió" if propio else f"{sesion.rol()} subió"
        registrar_historial(cur, f"{prefijo} actividades para el funcionario con ID {fid}")
    sesion.avisar(f"{len(df)} actividades cargadas y registradas en el historial.")
    st.rerun()


def cargar_excel_propio(titulo: bool = True):
    """Rol Usuario: carga de actividades desde Excel para sí mismo."""
    if titulo:
        st.title("Cargar Actividades desde Excel")
    formulario_excel(sesion.usuario_id(), "excel_mio", propio=True)
