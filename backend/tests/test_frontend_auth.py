import re
from pathlib import Path

# Test de contrato de la interfaz de acceso (T3, spec 005): sin navegador.
ROOT = Path(__file__).resolve().parents[2]
INDEX = ROOT / "frontend" / "index.html"
API = ROOT / "frontend" / "js" / "api.js"
AUTH = ROOT / "frontend" / "js" / "auth.js"
ROUTER = ROOT / "frontend" / "js" / "router.js"
HOME = ROOT / "frontend" / "js" / "views" / "home.js"
STYLES = ROOT / "frontend" / "css" / "styles.css"

FUNCTION_START = re.compile(
    r"^(?:export\s+)?(?:async\s+)?function\s+([A-Za-z_$][\w$]*)",
    re.MULTILINE,
)


def function_body(source, name, path):
    """Devuelve el texto de la función `name` hasta la próxima función."""
    matches = list(FUNCTION_START.finditer(source))
    for index, match in enumerate(matches):
        if match.group(1) != name:
            continue
        end = matches[index + 1].start() if index + 1 < len(matches) else len(source)
        return source[match.start():end]
    raise AssertionError(f"No se encontró la función {name} en {path}.")


def login_section():
    html = INDEX.read_text(encoding="utf-8")
    match = re.search(
        r'<section\b[^>]*id="login-screen"[^>]*>.*?</section>',
        html,
        re.DOTALL,
    )
    assert match, "index.html debe tener la pantalla de ingreso con id login-screen."
    return html, match.group(0)


def test_login_screen_is_hidden_by_default():
    _, section = login_section()
    opening = re.match(r"<section\b[^>]*>", section).group(0)
    assert re.search(r"\bhidden\b", opening), (
        "La pantalla de ingreso debe estar oculta por defecto."
    )


def test_login_screen_has_one_labelled_password_field_without_user_field():
    html, section = login_section()
    inputs = re.findall(r"<input\b[^>]*>", section)
    passwords = [tag for tag in inputs if re.search(r'\btype="password"', tag)]

    assert len(inputs) == 1, "El ingreso debe tener un único campo (sin usuario)."
    assert len(passwords) == 1, "El único campo debe ser de tipo password."
    assert len(re.findall(r'\btype="password"', html)) == 1, (
        "No debe haber otro campo de contraseña fuera del ingreso."
    )

    password_tag = passwords[0]
    id_match = re.search(r'\bid="([^"]+)"', password_tag)
    assert id_match, "El campo de contraseña necesita id."
    field_id = id_match.group(1)

    label = re.search(
        rf'<label\b[^>]*\bfor="{re.escape(field_id)}"[^>]*>([^<]*)</label>',
        section,
    )
    assert label and "Contraseña" in label.group(1), (
        "El campo de contraseña debe tener su <label> asociada."
    )

    lowered = section.lower()
    assert not re.search(r'name="(user|username|usuario)"', section, re.IGNORECASE)
    for forbidden in ("usuario", "registro", "registrar", "recuperar", "olvid"):
        assert forbidden not in lowered, (
            f"La pantalla de ingreso no debe ofrecer «{forbidden}»."
        )


def test_login_screen_has_real_button_and_associated_alert():
    _, section = login_section()

    assert re.search(
        r'<button\b[^>]*type="submit"[^>]*>\s*Ingresar\s*</button>',
        section,
    ), "Debe haber un botón real «Ingresar» que envíe el formulario."

    alert = re.search(r'<[a-z]+\b[^>]*id="login-error"[^>]*>', section)
    assert alert, "Debe existir un contenedor de error con id login-error."
    assert re.search(r'\brole="alert"', alert.group(0)), (
        "El error debe tener role=\"alert\" para anunciarse."
    )

    password_tag = re.search(r'<input\b[^>]*type="password"[^>]*>', section).group(0)
    described = re.search(r'\baria-describedby="([^"]+)"', password_tag)
    assert described and "login-error" in described.group(1).split(), (
        "El campo de contraseña debe quedar asociado al error con aria-describedby."
    )

    assert re.search(r"<h[12]\b[^>]*>[^<]+</h[12]>", section), (
        "La pantalla de ingreso debe mostrar un título."
    )


def test_no_session_data_lives_in_browser_storage():
    for path in (INDEX, API, AUTH, ROUTER, HOME):
        source = path.read_text(encoding="utf-8")
        assert "localStorage" not in source, (
            f"{path.name} no debe guardar la sesión ni datos de acceso en localStorage."
        )
        assert "sessionStorage" not in source, (
            f"{path.name} no debe guardar la sesión en sessionStorage."
        )


def test_api_exports_auth_functions_and_endpoints():
    source = API.read_text(encoding="utf-8")
    for name in ("authStatus", "login", "logout"):
        assert re.search(rf"export\s+(?:async\s+)?function\s+{name}\b", source), (
            f"api.js debe exportar {name}."
        )
    for endpoint in ("/api/auth/status", "/api/auth/login", "/api/auth/logout"):
        assert f'"{endpoint}"' in source, f"api.js debe llamar a {endpoint}."


def test_api_handles_global_401_unauthorized_and_reads_wait_seconds():
    source = API.read_text(encoding="utf-8")
    body = function_body(source, "readResponse", API)

    assert "401" in body, "readResponse debe mirar el estado 401."
    assert '"UNAUTHORIZED"' in body or "'UNAUTHORIZED'" in body, (
        "El manejo global debe identificar el código UNAUTHORIZED."
    )
    assert "seconds" in body, "api.js debe leer los segundos de LOGIN_WAIT."

    condition = re.search(
        r"if\s*\((?:[^)])*UNAUTHORIZED(?:[^)])*\)",
        body,
        re.DOTALL,
    )
    assert condition, "Debe haber una condición específica para UNAUTHORIZED."
    assert "401" in condition.group(0), (
        "La condición de UNAUTHORIZED debe exigir estado 401."
    )
    assert "INVALID_PASSWORD" not in condition.group(0), (
        "INVALID_PASSWORD no debe disparar el camino de 401 global."
    )
    assert "INVALID_PASSWORD" not in body, (
        "readResponse no debe tratar INVALID_PASSWORD como sesión vencida."
    )


def test_auth_module_has_required_texts_and_never_logs_or_urls_password():
    source = AUTH.read_text(encoding="utf-8")

    for text in ("Contraseña incorrecta", "Ingresar", "Cerrar sesión"):
        assert text in source, f"auth.js debe contener el texto «{text}»."

    assert "console." not in source, "auth.js no debe escribir en console."
    assert "localStorage" not in source and "sessionStorage" not in source

    for line in source.splitlines():
        lowered = line.lower()
        if "password" in lowered or "contraseña" in lowered:
            assert "location" not in lowered, (
                "La contraseña nunca debe ir en la URL (location)."
            )
            assert "history." not in lowered, (
                "La contraseña nunca debe ir en la URL (history)."
            )
            assert "urlsearchparams" not in lowered, (
                "La contraseña nunca debe ir en la URL (URLSearchParams)."
            )
            assert "console." not in lowered, (
                "La contraseña nunca debe escribirse en console."
            )


def test_auth_submit_sends_empty_password_to_api_unless_waiting_locally():
    source = AUTH.read_text(encoding="utf-8")
    body = function_body(source, "handleSubmit", AUTH)

    assert "waitSeconds > 0" in body, (
        "Si hay una espera local, el envío debe mostrar el aviso y no llamar a la API."
    )
    assert 'password === ""' not in body, (
        "El campo vacío no debe cortarse en el navegador: lo evalúa la API."
    )
    assert "apiLogin(password)" in body, (
        "El envío sin espera local debe llegar a la API, incluso vacío."
    )
    assert body.index("waitSeconds > 0") < body.index("apiLogin(password)"), (
        "La espera local se revisa antes de llamar a la API."
    )


def test_home_shows_logout_only_with_password_mode_and_active_session():
    source = HOME.read_text(encoding="utf-8")
    assert "Cerrar sesión" in source, "Inicio debe ofrecer «Cerrar sesión»."

    index = source.index("Cerrar sesión")
    window = source[max(0, index - 700):index + 300]
    assert "isPasswordMode" in window, (
        "«Cerrar sesión» debe depender del modo con contraseña."
    )
    assert "isAuthenticated" in window, (
        "«Cerrar sesión» debe depender de una sesión activa."
    )
    assert "logout" in source, "Inicio debe llamar a la acción de cerrar sesión."


def test_router_checks_auth_status_before_drawing_any_route():
    source = ROUTER.read_text(encoding="utf-8")
    assert "loadAuthStatus" in source, (
        "router.js debe consultar el estado de sesión al cargar."
    )
    assert "isLocked" in source, (
        "router.js no debe dibujar rutas mientras el ingreso esté bloqueado."
    )


def test_styles_cover_locked_shell_and_login_screen():
    css = STYLES.read_text(encoding="utf-8")
    assert "auth-locked" in css, "styles.css debe ocultar la app mientras se muestra el ingreso."
    assert ".login-screen" in css, "styles.css debe definir la pantalla de ingreso."
    assert re.search(r'input\[type="password"\]', css), (
        "El campo de contraseña debe compartir el estilo de los campos."
    )
    assert ".logout-area" in css, "styles.css debe estilar el área de «Cerrar sesión»."
