"""Token issue and check in app.core.security.

Pins what decode_token and admin_required promise across the python-jose ->
PyJWT move: a token is only accepted with the configured secret and algorithm,
it must carry `exp` and `sub`, and a non-admin role is a 403, not a 401.
"""

import base64
import hashlib
import hmac
import json
import time

import jwt
import pytest
from fastapi import HTTPException
from fastapi.security import HTTPAuthorizationCredentials

from app.core import security
from app.core.config import settings


def _bearer(token: str) -> HTTPAuthorizationCredentials:
    return HTTPAuthorizationCredentials(scheme="Bearer", credentials=token)


def _status(fn, *args) -> int:
    with pytest.raises(HTTPException) as exc:
        fn(*args)
    return exc.value.status_code


def _sign(claims: dict, key=None, alg: str = "HS256") -> str:
    return jwt.encode(claims, key or settings.secret_key, algorithm=alg)


def _claims(**over) -> dict:
    now = int(time.time())
    claims = {"sub": "admin", "role": "admin", "iat": now, "exp": now + 600, **over}
    return {k: v for k, v in claims.items() if v is not None}


def test_issued_token_round_trips():
    token = security.create_access_token("admin", "admin")
    payload = security.decode_token(token)
    assert payload["sub"] == "admin"
    assert payload["role"] == "admin"
    assert payload["exp"] > payload["iat"]


def test_custom_expiry_is_honoured():
    payload = security.decode_token(security.create_access_token("a", "admin", expires_minutes=5))
    assert payload["exp"] - payload["iat"] == 300


def test_admin_required_returns_the_payload_for_an_admin():
    token = security.create_access_token("admin", "admin")
    assert security.admin_required(_bearer(token))["role"] == "admin"


def test_admin_required_refuses_a_non_admin_with_403():
    token = security.create_access_token("viewer", "analyst")
    assert _status(security.admin_required, _bearer(token)) == 403


def test_admin_required_refuses_missing_credentials_with_401():
    assert _status(security.admin_required, None) == 401


def test_admin_required_refuses_a_non_bearer_scheme_with_401():
    token = security.create_access_token("admin", "admin")
    creds = HTTPAuthorizationCredentials(scheme="Basic", credentials=token)
    assert _status(security.admin_required, creds) == 401


@pytest.mark.parametrize("garbage", ["", "not-a-jwt", "a.b.c", "eyJhbGciOiJIUzI1NiJ9..sig"])
def test_malformed_token_is_401(garbage):
    assert _status(security.decode_token, garbage) == 401


def test_wrong_secret_is_401():
    token = _sign(_claims(), key="some-other-secret-of-a-similar-length-000000")
    assert _status(security.decode_token, token) == 401


def test_tampered_payload_is_401():
    head, _, sig = security.create_access_token("viewer", "analyst").split(".")
    body = base64.urlsafe_b64encode(json.dumps(_claims()).encode()).rstrip(b"=").decode()
    assert _status(security.decode_token, f"{head}.{body}.{sig}") == 401


def test_alg_none_is_401():
    token = jwt.encode(_claims(), None, algorithm="none")
    assert _status(security.decode_token, token) == 401


def test_other_hmac_algorithm_is_401():
    """Only the configured algorithm is accepted, even with the right secret."""
    assert _status(security.decode_token, _sign(_claims(), alg="HS512")) == 401


def test_hand_signed_token_with_the_right_secret_is_accepted():
    """Guards the test helpers above: a token PyJWT did not mint still passes
    when it is genuinely signed with the configured secret."""

    def b64(data: bytes) -> str:
        return base64.urlsafe_b64encode(data).rstrip(b"=").decode()

    signing_input = f"{b64(json.dumps({'alg': 'HS256', 'typ': 'JWT'}).encode())}.{b64(json.dumps(_claims()).encode())}"
    sig = hmac.new(settings.secret_key.encode(), signing_input.encode(), hashlib.sha256).digest()
    assert security.decode_token(f"{signing_input}.{b64(sig)}")["sub"] == "admin"


@pytest.mark.parametrize(
    "claims",
    [
        {"exp": int(time.time()) - 60},
        {"exp": None},
        {"sub": None},
    ],
    ids=["expired", "no-exp", "no-sub"],
)
def test_bad_claims_are_401(claims):
    assert _status(security.decode_token, _sign(_claims(**claims))) == 401
