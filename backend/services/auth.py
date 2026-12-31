"""Acceso con contraseña: contraseña, huella, token, sesión, intentos, IP y origen.

Funciones puras: no importan Flask ni SQLAlchemy. Reciben valores, un reloj
(`now` en segundos epoch) y estados en memoria, y devuelven resultados o los
modifican según corresponda (RF-1, 2, 3, 6, 9-14, 16, 24, 25, 28, 30; RNF-4, 9).
"""

import hashlib
import hmac
import ipaddress
import math
import secrets
from urllib.parse import urlsplit

SESSION_DURATION = 30 * 24 * 60 * 60
FINGERPRINT_SALT = b"taller-app-auth-fingerprint-v1"
FINGERPRINT_ITERATIONS = 100_000
FINGERPRINT_VERSION = "pbkdf2_sha256"
WAIT_STEPS = (5, 10, 20, 40, 60)
DEFAULT_PORTS = {"http": 80, "https": 443}


def is_password_mode(password):
    """True si la contraseña es texto con al menos un carácter no en blanco (RF-2, RF-3).

    No recorta el valor: solo decide si el modo con contraseña está activo.
    """
    return isinstance(password, str) and password.strip() != ""


def _sha256_digest(text):
    return hashlib.sha256(text.encode("utf-8")).digest()


def check_password(provided, configured):
    """Compara la contraseña tal cual en tiempo constante (RF-1, RF-3, RF-7, RF-24).

    Compara los SHA-256 de ambos textos para que midan siempre 32 bytes y no se
    filtre la longitud. No recorta espacios ni distingue variantes.
    """
    if not isinstance(provided, str) or not isinstance(configured, str):
        return False
    if provided == "" or configured == "":
        return False
    return hmac.compare_digest(_sha256_digest(provided), _sha256_digest(configured))


def password_fingerprint(password):
    """Huella derivada y versionada de la contraseña (RF-1, RF-16, RNF-4).

    PBKDF2-HMAC-SHA256 con sal fija y 100.000 iteraciones; no es reversible y
    no contiene la contraseña. Detecta cualquier cambio del valor exacto.
    """
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        FINGERPRINT_SALT,
        FINGERPRINT_ITERATIONS,
    ).hex()
    return f"{FINGERPRINT_VERSION}${FINGERPRINT_ITERATIONS}${digest}"


def new_token():
    """Token aleatorio de 256 bits seguro para URL (RF-13, RF-23)."""
    return secrets.token_urlsafe(32)


def token_hash(token):
    """SHA-256 hexadecimal de 64 caracteres del token (RF-13, RF-23)."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def session_expiry(now):
    """Vencimiento a 30 días desde `now` (RF-6, RF-13, RNF-5)."""
    return now + SESSION_DURATION


def session_is_valid(expires_at, now):
    """Vigente mientras `now < expires_at`; vence en el instante exacto (RF-14)."""
    if expires_at is None:
        return False
    return now < expires_at


def renewed_expiry(now):
    """Nuevo vencimiento a 30 días desde este uso válido (RF-13, RNF-5)."""
    return session_expiry(now)


def _attempt_state(attempts, ip):
    return attempts.setdefault(
        ip,
        {"failures": 0, "level": -1, "wait_until": None},
    )


def wait_remaining(attempts, ip, now):
    """Segundos restantes de espera redondeados hacia arriba; 0 si no hay espera."""
    state = attempts.get(ip)
    if not state:
        return 0
    wait_until = state.get("wait_until")
    if wait_until is None or wait_until <= now:
        return 0
    return math.ceil(wait_until - now)


def clear_expired_wait(attempts, ip, now):
    """Limpia una espera vencida conservando el escalón alcanzado (RF-10)."""
    state = attempts.get(ip)
    if not state:
        return
    wait_until = state.get("wait_until")
    if wait_until is not None and now >= wait_until:
        state["wait_until"] = None


def record_failure(attempts, ip, now):
    """Suma un fallo y arma la espera creciente si corresponde (RF-9, RF-10).

    Con el nivel sin esperas suma fallos y al tercero arma 5 s. Tras una espera
    agotada, cada incorrecto avanza un escalón (10, 20, 40, 60) con tope en 60.
    Durante una espera activa no modifica nada.
    """
    state = _attempt_state(attempts, ip)
    wait_until = state.get("wait_until")
    if wait_until is not None and wait_until > now:
        return

    state["failures"] += 1
    if state["level"] < 0:
        if state["failures"] >= 3:
            state["level"] = 0
            state["wait_until"] = now + WAIT_STEPS[0]
        return

    state["level"] = min(state["level"] + 1, len(WAIT_STEPS) - 1)
    state["wait_until"] = now + WAIT_STEPS[state["level"]]


def record_success(attempts, ip):
    """Reinicia contador y nivel solo para esa IP (RF-8, RF-11, RF-12)."""
    attempts.pop(ip, None)


def wait_message(seconds):
    """Aviso en español con los segundos restantes (RF-25)."""
    if seconds == 1:
        return "Esperá 1 segundo."
    return f"Esperá {seconds} segundos."


def normalize_ip(value):
    """Devuelve la IP canónica (IPv4 o IPv6) o `None` si no es válida."""
    if not isinstance(value, str):
        return None
    text = value.strip()
    if not text:
        return None
    try:
        address = ipaddress.ip_address(text)
    except ValueError:
        return None
    return str(address)


def _direct_ip(direct):
    normalized = normalize_ip(direct)
    if normalized is not None:
        return normalized
    if isinstance(direct, str):
        return direct.strip()
    return direct


def client_ip(direct, configured_header, header_value):
    """IP del visitante según RF-30 y RNF-9.

    Sin encabezado configurado usa la dirección directa e ignora cualquier
    encabezado. Con encabezado configurado usa la última dirección válida
    separada por coma; si falta o no es IP válida, cae a la directa.
    """
    if not isinstance(configured_header, str) or configured_header.strip() == "":
        return _direct_ip(direct)

    if not isinstance(header_value, str) or header_value.strip() == "":
        return _direct_ip(direct)

    last = header_value.split(",")[-1].strip()
    parsed = normalize_ip(last)
    if parsed is not None:
        return parsed
    return _direct_ip(direct)


def same_origin(origin, host):
    """True si no hay Origin o si su host y puerto coinciden con Host (RF-28)."""
    if origin is None:
        return True
    if isinstance(origin, str) and origin.strip() == "":
        return True
    if not isinstance(origin, str) or not isinstance(host, str) or not host.strip():
        return False
    if origin.strip().lower() == "null":
        return False

    try:
        parsed_origin = urlsplit(origin.strip())
        origin_scheme = parsed_origin.scheme.lower()
        origin_host = parsed_origin.hostname
        origin_port = parsed_origin.port
    except ValueError:
        return False

    if origin_host is None:
        return False
    if origin_port is None:
        origin_port = DEFAULT_PORTS.get(origin_scheme)

    try:
        parsed_host = urlsplit("//" + host.strip())
        host_name = parsed_host.hostname
        host_port = parsed_host.port
    except ValueError:
        return False

    if host_name is None:
        return False
    if host_port is None:
        host_port = DEFAULT_PORTS.get(origin_scheme)

    return origin_host.lower() == host_name.lower() and origin_port == host_port
