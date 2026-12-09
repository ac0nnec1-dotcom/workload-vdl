"""Alta y baja de funcionarios (período de estudio)."""
import streamlit as st

from .. import sesion
from ..db import sesion_db
from ..reportes import reporte_actividades_excel
from ..servicios import (
    D, carga_sin_horas_extra, describir_cambios, eliminar_funcionario_completo, guardar_horas_laborables, horas_laborables, registrar_historial,
)
from ..ui import con_errores
from . import actividades as act
from . import cargas


@con_errores("al agregar el funcionario")
def agregar_funcionario(propio: bool = False, titulo: bool = True):
    """propio=True: el usuario registra SU período (rol Usuario).
    propio=False: Admin/Superadmin registra el de cualquier ID existente en tb_usuarios."""
    if titulo:
        st.title("Ingresar Datos del Período de Estudio")

    if propio:
        fid = sesion.usuario_id()
    else:
        fid = st.text_input("Id del funcionario")

    nombre = ""
    if fid and str(fid).isdigit():
        with sesion_db() as cur:
            cur.execute("SELECT usuario FROM tb_usuarios WHERE id = %s", (fid,))
            fila = cur.fetchone()
        if fila:
            nombre = fila[0]
            if not propio:
                st.success(f"Nombre del funcionario: {nombre}")
        else:
            st.warning("No se encontró un usuario con ese ID.")

    st.markdown("### Información del período de estudio")
    st.caption(
        "Indique cuántos días laborales hay en el período que desea evaluar "
        "(por ejemplo, 130 para medio año, 65 para un trimestre)."
    )
    dias = st.number_input("Días laborales del período de estudio", min_value=1, value=260)
    dependencia = st.text_input("Dependencia")
    puesto = st.text_input("Puesto")
    jornada = st.number_input("Jornada (Horas/día)", min_value=0.0)
    feriados = st.number_input("Feriados (Días en el período de estudio)", min_value=0.0)
    horas_extra = st.number_input("Horas extra (Total de horas extra en el período de estudio)", min_value=0.0)
    vacaciones = st.number_input("Vacaciones (Total de días disfrutados en el período de estudio)", min_value=0.0)
    incapacidades = st.number_input("Incapacidades (Días de incapacidad sin considerar días no hábiles)", min_value=0.0)
    permiso = st.number_input("Permiso (Días hábiles solicitados)", min_value=0.0)
    comentarios = st.text_area("Comentarios")

    if not st.button("Agregar Funcionario"):
        return

    if not fid or not str(fid).isdigit():
        st.warning("El Id debe ser un número.")
        return
    if not nombre:
        st.warning("El Id debe estar registrado en tb_usuarios.")
        return
    if not dependencia or not puesto:
        st.warning("Los campos Dependencia y Puesto son obligatorios.")
        return

    base, no_laborables, total = horas_laborables(
        jornada, dias, feriados, horas_extra, vacaciones, incapacidades, permiso
    )
    st.write(f"Total laborable base: {base}")
    st.write(f"Horas no laborables: {no_laborables}")
    st.write(f"Total laborable final: {total}")

    with sesion_db() as cur:
        cur.execute('SELECT 1 FROM tb_funcionarios WHERE "Id" = %s', (fid,))
        if cur.fetchone():
            st.warning(f"El Id {fid} ya tiene un funcionario registrado.")
            return

        cur.execute(
            """INSERT INTO tb_funcionarios
               ("Id", "Nombre", "Dependencia", "Puesto", "Jornada", "Feriados", "Horas_extra",
                "Vacaciones", "Incapacidades", "Permiso", "Otro/Comentarios")
               VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
            (fid, nombre, dependencia, puesto, jornada, feriados, horas_extra,
             vacaciones, incapacidades, permiso, comentarios),
        )
        carga = guardar_horas_laborables(cur, fid, total)
        registrar_historial(cur, f"Agregó el funcionario {nombre} con ID {fid}")

    if propio:
        st.success("Funcionario agregado correctamente.")
        st.write(f"Carga total de trabajo actualizada: {carga}%")
        return
    # Admin: se refresca todo (la pestaña 'Ficha' debe mostrar a la persona recién agregada).
    st.session_state["_ficha_pendiente"] = f"{fid} – {nombre}"
    st.session_state["_vista_pendiente"] = sesion.VISTA_FICHA
    sesion.avisar(f"Funcionario agregado correctamente. Carga total de trabajo: {carga}%. "
                  "Ya puede agregarle actividades en la Ficha.")
    st.rerun()


@con_errores("al eliminar el funcionario")
def eliminar_funcionario(titulo: bool = True):
    if titulo:
        st.title("Eliminar Funcionario")
    fid = st.text_input("Ingrese el ID del funcionario a eliminar")
    confirmo = st.checkbox("Confirmo que deseo eliminar a este funcionario de todas las tablas")

    if not st.button("Eliminar Funcionario"):
        return
    if not fid.isdigit():
        st.warning("El ID debe ser un número.")
        return
    if not confirmo:
        st.warning("Marque la casilla de confirmación para continuar.")
        return

    with sesion_db() as cur:
        existe = False
        for tabla, columna in (
            ("tb_funcionarios", '"Id"'),
            ("tb_usuarios", "id"),
            ("tb_actividades", "id_funcionario"),
            ("tb_carga_trabajo", "funcionario_id"),
        ):
            cur.execute(f"SELECT 1 FROM {tabla} WHERE {columna} = %s LIMIT 1", (fid,))
            if cur.fetchone():
                existe = True
                break
        if not existe:
            st.warning(f"No se encontró ningún registro con ID {fid} en las tablas relacionadas.")
            return

        eliminar_funcionario_completo(cur, fid)

    sesion.avisar(f"Funcionario con ID {fid} eliminado correctamente de todas las tablas.")
    st.rerun()


@con_errores("al cargar el funcionario")
def ficha_funcionario():
    """Ficha única: carga (con y sin horas extra) + descarga + datos base + actividades."""
    sesion.mostrar_aviso()

    with sesion_db() as cur:
        cur.execute('SELECT f."Id", COALESCE(u.usuario, f."Nombre") FROM tb_funcionarios f '
                    'LEFT JOIN tb_usuarios u ON u.id = f."Id" ORDER BY f."Id"')
        lista = cur.fetchall()
    if not lista:
        st.info("No hay funcionarios registrados. Use la sección 'Ingresar período de estudio'.")
        return

    etiquetas = {f"{i} – {n}": i for i, n in lista}
    pendiente = st.session_state.pop("_ficha_pendiente", None)
    if pendiente in etiquetas:
        st.session_state["ficha_sel"] = pendiente
    if st.session_state.get("ficha_sel") not in etiquetas:
        st.session_state.pop("ficha_sel", None)
    fid = str(etiquetas[st.selectbox("Funcionario (escriba para buscar)", list(etiquetas), key="ficha_sel")])

    with sesion_db() as cur:
        cur.execute(
            """SELECT COALESCE(u.usuario, f."Nombre"), f."Dependencia", f."Puesto", f."Jornada",
                      f."Feriados", f."Horas_extra", f."Vacaciones", f."Incapacidades", f."Permiso",
                      f."Otro/Comentarios", ct.horas_trabajo, ct.tiempo_laborado, ct.carga_total_trabajo
               FROM tb_funcionarios f
               LEFT JOIN tb_usuarios u ON u.id = f."Id"
               LEFT JOIN tb_carga_trabajo ct ON ct.funcionario_id = f."Id"
               WHERE f."Id" = %s""",
            (fid,),
        )
        fila = cur.fetchone()
        filas_carga = cargas.consultar_cargas(cur, fid=fid)
        # Se registra una vez por funcionario consultado (como la antigua 'Ver carga por Id').
        if fila and st.session_state.get("_ultima_ficha") != fid:
            registrar_historial(cur, f"Vio la carga de trabajo del funcionario {fila[0]} (ID {fid})")
            st.session_state["_ultima_ficha"] = fid
    if not fila:
        st.warning("No se encontró el funcionario.")
        return
    (nombre, dependencia, puesto, jornada, feriados, extra, vacaciones, incap, permiso,
     comentarios, horas, tiempo, carga) = fila

    # ---- carga de trabajo
    carga_sin = None
    if horas is not None:
        _, carga_sin = carga_sin_horas_extra(tiempo, horas, extra)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Horas de trabajo", f"{float(horas or 0):.2f}")
    c2.metric("Tiempo laborado", f"{float(tiempo or 0):.2f}")
    c3.metric("Carga total", f"{float(carga or 0):.2f} %")
    c4.metric("Carga sin horas extra", "N/D" if carga_sin is None else f"{float(carga_sin):.2f} %")
    if filas_carga:
        st.download_button(
            "📥 Descargar esta carga como Excel (con y sin horas extra)",
            data=cargas.excel_bytes(cargas.dataframe_cargas(filas_carga, sin_extras=True)),
            file_name=f"carga_funcionario_{fid}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            on_click=cargas.registrar_descarga,
            args=(f"Descargó la carga del funcionario {nombre} (ID {fid}) como Excel",),
        )

    # ---- información base
    st.markdown("### Información base")
    # Los días del período no se guardan: se deducen de las horas de trabajo registradas.
    if jornada and horas is not None:
        no_lab = D(vacaciones) + D(feriados) + D(incap) + D(permiso)
        dias_def = float((D(horas) - D(extra) + no_lab * D(jornada)) / D(jornada))
    else:
        dias_def = 260.0

    with st.expander("✏️ Editar información base", expanded=False):
        st.caption("Los días laborales del período no se guardan en la base: se calculan a partir de las "
                   "horas de trabajo registradas. Revíselos antes de guardar.")
        with st.form(f"form_base_{fid}"):
            nombre_n = st.text_input("Nombre", value=nombre or "")
            dependencia_n = st.text_input("Dependencia", value=dependencia or "")
            puesto_n = st.text_input("Puesto", value=puesto or "")
            dias_n = st.number_input("Días laborales del período de estudio", min_value=1.0,
                                     value=max(dias_def, 1.0), step=1.0)
            jornada_n = st.number_input("Jornada (Horas/día)", min_value=0.0, value=float(jornada or 0))
            feriados_n = st.number_input("Feriados (Días en el período)", min_value=0.0, value=float(feriados or 0))
            extra_n = st.number_input("Horas extra (Total en el período)", min_value=0.0, value=float(extra or 0))
            vacaciones_n = st.number_input("Vacaciones (Días disfrutados)", min_value=0.0, value=float(vacaciones or 0))
            incap_n = st.number_input("Incapacidades (Días)", min_value=0.0, value=float(incap or 0))
            permiso_n = st.number_input("Permiso (Días hábiles)", min_value=0.0, value=float(permiso or 0))
            comentarios_n = st.text_area("Comentarios", value=comentarios or "")
            guardar = st.form_submit_button("Guardar información base")

        if guardar:
            if not nombre_n or not dependencia_n or not puesto_n:
                st.warning("Nombre, Dependencia y Puesto son obligatorios.")
            else:
                _, _, total = horas_laborables(jornada_n, dias_n, feriados_n, extra_n, vacaciones_n, incap_n, permiso_n)
                with sesion_db() as cur:
                    cur.execute(
                        """UPDATE tb_funcionarios
                           SET "Nombre" = %s, "Dependencia" = %s, "Puesto" = %s, "Jornada" = %s,
                               "Feriados" = %s, "Horas_extra" = %s, "Vacaciones" = %s,
                               "Incapacidades" = %s, "Permiso" = %s, "Otro/Comentarios" = %s
                           WHERE "Id" = %s""",
                        (nombre_n, dependencia_n, puesto_n, jornada_n, feriados_n, extra_n,
                         vacaciones_n, incap_n, permiso_n, comentarios_n, fid),
                    )
                    cur.execute("UPDATE tb_usuarios SET usuario = %s WHERE id = %s", (nombre_n, fid))
                    guardar_horas_laborables(cur, fid, total)
                    detalle = describir_cambios([
                        ("Nombre", nombre, nombre_n), ("Dependencia", dependencia, dependencia_n),
                        ("Puesto", puesto, puesto_n), ("Jornada", jornada, jornada_n),
                        ("Feriados", feriados, feriados_n), ("Horas extra", extra, extra_n),
                        ("Vacaciones", vacaciones, vacaciones_n), ("Incapacidades", incap, incap_n),
                        ("Permiso", permiso, permiso_n), ("Comentarios", comentarios, comentarios_n),
                        ("Horas de trabajo", horas, total)])
                    registrar_historial(
                        cur, f"Modificó la información base del funcionario {nombre_n} (ID {fid})"
                             + (f" ({detalle})" if detalle else " (sin cambios)"))
                sesion.avisar("Información base guardada y carga de trabajo recalculada.")
                st.rerun()

    st.write(
        f"**Nombre:** {nombre}  ·  **Dependencia:** {dependencia}  ·  **Puesto:** {puesto}  ·  "
        f"**Jornada:** {float(jornada or 0):g} h/día  ·  **Feriados:** {float(feriados or 0):g}  ·  "
        f"**Vacaciones:** {float(vacaciones or 0):g}  ·  **Incapacidades:** {float(incap or 0):g}  ·  "
        f"**Permiso:** {float(permiso or 0):g}  ·  **Horas extra:** {float(extra or 0):g}"
    )

    # ---- actividades
    st.markdown("### Actividades")
    filas = act._actividades(fid)
    if filas:
        act.mostrar_actividades(filas)
        info = {"nombre": nombre, "id": fid, "dependencia": dependencia, "puesto": puesto,
                "jornada": jornada, "feriados": feriados, "vacaciones": vacaciones,
                "incapacidades": incap, "permiso": permiso, "horas_extra": extra,
                "horas_trabajo": horas, "tiempo_laborado": tiempo, "carga": carga, "carga_sin": carga_sin}
        st.download_button(
            "📥 Descargar actividades como reporte (Excel)",
            data=reporte_actividades_excel(sesion.empresa(), info, filas),
            file_name=f"reporte_actividades_{fid}.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            on_click=cargas.registrar_descarga,
            args=(f"Descargó el reporte de actividades del funcionario {nombre} (ID {fid})",),
        )

        numeros = [f[0] for f in filas]
        clave = f"ficha_act_{fid}"
        if st.session_state.get(clave) not in numeros:
            st.session_state.pop(clave, None)
        funciones = {f[0]: f[1] for f in filas}
        numero = st.selectbox("Seleccione la actividad a modificar", numeros, key=clave,
                              format_func=lambda n: f"{n} – {funciones[n]}")
        fila_a = next(f for f in filas if f[0] == numero)
        act.formulario_editar_actividad(fid, fila_a, "ficha", "Confirmar modificación de actividad seleccionada",
                                        con_eliminar=True)
    else:
        st.info("Este funcionario aún no tiene actividades.")
    with st.expander("➕ Agregar actividad"):
        act.formulario_nueva_actividad(fid, "nuevaact")
    if sesion.rol() == "Superadmin":
        with st.expander("📤 Cargar actividades desde Excel"):
            act.formulario_excel(fid, "excel_ficha")


def pagina_gestion():
    """Una sola ventana: cargas, ficha, alta y baja de funcionarios (selector de sección arriba)."""
    st.title("Cargas y Funcionarios")
    vistas = [sesion.VISTA_CARGAS, sesion.VISTA_FICHA, sesion.VISTA_INGRESAR, sesion.VISTA_ELIMINAR]
    pendiente = st.session_state.pop("_vista_pendiente", None)
    if pendiente in vistas:
        st.session_state[sesion.CLAVE_VISTA] = pendiente
    if st.session_state.get(sesion.CLAVE_VISTA) not in vistas:
        st.session_state[sesion.CLAVE_VISTA] = sesion.VISTA_CARGAS
    vista = st.radio("Sección:", vistas, horizontal=True, key=sesion.CLAVE_VISTA, label_visibility="collapsed")
    st.divider()
    if vista == sesion.VISTA_CARGAS:
        cargas.pagina_cargas(titulo=False)
    elif vista == sesion.VISTA_FICHA:
        ficha_funcionario()
    elif vista == sesion.VISTA_INGRESAR:
        agregar_funcionario(titulo=False)
    else:
        eliminar_funcionario(titulo=False)
