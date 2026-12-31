"""Tests del servicio puro de acceso (RF-1, 2, 3, 6, 9-14, 16, 24, 25, 28, 30).

Sin Flask, sin base de datos y sin dormir: se usan valores en memoria y un reloj falso.
"""

import hashlib
import hmac
import re

import pytest

from backend.services import auth

PASSWORD = "Taller Ñandú #3"
DAY = 24 * 60 * 60
THIRTY_DAYS = 30 * DAY


class FakeClock:
    """Reloj falso en segundos epoch."""

    def __init__(self, start=1_700_000_000):
        self.now = start

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


def attempt(attempts, ip, provided, configured, now):
    """Flujo de login del plan sobre las funciones puras del servicio."""
    remaining = auth.wait_remaining(attempts, ip, now)
    if remaining > 0:
        return {
            "status": "wait",
            "seconds": remaining,
            "message": auth.wait_message(remaining),
        }
    auth.clear_expired_wait(attempts, ip, now)
    if provided is None or provided == "":
        return {"status": "empty"}
    if auth.check_password(provided, configured):
        auth.record_success(attempts, ip)
        return {"status": "ok"}
    auth.record_failure(attempts, ip, now)
    return {"status": "invalid"}


# --- is_password_mode ------------------------------------------------------


@pytest.mark.parametrize("value", [None, "", "   ", "\t\n", " \t\r\n "])
def test_is_password_mode_false_for_missing_or_blank(value):
    assert auth.is_password_mode(value) is False


@pytest.mark.parametrize("value", ["x", " x ", "\tx\n", PASSWORD])
def test_is_password_mode_true_for_any_non_blank_text(value):
    assert auth.is_password_mode(value) is True


# --- check_password --------------------------------------------------------


def test_check_password_accepts_exact_password_with_spaces_accents_and_symbols():
    assert auth.check_password(PASSWORD, PASSWORD) is True
    assert auth.check_password("  clave  ", "  clave  ") is True
    assert auth.check_password("dos palabras", "dos palabras") is True


def test_check_password_rejects_case_accent_enye_symbol_and_space_changes():
    assert auth.check_password("taller Ñandú #3", PASSWORD) is False
    assert auth.check_password("Taller Nandú #3", PASSWORD) is False
    assert auth.check_password("Taller Ñandu #3", PASSWORD) is False
    assert auth.check_password("Taller Ñandú #4", PASSWORD) is False
    assert auth.check_password("Taller Ñandú #3 ", PASSWORD) is False
    assert auth.check_password(" Taller Ñandú #3", PASSWORD) is False


def test_check_password_does_not_trim_outer_or_inner_spaces():
    assert auth.check_password("clave", "  clave  ") is False
    assert auth.check_password("  clave  ", "clave") is False
    assert auth.check_password("  clave ", "  clave  ") is False
    assert auth.check_password(" clave  ", "  clave  ") is False
    assert auth.check_password("dos  palabras", "dos palabras") is False


def test_check_password_rejects_empty_none_or_non_text_values():
    assert auth.check_password("", PASSWORD) is False
    assert auth.check_password(None, PASSWORD) is False
    assert auth.check_password(PASSWORD, None) is False
    assert auth.check_password("", "") is False
    assert auth.check_password(123, PASSWORD) is False


def test_check_password_uses_compare_digest_over_sha256_digests(monkeypatch):
    calls = []
    real_compare = hmac.compare_digest

    def spy(left, right):
        calls.append((left, right))
        return real_compare(left, right)

    monkeypatch.setattr(auth.hmac, "compare_digest", spy)

    assert auth.check_password("corta", "una contraseña mucho más larga") is False
    assert auth.check_password("clave", "clave") is True

    assert len(calls) == 2
    for left, right in calls:
        assert len(left) == len(right) == 32
    assert calls[0][0] == hashlib.sha256("corta".encode("utf-8")).digest()
    assert calls[0][1] == hashlib.sha256(
        "una contraseña mucho más larga".encode("utf-8")
    ).digest()
    assert calls[1][0] == calls[1][1]


def test_check_password_same_digest_length_for_any_password_length():
    seen = []
    real_compare = hmac.compare_digest

    def spy(left, right):
        seen.append((len(left), len(right)))
        return real_compare(left, right)

    original = auth.hmac.compare_digest
    auth.hmac.compare_digest = spy
    try:
        auth.check_password("a", "b")
        auth.check_password("a" * 200, "b")
        auth.check_password("áéíóúñ #", "x")
    finally:
        auth.hmac.compare_digest = original

    assert seen == [(32, 32), (32, 32), (32, 32)]


# --- password_fingerprint --------------------------------------------------


def test_password_fingerprint_is_versioned_deterministic_and_fixed_format():
    fingerprint = auth.password_fingerprint(PASSWORD)
    assert re.fullmatch(r"pbkdf2_sha256\$100000\$[0-9a-f]{64}", fingerprint)
    assert len(fingerprint) <= 128
    assert auth.password_fingerprint(PASSWORD) == fingerprint


def test_password_fingerprint_uses_pbkdf2_hmac_sha256_with_100000_iterations():
    expected = hashlib.pbkdf2_hmac(
        "sha256",
        PASSWORD.encode("utf-8"),
        auth.FINGERPRINT_SALT,
        100_000,
    ).hex()
    assert auth.password_fingerprint(PASSWORD) == f"pbkdf2_sha256$100000${expected}"


def test_password_fingerprint_changes_with_char_space_accent_or_enye():
    base = auth.password_fingerprint(PASSWORD)
    assert auth.password_fingerprint("Taller Ñandú #4") != base
    assert auth.password_fingerprint(f" {PASSWORD}") != base
    assert auth.password_fingerprint(f"{PASSWORD} ") != base
    assert auth.password_fingerprint("Taller Nandu #3") != base
    assert auth.password_fingerprint("Taller Ñandu #3") != base


def test_password_fingerprint_does_not_contain_password_nor_plain_sha256():
    password = "clave-reconocible-123"
    fingerprint = auth.password_fingerprint(password)
    plain_hash = hashlib.sha256(password.encode("utf-8")).hexdigest()
    assert password not in fingerprint
    assert plain_hash not in fingerprint
    assert fingerprint.split("$")[-1] != plain_hash


# --- new_token / token_hash ------------------------------------------------


def test_new_token_is_random_url_safe_and_long_enough():
    first = auth.new_token()
    second = auth.new_token()
    assert first != second
    assert len(first) >= 32
    assert re.fullmatch(r"[A-Za-z0-9_-]+", first)
    assert re.fullmatch(r"[A-Za-z0-9_-]+", second)


def test_token_hash_is_sha256_hex_deterministic_and_not_the_token():
    token = auth.new_token()
    digest = auth.token_hash(token)
    assert re.fullmatch(r"[0-9a-f]{64}", digest)
    assert digest == auth.token_hash(token)
    assert digest == hashlib.sha256(token.encode("utf-8")).hexdigest()
    assert digest != token
    assert auth.token_hash(auth.new_token()) != digest


# --- sesión de 30 días -----------------------------------------------------


def test_session_expiry_is_exactly_thirty_days():
    start = 1_700_000_000
    assert auth.session_expiry(start) == start + THIRTY_DAYS
    assert auth.session_expiry(start) == start + 30 * 24 * 60 * 60
    assert auth.renewed_expiry(start) == auth.session_expiry(start)


def test_session_is_valid_until_the_exact_expiry_instant():
    start = 1_700_000_000
    expires_at = auth.session_expiry(start)
    assert auth.session_is_valid(expires_at, start) is True
    assert auth.session_is_valid(expires_at, expires_at - 1) is True
    assert auth.session_is_valid(expires_at, expires_at) is False
    assert auth.session_is_valid(expires_at, expires_at + 1) is False


def test_renewing_on_day_29_gives_thirty_more_days():
    start = 1_700_000_000
    expires_at = auth.session_expiry(start)
    day_29 = start + 29 * DAY
    assert auth.session_is_valid(expires_at, day_29) is True
    renewed = auth.renewed_expiry(day_29)
    assert renewed == day_29 + THIRTY_DAYS
    assert auth.session_is_valid(renewed, day_29) is True
    assert auth.session_is_valid(renewed, day_29 + THIRTY_DAYS - 1) is True
    assert auth.session_is_valid(renewed, day_29 + THIRTY_DAYS) is False


# --- limitación de intentos ------------------------------------------------


def test_first_and_second_failure_do_not_arm_wait_but_third_arms_five_seconds():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.10"

    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0
    assert attempts[ip]["failures"] == 1
    assert attempts[ip]["level"] == -1

    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0
    assert attempts[ip]["failures"] == 2
    assert attempts[ip]["level"] == -1

    auth.record_failure(attempts, ip, clock())
    assert attempts[ip]["level"] == 0
    assert attempts[ip]["wait_until"] == clock.now + 5
    assert auth.wait_remaining(attempts, ip, clock()) == 5


def test_wait_remaining_rounds_seconds_up():
    attempts = {}
    clock = FakeClock(1_700_000_000)
    ip = "192.0.2.11"
    for _ in range(3):
        auth.record_failure(attempts, ip, clock())

    assert auth.wait_remaining(attempts, ip, clock()) == 5
    clock.advance(2)
    assert auth.wait_remaining(attempts, ip, clock()) == 3
    clock.advance(0.5)
    assert auth.wait_remaining(attempts, ip, clock()) == 3
    clock.advance(1.8)
    assert auth.wait_remaining(attempts, ip, clock()) == 1
    clock.advance(0.7)
    assert auth.wait_remaining(attempts, ip, clock()) == 0


def test_attempts_during_active_wait_are_rejected_without_changing_state():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.12"
    for _ in range(3):
        auth.record_failure(attempts, ip, clock())
    snapshot = {key: dict(value) for key, value in attempts.items()}

    for provided in (PASSWORD, "incorrecta", "", None):
        result = attempt(attempts, ip, provided, PASSWORD, clock())
        assert result["status"] == "wait"
        assert result["seconds"] == 5
        assert result["message"] == "Esperá 5 segundos."
        assert attempts == snapshot

    clock.advance(2)
    snapshot = {key: dict(value) for key, value in attempts.items()}
    result = attempt(attempts, ip, PASSWORD, PASSWORD, clock())
    assert result == {
        "status": "wait",
        "seconds": 3,
        "message": "Esperá 3 segundos.",
    }
    assert attempts == snapshot

    auth.record_failure(attempts, ip, clock())
    assert attempts == snapshot


def test_expired_wait_escalates_10_20_40_60_and_caps_at_60():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.13"
    for _ in range(3):
        auth.record_failure(attempts, ip, clock())

    for expected in (10, 20, 40, 60, 60):
        remaining = auth.wait_remaining(attempts, ip, clock())
        clock.advance(remaining)
        auth.clear_expired_wait(attempts, ip, clock())
        assert auth.wait_remaining(attempts, ip, clock()) == 0

        result = attempt(attempts, ip, "incorrecta", PASSWORD, clock())
        assert result["status"] == "invalid"
        assert auth.wait_remaining(attempts, ip, clock()) == expected


def test_success_after_expired_wait_resets_counter_and_level():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.14"
    for _ in range(3):
        auth.record_failure(attempts, ip, clock())
    clock.advance(5)
    auth.clear_expired_wait(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0

    result = attempt(attempts, ip, PASSWORD, PASSWORD, clock())
    assert result["status"] == "ok"
    assert ip not in attempts

    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0
    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0
    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 5


def test_success_before_three_failures_resets_everything():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.15"
    auth.record_failure(attempts, ip, clock())
    auth.record_failure(attempts, ip, clock())

    result = attempt(attempts, ip, PASSWORD, PASSWORD, clock())
    assert result["status"] == "ok"
    assert ip not in attempts

    auth.record_failure(attempts, ip, clock())
    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 0
    auth.record_failure(attempts, ip, clock())
    assert auth.wait_remaining(attempts, ip, clock()) == 5


def test_failures_and_success_are_independent_per_ip():
    attempts = {}
    clock = FakeClock()
    first = "192.0.2.16"
    second = "198.51.100.20"

    for _ in range(3):
        auth.record_failure(attempts, first, clock())

    assert auth.wait_remaining(attempts, first, clock()) == 5
    assert auth.wait_remaining(attempts, second, clock()) == 0

    result = attempt(attempts, second, PASSWORD, PASSWORD, clock())
    assert result["status"] == "ok"
    assert auth.wait_remaining(attempts, first, clock()) == 5

    auth.record_failure(attempts, second, clock())
    auth.record_failure(attempts, second, clock())
    assert auth.wait_remaining(attempts, second, clock()) == 0

    clock.advance(5)
    auth.clear_expired_wait(attempts, first, clock())
    result = attempt(attempts, first, PASSWORD, PASSWORD, clock())
    assert result["status"] == "ok"
    assert auth.wait_remaining(attempts, first, clock()) == 0

    auth.record_failure(attempts, second, clock())
    assert auth.wait_remaining(attempts, second, clock()) == 5


def test_empty_field_does_not_add_failure_or_touch_wait():
    attempts = {}
    clock = FakeClock()
    ip = "192.0.2.17"

    result = attempt(attempts, ip, "", PASSWORD, clock())
    assert result["status"] == "empty"
    assert attempts == {}
    assert auth.wait_remaining(attempts, ip, clock()) == 0

    auth.record_failure(attempts, ip, clock())
    auth.record_failure(attempts, ip, clock())
    snapshot = {key: dict(value) for key, value in attempts.items()}

    for empty in ("", None):
        result = attempt(attempts, ip, empty, PASSWORD, clock())
        assert result["status"] == "empty"
        assert attempts == snapshot
        assert auth.wait_remaining(attempts, ip, clock()) == 0

    result = attempt(attempts, ip, "incorrecta", PASSWORD, clock())
    assert result["status"] == "invalid"
    assert auth.wait_remaining(attempts, ip, clock()) == 5


def test_wait_message_is_spanish_with_singular_and_plural():
    assert auth.wait_message(5) == "Esperá 5 segundos."
    assert auth.wait_message(1) == "Esperá 1 segundo."
    assert auth.wait_message(60) == "Esperá 60 segundos."


# --- IP real configurable --------------------------------------------------


def test_client_ip_direct_by_default_and_ignores_unconfigured_headers():
    assert auth.client_ip("10.0.0.5", None, "6.6.6.6") == "10.0.0.5"
    assert auth.client_ip("10.0.0.5", "", "6.6.6.6") == "10.0.0.5"
    assert auth.client_ip("10.0.0.5", "   ", "6.6.6.6") == "10.0.0.5"
    assert auth.client_ip("10.0.0.5", "\t \n", "6.6.6.6") == "10.0.0.5"
    assert auth.client_ip(" 10.0.0.5 ", None, None) == "10.0.0.5"


def test_client_ip_uses_configured_header_when_present():
    assert auth.client_ip("10.0.0.5", "X-Forwarded-For", "203.0.113.7") == "203.0.113.7"


def test_client_ip_uses_last_address_with_multiple_or_spoofed_prefix():
    assert (
        auth.client_ip("10.0.0.5", "X-Forwarded-For", "1.2.3.4, 5.6.7.8, 9.10.11.12")
        == "9.10.11.12"
    )
    assert (
        auth.client_ip("10.0.0.5", "X-Forwarded-For", "6.6.6.6, 9.10.11.12")
        == "9.10.11.12"
    )


@pytest.mark.parametrize(
    "value",
    [
        None,
        "",
        "   ",
        "unknown",
        "1.2.3.4, unknown",
        "1.2.3.4,",
        "1.2.3.4, 999.999.999.999",
        "basura",
        "6.6.6.6, no-es-ip",
    ],
)
def test_client_ip_falls_back_to_direct_when_header_value_is_invalid(value):
    assert auth.client_ip("10.0.0.5", "X-Forwarded-For", value) == "10.0.0.5"


def test_normalize_ip_accepts_ipv4_and_ipv6_and_returns_canonical_text():
    assert auth.normalize_ip("10.0.0.5") == "10.0.0.5"
    assert auth.normalize_ip(" 10.0.0.5 ") == "10.0.0.5"
    assert auth.normalize_ip("::1") == "::1"
    assert (
        auth.normalize_ip("2001:0db8:0000:0000:0000:0000:0000:0001")
        == "2001:db8::1"
    )
    assert auth.client_ip("::1", "X-Real-IP", "2001:0db8::1") == "2001:db8::1"
    assert auth.client_ip("10.0.0.5", "X-Forwarded-For", "2001:db8::1") == "2001:db8::1"


@pytest.mark.parametrize(
    "value",
    [None, "", "   ", "unknown", "999.1.1.1", "1.2.3.4:5000", "1.2.3.4/24", 123],
)
def test_normalize_ip_returns_none_for_invalid_values(value):
    assert auth.normalize_ip(value) is None


# --- origen de la petición -------------------------------------------------


def test_same_origin_allows_missing_origin():
    assert auth.same_origin(None, "localhost:5000") is True
    assert auth.same_origin("", "localhost:5000") is True


@pytest.mark.parametrize(
    "origin,host",
    [
        ("http://localhost:5000", "localhost:5000"),
        ("http://LOCALHOST:5000", "localhost:5000"),
        ("http://taller.example", "taller.example"),
        ("https://taller.example", "taller.example"),
        ("http://taller.example:80", "taller.example"),
        ("https://taller.example:443", "taller.example"),
        ("http://taller.example", "taller.example:80"),
        ("https://taller.example", "taller.example:443"),
        ("http://[::1]:5000", "[::1]:5000"),
    ],
)
def test_same_origin_allows_matching_host_with_normalized_default_ports(origin, host):
    assert auth.same_origin(origin, host) is True


@pytest.mark.parametrize(
    "origin,host",
    [
        ("null", "localhost:5000"),
        ("http://otro.sitio", "localhost:5000"),
        ("http://otro.sitio:5000", "localhost:5000"),
        ("http://localhost:5001", "localhost:5000"),
        ("http://localhost", "localhost:5000"),
        ("http://taller.example", "taller.example:443"),
        ("https://taller.example:444", "taller.example"),
        ("http://taller.example:8080", "taller.example:80"),
        ("https://taller.example", "taller.example:80"),
    ],
)
def test_same_origin_rejects_other_host_null_or_other_port(origin, host):
    assert auth.same_origin(origin, host) is False


def test_same_origin_rejects_missing_or_invalid_host_when_origin_is_present():
    assert auth.same_origin("http://localhost:5000", None) is False
    assert auth.same_origin("http://localhost:5000", "") is False
    assert auth.same_origin("http://localhost:bad", "localhost:5000") is False
