from datetime import datetime
from flask import Flask, jsonify, render_template, request
from mysql.connector import Error
from werkzeug.security import check_password_hash, generate_password_hash

from auth_middleware import generate_jwt, require_api_key, require_jwt, require_role
from config import Config
from db import get_db_connection

app = Flask(__name__)
app.config.from_object(Config)


@app.route("/")
def index():
    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html")

@app.route("/reportes")
def reportes():
    return render_template("reportes.html")


@app.post("/api/auth/register")
@require_api_key
def register():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    rol = (data.get("rol") or "cliente").strip().lower()

    if not nombre or not email or len(password) < 6:
        return jsonify({"error": "Nombre, correo y contrasena (minimo 6 caracteres) son obligatorios"}), 400

    if rol not in ("cliente", "admin"):
        return jsonify({"error": "Rol no valido"}), 400

    password_hash = generate_password_hash(password)

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT id FROM usuarios WHERE email = %s", (email,))
        if cursor.fetchone():
            return jsonify({"error": "El correo ya esta registrado"}), 409

        cursor.execute(
            "INSERT INTO usuarios (nombre, email, password_hash, rol) VALUES (%s, %s, %s, %s)",
            (nombre, email, password_hash, rol),
        )
        conn.commit()
        user_id = cursor.lastrowid

        usuario = {
            "id": user_id,
            "nombre": nombre,
            "email": email,
            "rol": rol,
        }
        token = generate_jwt(usuario)
        return jsonify({"message": "Usuario registrado correctamente", "token": token, "usuario": usuario}), 201
    except Error as exc:
        if conn:
            conn.rollback()
        return jsonify({"error": f"Error en base de datos: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.post("/api/auth/login")
@require_api_key
def login():
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""

    if not email or not password:
        return jsonify({"error": "Correo y contrasena requeridos"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "SELECT id, nombre, email, password_hash, rol FROM usuarios WHERE email = %s",
            (email,),
        )
        usuario = cursor.fetchone()

        if not usuario or not check_password_hash(usuario["password_hash"], password):
            return jsonify({"error": "Credenciales invalidas"}), 401

        user_payload = {
            "id": usuario["id"],
            "nombre": usuario["nombre"],
            "email": usuario["email"],
            "rol": usuario["rol"],
        }
        token = generate_jwt(user_payload)
        return jsonify({"token": token, "usuario": user_payload}), 200
    except Error as exc:
        return jsonify({"error": f"Error en base de datos: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.get("/api/servicios")
@require_api_key
@require_jwt
def listar_servicios():
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute("SELECT id, nombre, duracion_min, activo FROM servicios WHERE activo = TRUE ORDER BY nombre")
        servicios = cursor.fetchall()
        return jsonify({"servicios": servicios}), 200
    except Error as exc:
        return jsonify({"error": f"Error al consultar servicios: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.post("/api/servicios")
@require_api_key
@require_jwt
@require_role("admin")
def crear_servicio():
    data = request.get_json(silent=True) or {}
    nombre = (data.get("nombre") or "").strip()
    duracion_min = data.get("duracion_min", 30)

    try:
        duracion_min = int(duracion_min)
    except (TypeError, ValueError):
        return jsonify({"error": "La duracion debe ser un numero entero"}), 400

    if not nombre or duracion_min < 5 or duracion_min > 480:
        return jsonify({"error": "Nombre requerido y duracion entre 5 y 480 minutos"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(
            "INSERT INTO servicios (nombre, duracion_min, activo) VALUES (%s, %s, TRUE)",
            (nombre, duracion_min),
        )
        conn.commit()
        return jsonify(
            {
                "id": cursor.lastrowid,
                "nombre": nombre,
                "duracion_min": duracion_min,
                "activo": True,
            }
        ), 201
    except Error as exc:
        if conn:
            conn.rollback()
        return jsonify({"error": f"Error al crear servicio: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.get("/api/turnos")
@require_api_key
@require_jwt
def listar_turnos():
    user = request.current_user
    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        base_query = """
            SELECT
                t.id,
                t.usuario_id,
                u.nombre AS cliente_nombre,
                u.email AS cliente_email,
                t.servicio_id,
                s.nombre AS servicio_nombre,
                s.duracion_min,
                DATE_FORMAT(t.fecha_turno, '%Y-%m-%d') AS fecha_turno,
                TIME_FORMAT(t.hora_turno, '%H:%M') AS hora_turno,
                t.estado,
                t.notas
            FROM turnos t
            INNER JOIN usuarios u ON t.usuario_id = u.id
            INNER JOIN servicios s ON t.servicio_id = s.id
        """

        if user["rol"] == "admin":
            cursor.execute(base_query + " ORDER BY t.fecha_turno ASC, t.hora_turno ASC")
        else:
            cursor.execute(
                base_query + " WHERE t.usuario_id = %s ORDER BY t.fecha_turno ASC, t.hora_turno ASC",
                (user["id"],),
            )

        turnos = cursor.fetchall()
        return jsonify({"turnos": turnos}), 200
    except Error as exc:
        return jsonify({"error": f"Error al obtener turnos: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.post("/api/turnos")
@require_api_key
@require_jwt
def crear_turno():
    user = request.current_user
    data = request.get_json(silent=True) or {}

    servicio_id = data.get("servicio_id")
    fecha_str = (data.get("fecha_turno") or "").strip()
    hora_str = (data.get("hora_turno") or "").strip()
    notas = (data.get("notas") or "").strip()[:255]

    try:
        servicio_id = int(servicio_id)
        fecha_obj = datetime.strptime(fecha_str, "%Y-%m-%d").date()
        hora_obj = datetime.strptime(hora_str, "%H:%M").time()
    except (TypeError, ValueError):
        return jsonify({"error": "Servicio, fecha (YYYY-MM-DD) y hora (HH:MM) validos son obligatorios"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT id FROM servicios WHERE id = %s AND activo = TRUE", (servicio_id,))
        if not cursor.fetchone():
            return jsonify({"error": "El servicio seleccionado no existe o esta inactivo"}), 404

        cursor.execute(
            """
            INSERT INTO turnos (usuario_id, servicio_id, fecha_turno, hora_turno, estado, notas)
            VALUES (%s, %s, %s, %s, 'pendiente', %s)
            """,
            (user["id"], servicio_id, fecha_obj, hora_obj, notas),
        )
        conn.commit()
        return jsonify({"message": "Turno reservado con exito", "id": cursor.lastrowid}), 201
    except Error as exc:
        if conn:
            conn.rollback()
        if exc.errno == 1062:
            return jsonify({"error": "Ese horario ya esta reservado para el servicio elegido"}), 409
        return jsonify({"error": f"Error al crear turno: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


@app.patch("/api/turnos/<int:turno_id>/estado")
@require_api_key
@require_jwt
def actualizar_estado_turno(turno_id: int):
    user = request.current_user
    data = request.get_json(silent=True) or {}
    nuevo_estado = (data.get("estado") or "").strip().lower()

    estados_validos = ("pendiente", "confirmado", "cancelado", "atendido")
    if nuevo_estado not in estados_validos:
        return jsonify({"error": "Estado no valido"}), 400

    conn = None
    cursor = None
    try:
        conn = get_db_connection()
        cursor = conn.cursor(dictionary=True)

        cursor.execute("SELECT id, usuario_id, estado FROM turnos WHERE id = %s", (turno_id,))
        turno = cursor.fetchone()
        if not turno:
            return jsonify({"error": "Turno no encontrado"}), 404

        if user["rol"] != "admin":
            if turno["usuario_id"] != user["id"] or nuevo_estado != "cancelado":
                return jsonify({"error": "Solo puedes cancelar tus propios turnos"}), 403

        cursor.execute("UPDATE turnos SET estado = %s WHERE id = %s", (nuevo_estado, turno_id))
        conn.commit()
        return jsonify({"message": "Estado actualizado", "id": turno_id, "estado": nuevo_estado}), 200
    except Error as exc:
        if conn:
            conn.rollback()
        return jsonify({"error": f"Error al actualizar turno: {exc}"}), 500
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)