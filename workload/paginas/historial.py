"""Historial de modificaciones de la empresa."""
import pandas as pd
import streamlit as st

from .. import sesion
from ..config import ZONA_HORARIA
from ..db import sesion_db
from ..ui import con_errores, mostrar_tabla


@con_errores("al cargar el historial")
def mostrar_historial_modificaciones():
    empresa = sesion.empresa()
    with sesion_db() as cur:
        cur.execute(
            "SELECT usuario_id, nombre_usuario, empresa, accion, "
            "fecha "
            "FROM tb_historial_modificaciones ORDER BY fecha DESC"
        )
        filas = cur.fetchall()

    if not filas:
        st.warning(f"No hay modificaciones registradas en el esquema '{empresa}'.")
        return

    df = pd.DataFrame(filas, columns=["ID Usuario", "Nombre de Usuario", "Empresa", "Acción", "Fecha"])
    df["Acción"] = df["Acción"].astype(str).str.replace("Vió", "Vio", regex=False)  # registros viejos
    df["Fecha"] = (
        pd.to_datetime(df["Fecha"], utc=True).dt.tz_convert(ZONA_HORARIA).dt.strftime("%Y-%m-%d %H:%M:%S")
    )
    st.subheader(f"📄 Historial de Modificaciones ({empresa})")
    mostrar_tabla(df)
