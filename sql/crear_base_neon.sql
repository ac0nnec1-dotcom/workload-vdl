-- Crea la base NUEVA de Workload en PostgreSQL (Neon). Se ejecuta UNA vez en el SQL Editor de Neon.
-- Crea la plantilla empresa5 (no sale en el login) y la empresa vanderleer con el usuario Superadmin.
-- Superadmin: ID 1, contraseña cambiar123  (CÁMBIELA apenas entre).
CREATE SCHEMA IF NOT EXISTS empresa5;
SET search_path TO empresa5;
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

INSERT INTO tb_usuarios (id, usuario, contrasena, rol) VALUES (1, 'Superadmin', 'cambiar123', 'Superadmin');

CREATE SCHEMA IF NOT EXISTS vanderleer;
SET search_path TO vanderleer;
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

INSERT INTO tb_usuarios (id, usuario, contrasena, rol) VALUES (1, 'Superadmin', 'cambiar123', 'Superadmin');
RESET search_path;
