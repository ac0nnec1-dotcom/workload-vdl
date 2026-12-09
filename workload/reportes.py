"""Reportes descargables (Excel con formato de informe, listo para imprimir)."""
import io
from datetime import datetime
from zoneinfo import ZoneInfo

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from .config import ZONA_HORARIA

_AZUL = "1B1747"
_CLARO = "E8F4F8"
_BORDE = Border(*(Side(style="thin", color="B8C4CE"),) * 4)


def _f(v, dec=2):
    return round(float(v), dec) if v is not None else 0.0


def reporte_actividades_excel(empresa: str, info: dict, filas: list[tuple]) -> bytes:
    """Informe de un funcionario: datos base, resumen de carga y detalle de actividades.

    `info`: nombre, id, dependencia, puesto, jornada, feriados, vacaciones, incapacidades, permiso,
            horas_extra, horas_trabajo, tiempo_laborado, carga, carga_sin (None si no aplica).
    `filas`: (numero, funcion, cantidad, minimo, medio, maximo, tiempo_total, unidad, comentarios).
    """
    wb = Workbook()
    ws = wb.active
    ws.title = "Reporte"
    ws.sheet_view.showGridLines = False
    ncol = 9

    def fila_titulo(r, texto, size=14, color=_AZUL, relleno=None, merge=True):
        ws.cell(r, 1, texto).font = Font(bold=True, size=size, color=color)
        if relleno:
            for c in range(1, ncol + 1):
                ws.cell(r, c).fill = PatternFill("solid", fgColor=relleno)
        if merge:
            ws.merge_cells(start_row=r, start_column=1, end_row=r, end_column=ncol)

    fila_titulo(1, "Workload · Reporte de actividades", 16, "FFFFFF", _AZUL)
    ws.row_dimensions[1].height = 28
    ahora = datetime.now(ZoneInfo(ZONA_HORARIA)).strftime("%d/%m/%Y %H:%M")
    ws.cell(2, 1, f"Empresa: {empresa}    ·    Emitido: {ahora}").font = Font(italic=True, color="555555")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)

    def par(r, c, etiqueta, valor):
        a = ws.cell(r, c, etiqueta); a.font = Font(bold=True); a.fill = PatternFill("solid", fgColor=_CLARO)
        b = ws.cell(r, c + 1, valor); b.alignment = Alignment(horizontal="left")
        for x in (a, b):
            x.border = _BORDE

    fila_titulo(4, "Información del funcionario", 12)
    par(5, 1, "Nombre", info["nombre"]); ws.merge_cells("B5:D5")
    par(5, 5, "ID", info["id"]); ws.merge_cells("F5:I5")
    par(6, 1, "Dependencia", info["dependencia"]); ws.merge_cells("B6:D6")
    par(6, 5, "Puesto", info["puesto"]); ws.merge_cells("F6:I6")

    fila_titulo(8, "Datos del período de estudio", 12)
    datos = [("Jornada (h/día)", info["jornada"]), ("Feriados (días)", info["feriados"]),
             ("Vacaciones (días)", info["vacaciones"]), ("Incapacidades (días)", info["incapacidades"]),
             ("Permiso (días)", info["permiso"]), ("Horas extra", info["horas_extra"])]
    for i, (e, v) in enumerate(datos):
        par(9 + i // 3, 1 + (i % 3) * 3, e, _f(v))

    fila_titulo(12, "Resumen de carga de trabajo", 12)
    carga_sin = info["carga_sin"]
    resumen = [("Horas de trabajo", _f(info["horas_trabajo"])), ("Tiempo laborado (h)", _f(info["tiempo_laborado"])),
               ("Carga total (%)", _f(info["carga"])),
               ("Carga sin horas extra (%)", "N/D" if carga_sin is None else _f(carga_sin))]
    for i, (e, v) in enumerate(resumen):
        par(13 + i // 2, 1 + (i % 2) * 4, e, v)

    fila_titulo(16, "Detalle de actividades", 12)
    encabezados = ["N.º", "Función", "Cantidad", "Unidad", "Tiempo mínimo (h)", "Tiempo medio (h)",
                   "Tiempo máximo (h)", "Tiempo total (h)", "Comentarios"]
    for c, h in enumerate(encabezados, 1):
        x = ws.cell(17, c, h)
        x.font = Font(bold=True, color="FFFFFF"); x.fill = PatternFill("solid", fgColor=_AZUL)
        x.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True); x.border = _BORDE
    ws.row_dimensions[17].height = 30

    total = 0.0
    for r, (num, funcion, cant, mi, me, ma, tt, unidad, com) in enumerate(filas, 18):
        total += float(tt or 0)
        vals = [num, funcion, _f(cant, 2), unidad or "", _f(mi, 4), _f(me, 4), _f(ma, 4), _f(tt, 4), com or ""]
        for c, v in enumerate(vals, 1):
            x = ws.cell(r, c, v); x.border = _BORDE
            x.alignment = Alignment(vertical="top", wrap_text=c in (2, 9),
                                    horizontal="center" if c in (1, 3, 4) else None)
            if r % 2 == 0:
                x.fill = PatternFill("solid", fgColor="F7FAFC")
    r_tot = 18 + len(filas)
    ws.cell(r_tot, 7, "Total").font = Font(bold=True)
    x = ws.cell(r_tot, 8, round(total, 4)); x.font = Font(bold=True)
    for c in (7, 8):
        ws.cell(r_tot, c).fill = PatternFill("solid", fgColor=_CLARO); ws.cell(r_tot, c).border = _BORDE

    for i, w in enumerate([26, 40, 11, 22, 24, 22, 26, 16, 34], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    ws.page_setup.orientation = "landscape"
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.print_title_rows = "17:17"

    salida = io.BytesIO()
    wb.save(salida)
    return salida.getvalue()
