"""Cargas de trabajo: reporte general (con o sin horas extra) y utilidades de exportación."""
import io

import pandas as pd
import streamlit as st
from openpyxl.utils import get_column_letter

from .. import sesion
from ..db import sesion_db
from ..servicios import carga_sin_horas_extra, registrar_historial
from ..ui import con_errores, mostrar_tabla

COLUMNAS_NORMAL = ["Identificación del funcionario", "Nombre del funcionario", "Dependencia",
                   "Carga total de trabajo (%)", "Horas de trabajo", "Tiempo laborado"]
COLUMNAS_SIN_EXTRAS = ["Identificación del funcionario", "Nombre del funcionario", "Dependencia",
                       "Horas extra", "Horas de trabajo (con extras)", "Horas de trabajo (sin extras)",
                       "Tiempo laborado", "Carga con horas extra (%)", "Carga sin horas extra (%)"]


def excel_bytes(df: pd.DataFrame) -> bytes:
    salida = io.BytesIO()
    with pd.ExcelWriter(salida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="CargasTrabajo")
        hoja = writer.sheets["CargasTrabajo"]
        for i, col in enumerate(df.columns, start=1):
            ancho = max(df[col].astype(str).map(len).max(), len(col)) + 5
            hoja.column_dimensions[get_column_letter(i)].width = ancho
    return salida.getvalue()


@con_errores("al registrar la descarga")
def registrar_descarga(accion: str):
    with sesion_db() as cur:
        registrar_historial(cur, accion)


def consultar_cargas(cur, dependencia: str = "Todas", direccion: str = "ASC", fid=None):
    """Filas: id, nombre, dependencia, carga_total, horas_trabajo, tiempo_laborado, horas_extra.
    El nombre sale de tb_usuarios (donde se edita) y, si no existe, de tb_funcionarios."""
    consulta = """
        SELECT ct.funcionario_id, COALESCE(u.usuario, f."Nombre"), f."Dependencia",
               ct.carga_total_trabajo, ct.horas_trabajo, ct.tiempo_laborado, f."Horas_extra"
        FROM tb_carga_trabajo ct
        JOIN tb_funcionarios f ON ct.funcionario_id = f."Id"
        LEFT JOIN tb_usuarios u ON u.id = ct.funcionario_id
    """
    condiciones, params = [], []
    if fid is not None:
        condiciones.append("ct.funcionario_id = %s")
        params.append(fid)
    if dependencia != "Todas":
        condiciones.append('f."Dependencia" = %s')
        params.append(dependencia)
    if condiciones:
        consulta += " WHERE " + " AND ".join(condiciones)
    consulta += f" ORDER BY ct.funcionario_id {'DESC' if direccion == 'DESC' else 'ASC'}"
    cur.execute(consulta, params)
    return cur.fetchall()


def dataframe_cargas(filas, sin_extras: bool) -> pd.DataFrame:
    """Sin extras: agrega horas extra y la carga que tendría cada funcionario sin ellas
    (tiempo laborado / (horas de trabajo - horas extra) x 100)."""
    if not sin_extras:
        return pd.DataFrame([f[:6] for f in filas], columns=COLUMNAS_NORMAL)
    datos = []
    for fid, nombre, dependencia, carga, horas, tiempo, extra in filas:
        horas_sin, carga_sin = carga_sin_horas_extra(tiempo, horas, extra)
        datos.append((
            fid, nombre, dependencia, float(extra or 0), float(horas or 0), float(horas_sin),
            float(tiempo or 0), float(carga) if carga is not None else None,
            float(carga_sin) if carga_sin is not None else None,
        ))
    return pd.DataFrame(datos, columns=COLUMNAS_SIN_EXTRAS)


@con_errores("al consultar la base de datos")
def pagina_cargas(titulo: bool = True):
    if titulo:
        st.title("Cargas de Trabajo")
    sin_extras = st.toggle(
        "Ver cargas sin horas extra",
        help="Muestra el nivel de carga que tendría cada funcionario si no realizara horas extra: "
             "tiempo laborado ÷ (horas de trabajo − horas extra) × 100.",
    )
    if sin_extras:
        st.caption("Carga sin horas extra = tiempo laborado ÷ (horas de trabajo − horas extra) × 100.")

    orden = st.radio("Ordenar por ID del funcionario:", ["Ascendente", "Descendente"], horizontal=True)
    direccion = "ASC" if orden == "Ascendente" else "DESC"

    with sesion_db() as cur:
        cur.execute('SELECT DISTINCT "Dependencia" FROM tb_funcionarios ORDER BY "Dependencia"')
        dependencias = [f[0] for f in cur.fetchall() if f[0] is not None]
        dependencia = st.selectbox("Filtrar por dependencia:", ["Todas"] + dependencias)
        filas = consultar_cargas(cur, dependencia, direccion)

        # Se registra la consulta una vez por combinación de filtros (no en cada rerun).
        marca = (sin_extras, dependencia, direccion)
        if st.session_state.get("_ultima_vista_cargas") != marca:
            filtro = f" filtradas por dependencia: {dependencia}" if dependencia != "Todas" else ""
            que = "el reporte de cargas sin horas extra" if sin_extras else "todas las cargas de trabajo"
            registrar_historial(cur, f"Vio {que}{filtro}")
            st.session_state["_ultima_vista_cargas"] = marca

    if not filas:
        st.info("No se encontraron registros para los criterios seleccionados.")
        return

    df = dataframe_cargas(filas, sin_extras)
    mostrar_tabla(df)

    if sin_extras:
        nombre_archivo, accion = "cargas_sin_horas_extra.xlsx", "Descargó el reporte de cargas sin horas extra como Excel"
    else:
        nombre_archivo, accion = "cargas_trabajo.xlsx", "Descargó las cargas de trabajo como Excel"
    st.download_button(
        "📥 Descargar como Excel", data=excel_bytes(df), file_name=nombre_archivo,
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click=registrar_descarga, args=(accion,),
    )

    st.markdown("---")
    st.markdown("**Ver o modificar a un funcionario** (datos base y actividades en una sola ventana)")
    etiquetas = [f"{f[0]} – {f[1]}" for f in filas]
    elegido = st.selectbox("Funcionario (escriba para buscar)", etiquetas, key="cargas_abrir")
    st.button("Abrir ficha del funcionario ➜", on_click=sesion.abrir_ficha, args=(elegido,))


@con_errores("al consultar su carga de trabajo")
def mi_carga():
    """Rol Usuario: ve SOLO su propia carga (con y sin horas extra) y la puede descargar."""
    st.title("Mi Carga de Trabajo")
    fid = sesion.usuario_id()
    with sesion_db() as cur:
        filas = consultar_cargas(cur, fid=fid)
        if filas and st.session_state.get("_ultima_mi_carga") != fid:
            registrar_historial(cur, f"Vio su propia carga de trabajo (ID {fid})")
            st.session_state["_ultima_mi_carga"] = fid
    if not filas:
        st.info("Aún no tiene una carga registrada. Ingrese sus datos del período de estudio y sus actividades.")
        return

    _, nombre, dependencia, carga, horas, tiempo, extra = filas[0]
    _, carga_sin = carga_sin_horas_extra(tiempo, horas, extra)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Horas de trabajo", f"{float(horas or 0):.2f}")
    c2.metric("Tiempo laborado", f"{float(tiempo or 0):.2f}")
    c3.metric("Carga total", f"{float(carga or 0):.2f} %")
    c4.metric("Carga sin horas extra", "N/D" if carga_sin is None else f"{float(carga_sin):.2f} %")

    df = dataframe_cargas(filas, sin_extras=True)
    mostrar_tabla(df)
    st.download_button(
        "📥 Descargar mi carga como Excel", data=excel_bytes(df), file_name="mi_carga_de_trabajo.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        on_click=registrar_descarga, args=("Descargó su propia carga de trabajo como Excel",),
    )
