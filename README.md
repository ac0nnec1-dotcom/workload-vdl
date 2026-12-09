# Workload — Cargas de trabajo (Streamlit + PostgreSQL)

Punto de entrada: `CargaSteam.py` → `streamlit run CargaSteam.py`

## Configuración (obligatoria)

La conexión **ya no está escrita en el código**. Se lee de `DATABASE_URL`:

- Local: copiar `.streamlit/secrets.toml.example` a `.streamlit/secrets.toml` y completar.
- Streamlit Community Cloud: *App → Settings → Secrets* y pegar `DATABASE_URL = "postgresql://..."`.

`.streamlit/secrets.toml` está en `.gitignore`: nunca se sube al repositorio.

## Estructura

```
CargaSteam.py        entrada y marca (logos)
workload/            config, db, sesion, ui, servicios, menu
workload/paginas/    login, cargas, funcionarios, actividades, usuarios, historial
sql/esquema_base.sql estructura de tablas de cada empresa (esquema)
```

Fórmulas (sin cambios): PERT `(mín + 4·medio + máx)/6 × cantidad`; `horas_trabajo = jornada·días + horas_extra − (vacaciones+feriados+incapacidades+permiso)·jornada`; `carga = tiempo laborado / horas_trabajo × 100`; carga sin horas extra = `tiempo laborado / (horas_trabajo − horas_extra) × 100`.

## Mejoras de noviembre 2026
1. El cambio de nombre de un usuario se refleja en *Cargas de trabajo*.
2. Historial: «Vio la carga de…» (sin tilde; también corrige registros viejos al mostrarlos).
3. Reporte de cargas sin horas extra (interruptor en *Cargas de trabajo*).
4. Ficha única del funcionario: datos base + actividades, editables en la misma ventana.

## Dónde quedó cada opción del menú (versión simplificada)

El administrador pasó de 12 opciones a **3**, y cada una es **una sola ventana con secciones arriba** (no hay que saltar de pantalla en pantalla). No se quitó ninguna función ni se cambió ninguna fórmula. El rol Usuario también quedó en 3 opciones: *Inicio*, *🔍 Mi Carga de Trabajo* (solo la suya, con y sin horas extra, con descarga) y *📝 Mis Datos y Actividades* (una ventana con secciones: Período de estudio · Agregar · Modificar · Eliminar actividad · Cargar desde Excel). Solo ve y toca lo suyo; no ve Historial ni a otras personas.

| Opción anterior | Ahora está en |
|---|---|
| Ver Todas las Cargas de Trabajo | **📊 Cargas y Funcionarios** → sección *Cargas de trabajo* |
| Cargas sin Horas Extras | misma sección → interruptor *Ver cargas sin horas extra* |
| Ver Carga de Trabajo por Id | sección *Ficha del funcionario* (buscar persona; carga con y sin horas extra) |
| Descargar | Reporte de actividades en la *Ficha* (Excel con formato de informe) y Excel en *Cargas de trabajo* (todas) y en la *Ficha* (una persona) |
| Ver y Modificar Funcionario | *Ficha* → *✏️ Editar información base* |
| Modificar / Eliminar Actividad | *Ficha* → seleccionar la actividad en la lista y confirmar (con botón eliminar) |
| Agregar Actividades por Id | *Ficha* → *➕ Agregar actividad* |
| Cargar actividades Excel (Superadmin) | *Ficha* → *📤 Cargar actividades desde Excel* |
| Ingresar Datos del Periodo de Estudio | sección *Ingresar período de estudio* |
| Eliminar Funcionario | sección *Eliminar funcionario* |
| Historial de Modificaciones | **⚙️ Administración** → sección *Historial de modificaciones* |
| Crear Nueva Cuenta | **⚙️ Administración** → sección *Cuentas (crear / modificar)* |

Atajo: en *Cargas de trabajo*, el botón **Abrir ficha del funcionario ➜** salta a la ficha de esa persona.

## Base nueva en Neon (paso a paso)
1. En Neon: *New project* (gratis) → *SQL Editor* → pegar y ejecutar `sql/crear_base_neon.sql`.
2. *Connect* → copiar la cadena `postgresql://...` y ponerla como `DATABASE_URL` en `.streamlit/secrets.toml` (local) o en *Settings → Secrets* de Streamlit Cloud.
3. Entrar con empresa `vanderleer`, ID `1`, contraseña `cambiar123` y cambiarla.

## Cambios de diciembre 2026
- Ficha: botón *Descargar actividades como reporte (Excel)* con datos del funcionario, resumen de carga, detalle y total.
- Ficha: para modificar una actividad primero se elige cuál (igual que en el rol Usuario).
- Historial: cuentas, información base y actividades registran **qué cambió** (valor anterior → nuevo). La contraseña solo dice «contraseña cambiada».
