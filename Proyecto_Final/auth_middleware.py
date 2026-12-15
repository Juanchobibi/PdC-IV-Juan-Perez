from datetime import datetime, timedelta, timezone
from functools import wraps
from flask import current_app, jsonify, request
import jwt


def require_api_key(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        provided_key = request.headers.get("X-API-KEY", "").strip()
        expected_key = current_app.config.get("API_KEY", "")
        if not provided_key or provided_key != expected_key:
            return jsonify({"error": "API Key invalida o ausente"}), 401
        return fn(*args, **kwargs)

    return wrapper


def generate_jwt(usuario: dict) -> str:
    now = datetime.now(timezone.utc)
    exp_hours = current_app.config.get("JWT_EXP_HOURS", 8)
    payload = {
        "sub": str(usuario["id"]),
        "email": usuario["email"],
        "nombre": usuario["nombre"],
        "rol": usuario["rol"],
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=exp_hours)).timestamp()),
    }
    secret = current_app.config["SECRET_KEY"]
    algorithm = current_app.config.get("JWT_ALGORITHM", "HS256")
    token = jwt.encode(payload, secret, algorithm=algorithm)
    return token if isinstance(token, str) else token.decode("utf-8")


def require_jwt(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth_header = request.headers.get("Authorization", "").strip()
        if not auth_header.startswith("Bearer "):
            return jsonify({"error": "Token Bearer requerido"}), 401

        token = auth_header.split(" ", 1)[1].strip()
        secret = current_app.config["SECRET_KEY"]
        algorithm = current_app.config.get("JWT_ALGORITHM", "HS256")

        try:
            payload = jwt.decode(token, secret, algorithms=[algorithm])
            request.current_user = {
                "id": int(payload["sub"]),
                "email": payload["email"],
                "nombre": payload["nombre"],
                "rol": payload["rol"],
            }
        except jwt.ExpiredSignatureError:
            return jsonify({"error": "El token JWT ha expirado"}), 401
        except jwt.InvalidTokenError:
            return jsonify({"error": "Token JWT invalido"}), 401

        return fn(*args, **kwargs)

    return wrapper


def require_role(*roles_permitidos):
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            user = getattr(request, "current_user", None)
            if not user or user.get("rol") not in roles_permitidos:
                return jsonify({"error": "No tienes permisos para este recurso"}), 403
            return fn(*args, **kwargs)

        return wrapper

    return decorator