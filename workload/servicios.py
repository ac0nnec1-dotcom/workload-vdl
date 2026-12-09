"""Reglas de negocio compartidas: fórmulas, recálculo de la carga e historial.

Todas las funciones que reciben `cur` deben llamarse dentro de `with sesion_db() as cur:`
para que todo el cambio quede en una sola transacción.
"""
from decimal import Decimal

from . import sesion


def D(valor) -> Decimal:
    """Convierte a Decimal sin arrastrar errores de punto flotante (None -> 0)."""
    return Decimal(0) if valor is None else Decimal(str(valor))


Q6 = Decimal("0.000001")  # escala de las columnas DECIMAL(18,6)


def a_horas(valor, unidad: str) -> Decimal:
    """Los tiempos se guardan siempre en horas; si vienen en minutos se convierten."""
    valor = D(valor)
    return (valor / 60 if unidad == "minutos" else valor).quantize(Q6)


def tiempo_por_actividad(minimo, medio, maximo, cantidad) -> Decimal:
    """Estimación PERT: (mín + 4·medio + máx) / 6, multiplicada por la cantidad."""
    return ((D(minimo) + 4 * D(medio) + D(maximo)) / 6 * D(cantidad)).quantize(Q6)


def tiempos_ordenados(minimo, medio, maximo) -> bool:
    return minimo <= medio <= maximo


MSG_TIEMPOS = (
    "El tiempo mínimo no puede ser mayor que el medio o el máximo, "
    "y el medio no puede ser mayor que el máximo."
)


def horas_laborables(jornada, dias, feriados, horas_extra, vacaciones, incapacidades, permiso):
    """Devuelve (base, no_laborables, total) del período de estudio."""
    base = D(jornada) * D(dias)
    no_laborables = (D(vacaciones) + D(feriados) + D(incapacidades) + D(permiso)) * D(jornada)
    return base, no_laborables, (base + D(horas_extra) - no_laborables).quantize(Decimal("0.0001"))


def _norm(v) -> str:
    if v is None:
        return ""
    try:
        return f"{round(float(v), 4):g}"
    except (TypeError, ValueError):
        return str(v).strip()


def describir_cambios(pares) -> str:
    """pares = [(etiqueta, antes, después)] -> "Nombre: 'a' → 'b'; Rol: ..." solo con lo que cambió."""
    partes = [f"{e}: '{_norm(a)}' → '{_norm(d)}'" for e, a, d in pares if _norm(a) != _norm(d)]
    return "; ".join(partes)


def registrar_historial(cur, accion: str):
    cur.execute(
        "INSERT INTO tb_historial_modificaciones (usuario_id, nombre_usuario, empresa, accion) "
        "VALUES (%s, %s, %s, %s)",
        (sesion.usuario_id(), sesion.nombre_usuario(), sesion.empresa(), accion),
    )


def guardar_horas_laborables(cur, funcionario_id, horas):
    """Crea o actualiza horas_trabajo y recalcula el porcentaje."""
    cur.execute(
        "UPDATE tb_carga_trabajo SET horas_trabajo = %s WHERE funcionario_id = %s",
        (horas, funcionario_id),
    )
    if cur.rowcount == 0:
        cur.execute(
            "INSERT INTO tb_carga_trabajo (funcionario_id, horas_trabajo) VALUES (%s, %s)",
            (funcionario_id, horas),
        )
    return recalcular_carga(cur, funcionario_id)


def recalcular_carga(cur, funcionario_id) -> Decimal:
    """Recalcula tiempo_laborado (suma de actividades) y carga_total_trabajo (%) de un funcionario.

    Esta es la única fórmula de la carga: tiempo_laborado / horas_trabajo * 100
    (si horas_trabajo está vacío o es 0 se usa 1, igual que la versión original).
    """
    cur.execute(
        "SELECT COALESCE(SUM(tiempo_por_actividad), 0) FROM tb_actividades WHERE id_funcionario = %s",
        (funcionario_id,),
    )
    tiempo = D(cur.fetchone()[0]).quantize(Q6)

    cur.execute(
        "SELECT horas_trabajo FROM tb_carga_trabajo WHERE funcionario_id = %s", (funcionario_id,)
    )
    fila = cur.fetchone()
    horas = D(fila[0]) if fila and fila[0] else Decimal(1)
    carga = round(tiempo / horas * 100, 2)

    if fila:
        cur.execute(
            "UPDATE tb_carga_trabajo SET tiempo_laborado = %s, carga_total_trabajo = %s "
            "WHERE funcionario_id = %s",
            (tiempo, carga, funcionario_id),
        )
    else:
        cur.execute(
            "INSERT INTO tb_carga_trabajo (funcionario_id, tiempo_laborado, carga_total_trabajo) "
            "VALUES (%s, %s, %s)",
            (funcionario_id, tiempo, carga),
        )
    return carga


# ------------------------------------------------------------ actividades
def insertar_actividad(cur, fid, funcion, cantidad, minimo, medio, maximo, unidad, comentarios) -> int:
    """Inserta una actividad (tiempos ya en horas) y devuelve su número. No recalcula la carga."""
    cur.execute(
        "SELECT COALESCE(MAX(numero_actividad), 0) + 1 FROM tb_actividades WHERE id_funcionario = %s",
        (fid,),
    )
    numero = cur.fetchone()[0]
    cur.execute(
        """INSERT INTO tb_actividades
           (id_funcionario, numero_actividad, funcion, cantidad, tiempo_minimo,
            tiempo_medio, tiempo_maximo, unidad, comentarios, tiempo_por_actividad)
           VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)""",
        (fid, numero, funcion, D(cantidad), D(minimo), D(medio), D(maximo), unidad, comentarios,
         tiempo_por_actividad(minimo, medio, maximo, cantidad)),
    )
    return numero


def actualizar_actividad(cur, fid, numero, funcion, cantidad, minimo, medio, maximo, unidad, comentarios):
    cur.execute(
        """UPDATE tb_actividades
           SET funcion = %s, cantidad = %s, tiempo_minimo = %s, tiempo_medio = %s,
               tiempo_maximo = %s, unidad = %s, comentarios = %s, tiempo_por_actividad = %s
           WHERE id_funcionario = %s AND numero_actividad = %s""",
        (funcion, D(cantidad), D(minimo), D(medio), D(maximo), unidad, comentarios,
         tiempo_por_actividad(minimo, medio, maximo, cantidad), fid, numero),
    )
    return cur.rowcount > 0


def borrar_actividad(cur, fid, numero) -> bool:
    cur.execute(
        "DELETE FROM tb_actividades WHERE id_funcionario = %s AND numero_actividad = %s",
        (fid, numero),
    )
    return cur.rowcount > 0


def carga_sin_horas_extra(tiempo_laborado, horas_trabajo, horas_extra):
    """Carga (%) que tendría el funcionario si no hiciera horas extra.
    horas_trabajo ya incluye las extras, así que: tiempo / (horas_trabajo - horas_extra) * 100.
    Devuelve (horas_sin_extra, carga) y carga=None si no quedan horas base."""
    horas_sin = D(horas_trabajo) - D(horas_extra)
    if horas_sin <= 0:
        return horas_sin, None
    return horas_sin, round(D(tiempo_laborado) / horas_sin * 100, 2)


def eliminar_funcionario_completo(cur, fid):
    """Borra al funcionario de las 4 tablas relacionadas (misma lógica de la pantalla original)."""
    cur.execute("DELETE FROM tb_carga_trabajo WHERE funcionario_id = %s", (fid,))
    cur.execute("DELETE FROM tb_actividades WHERE id_funcionario = %s", (fid,))
    cur.execute('DELETE FROM tb_funcionarios WHERE "Id" = %s', (fid,))
    cur.execute("DELETE FROM tb_usuarios WHERE id = %s", (fid,))
    registrar_historial(cur, f"Eliminó al funcionario con ID {fid} de todas las tablas")
