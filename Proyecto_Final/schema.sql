CREATE DATABASE IF NOT EXISTS turnofacil_db
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE turnofacil_db;

CREATE TABLE IF NOT EXISTS usuarios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    email VARCHAR(120) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    rol ENUM('cliente', 'admin') NOT NULL DEFAULT 'cliente',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE IF NOT EXISTS servicios (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(100) NOT NULL,
    duracion_min INT NOT NULL DEFAULT 30,
    activo BOOLEAN NOT NULL DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS turnos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    usuario_id INT NOT NULL,
    servicio_id INT NOT NULL,
    fecha_turno DATE NOT NULL,
    hora_turno TIME NOT NULL,
    estado ENUM('pendiente', 'confirmado', 'cancelado', 'atendido') NOT NULL DEFAULT 'pendiente',
    notas VARCHAR(255) DEFAULT '',
    creado_en TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT fk_turnos_usuario FOREIGN KEY (usuario_id) REFERENCES usuarios(id) ON DELETE CASCADE,
    CONSTRAINT fk_turnos_servicio FOREIGN KEY (servicio_id) REFERENCES servicios(id) ON DELETE RESTRICT,
    CONSTRAINT uq_slot_servicio UNIQUE (servicio_id, fecha_turno, hora_turno)
);

INSERT INTO servicios (nombre, duracion_min, activo) VALUES
    ('Consulta General', 30, TRUE),
    ('Asesoria Tecnica', 45, TRUE),
    ('Revision de Expediente', 20, TRUE)
ON DUPLICATE KEY UPDATE nombre = VALUES(nombre);