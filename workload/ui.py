"""Utilidades de interfaz compartidas por las páginas."""
import functools

import streamlit as st


def con_errores(contexto: str):
    """Decorador: muestra un st.error legible si la página lanza una excepción."""

    def decorador(funcion):
        @functools.wraps(funcion)
        def envoltura(*args, **kwargs):
            try:
                return funcion(*args, **kwargs)
            except Exception as e:  # noqa: BLE001 - se muestra al usuario
                st.error(f"Error {contexto}: {e}")

        return envoltura

    return decorador


def mostrar_tabla(df):
    """Muestra un DataFrame. Si Windows bloquea pyarrow (Smart App Control / App Control),
    st.dataframe falla; en ese caso se dibuja una tabla HTML equivalente."""
    try:
        st.dataframe(df, width="stretch")
    except (ImportError, OSError):
        st.markdown(
            df.to_html(index=False, border=0, classes="tabla-workload", na_rep=""),
            unsafe_allow_html=True,
        )
