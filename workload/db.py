"""Acceso a PostgreSQL con un esquema por empresa.

Uso típico en una página:

    with sesion_db() as cur:            # esquema = empresa de la sesión
        cur.execute("SELECT ... FROM tb_funcionarios WHERE \"Id\" = %s", (fid,))
        ...
    # al salir del bloque se hace commit (o rollback si hubo error)

Las tablas se escriben SIN prefijo de esquema: `SET LOCAL search_path` apunta
al esquema de la empresa durante la transacción.
"""
from contextlib import contextmanager

import psycopg2
import streamlit as st
from psycopg2 import sql

from . import sesion
from .config import database_url


def _conectar():
    return psycopg2.connect(database_url())


@st.cache_data(ttl=60, show_spinner=False)
def listar_esquemas() -> list[str]:
    conn = _conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(
                """
                SELECT schema_name FROM information_schema.schemata
                WHERE schema_name NOT IN ('information_schema', 'pg_catalog', 'public')
                  AND schema_name NOT LIKE 'pg_%'
                ORDER BY schema_name
                """
            )
            return [fila[0] for fila in cur.fetchall()]
    finally:
        conn.close()


def refrescar_esquemas():
    listar_esquemas.clear()


@contextmanager
def sesion_db(esquema: str | None = None):
    """Entrega un cursor con search_path en el esquema indicado (por defecto, el de la sesión)."""
    esquema = esquema or sesion.empresa()
    if not esquema:
        raise ValueError("No se ha seleccionado una empresa.")
    if esquema not in listar_esquemas():
        raise ValueError(f"El esquema '{esquema}' no es válido.")

    conn = _conectar()
    try:
        cur = conn.cursor()
        cur.execute(sql.SQL("SET LOCAL search_path TO {}").format(sql.Identifier(esquema)))
        yield cur
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def clonar_esquema(origen: str, destino: str):
    """Crea `destino` y copia estructura y datos de todas las tablas de `origen` (una sola transacción)."""
    conn = _conectar()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT table_name FROM information_schema.tables "
                "WHERE table_schema = %s AND table_type = 'BASE TABLE'",
                (origen,),
            )
            tablas = [f[0] for f in cur.fetchall()]
            cur.execute(sql.SQL("CREATE SCHEMA {}").format(sql.Identifier(destino)))
            for t in tablas:
                o = sql.SQL("{}.{}").format(sql.Identifier(origen), sql.Identifier(t))
                d = sql.SQL("{}.{}").format(sql.Identifier(destino), sql.Identifier(t))
                cur.execute(sql.SQL("CREATE TABLE {} (LIKE {} INCLUDING ALL)").format(d, o))
                cur.execute(sql.SQL("INSERT INTO {} SELECT * FROM {}").format(d, o))
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    refrescar_esquemas()
