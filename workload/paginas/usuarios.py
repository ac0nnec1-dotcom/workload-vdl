"""Gestión de cuentas de usuario de la empresa (Administrador y Superadmin)."""
import pandas as pd
import streamlit as st

from .. import sesion
from ..config import ROLES_CREABLES
from ..db import sesion_db
from ..servicios import describir_cambios, registrar_historial
from ..ui import con_errores, mostrar_tabla


@con_errores("al gestionar las cuentas")
def crear_cuenta():
    st.subheader("🧑‍💼 Gestión de Cuentas de Usuario")
    sesion.mostrar_aviso()

    st.markdown("### 👥 Usuarios Existentes")
    with sesion_db() as cur:
        cur.execute("SELECT id, usuario, rol FROM tb_usuarios ORDER BY id")
        filas = cur.fetchall()
    if filas:
        mostrar_tabla(pd.DataFrame(filas, columns=["ID", "Usuario", "Rol"]))
    else:
        st.info("No hay usuarios registrados en este esquema.")

    # ---- crear
    st.markdown("### ➕ Crear Nueva Cuenta")
    nuevo_id = st.text_input("ID del usuario")
    nuevo_usuario = st.text_input("Nombre de usuario")
    contrasena = st.text_input("Contraseña", type="password")
    rol = st.selectbox("Rol del usuario", ROLES_CREABLES)

    if st.button("Crear cuenta"):
        if not (nuevo_id and nuevo_usuario and contrasena):
            st.warning("Por favor completa todos los campos.")
        else:
            with sesion_db() as cur:
                cur.execute("SELECT 1 FROM tb_usuarios WHERE id = %s", (nuevo_id,))
                existe = cur.fetchone()
                if not existe:
                    cur.execute(
                        "INSERT INTO tb_usuarios (id, usuario, contrasena, rol) VALUES (%s, %s, %s, %s)",
                        (nuevo_id, nuevo_usuario, contrasena, rol),
                    )
                    registrar_historial(cur, f"Agregó el usuario {nuevo_usuario} con ID {nuevo_id}")
            if existe:
                st.warning("Ya existe un usuario con esa cédula (ID).")
            else:
                sesion.avisar(f"Usuario '{nuevo_usuario}' creado correctamente.")
                st.rerun()

    # ---- modificar
    st.markdown("### ✏️ Modificar Usuario Existente")
    st.caption("Los campos de nombre y contraseña que deje vacíos conservan su valor actual.")
    id_mod = st.number_input("ID del usuario a modificar", min_value=1, step=1)
    nuevo_nombre = st.text_input("Nuevo nombre de usuario", key="mod_nombre")
    nueva_pass = st.text_input("Nueva contraseña", type="password", key="mod_pass")
    nuevo_rol = st.selectbox("Nuevo rol", ROLES_CREABLES, key="mod_rol")

    if st.button("Actualizar usuario"):
        id_mod = str(int(id_mod))
        with sesion_db() as cur:
            cur.execute("SELECT usuario, rol FROM tb_usuarios WHERE id = %s", (id_mod,))
            antes = cur.fetchone()
            existe = antes is not None
            if existe:
                cur.execute(
                    """UPDATE tb_usuarios
                       SET usuario = COALESCE(NULLIF(%s, ''), usuario),
                           contrasena = COALESCE(NULLIF(%s, ''), contrasena),
                           rol = %s
                       WHERE id = %s""",
                    (nuevo_nombre, nueva_pass, nuevo_rol, id_mod),
                )
                if nuevo_nombre:
                    # El nombre también vive en tb_funcionarios (lo usan los reportes de cargas).
                    cur.execute('UPDATE tb_funcionarios SET "Nombre" = %s WHERE "Id" = %s', (nuevo_nombre, id_mod))
                detalle = describir_cambios([("Nombre", antes[0], nuevo_nombre or antes[0]),
                                             ("Rol", antes[1], nuevo_rol)])
                if nueva_pass:
                    detalle = (detalle + "; " if detalle else "") + "contraseña cambiada"
                registrar_historial(
                    cur, f"Modificó la cuenta del usuario con ID {id_mod}" + (f" ({detalle})" if detalle else " (sin cambios)"))
        if not existe:
            st.warning("No existe un usuario con ese ID.")
        else:
            if id_mod == sesion.usuario_id():
                st.session_state.rol = nuevo_rol
            sesion.avisar("Usuario actualizado correctamente.")
            st.rerun()
