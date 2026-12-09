-- Estructura INFERIDA del código original (no se tuvo acceso a la base real).
-- Verifique tipos y restricciones contra el esquema "empresa5" antes de usarla.
CREATE TABLE tb_usuarios (
  id bigint PRIMARY KEY, usuario text NOT NULL, contrasena text NOT NULL, rol text NOT NULL);
CREATE TABLE tb_funcionarios (
  "Id" bigint PRIMARY KEY, "Nombre" text, "Dependencia" text, "Puesto" text,
  "Jornada" numeric, "Feriados" numeric, "Horas_extra" numeric, "Vacaciones" numeric,
  "Incapacidades" numeric, "Permiso" numeric, "Otro/Comentarios" text);
CREATE TABLE tb_actividades (
  id serial PRIMARY KEY, id_funcionario bigint, numero_actividad int, funcion text,
  cantidad numeric, tiempo_minimo numeric, tiempo_medio numeric, tiempo_maximo numeric,
  unidad text, comentarios text, tiempo_por_actividad numeric);
CREATE TABLE tb_carga_trabajo (
  funcionario_id bigint PRIMARY KEY, horas_trabajo numeric, tiempo_laborado numeric,
  carga_total_trabajo numeric);
CREATE TABLE tb_historial_modificaciones (
  id serial PRIMARY KEY, usuario_id text, nombre_usuario text, empresa text, accion text,
  fecha timestamptz DEFAULT now());
