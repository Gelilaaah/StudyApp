"""Authentication: password hashing, signed bearer tokens, and the FastAPI
dependency that resolves the current user.

Two deliberate choices keep this dependency-free (the project ships plain
sqlite3 and no ORM, so we avoid pulling in a crypto stack here):

* Passwords are hashed with PBKDF2-HMAC-SHA256 (200,000 iterations, per-user
  random salt). This is the same scheme Django uses by default and is approved
  for password storage by NIST (SP 800-63B). bcrypt/argon2 would be equally
  fine; PBKDF2 is used here only because it needs no third-party package. The
  stored format is versioned so a different scheme can be added later without
  breaking existing hashes.
* Tokens are standard HS256 JWTs built with hmac + hashlib. They are
  byte-compatible with PyJWT, so the scheme can be swapped without changing
  the wire format.

Nothing here logs secrets.
"""
import base64
import hashlib
import hmac
import json
import logging
import secrets
import time
from typing import Optional

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

import config
import db

log = logging.getLogger("studylight.auth")

PBKDF2_ALGO = "pbkdf2_sha256"
PBKDF2_ITERATIONS = 200_000
SALT_BYTES = 16
MIN_PASSWORD_LEN = config.MIN_PASSWORD_LEN


# ========================================================== password hashing
def hash_password(password: str) -> str:
    """Hash a plaintext password into a versioned, self-describing string."""
    salt = secrets.token_bytes(SALT_BYTES)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, PBKDF2_ITERATIONS)
    return "$".join(
        [PBKDF2_ALGO, str(PBKDF2_ITERATIONS), _b64(salt), _b64(dk)]
    )


def verify_password(password: str, stored: str) -> bool:
    """Constant-time check of a password against a stored hash. Never raises."""
    try:
        algo, iterations, salt_b64, hash_b64 = stored.split("$")
        if algo != PBKDF2_ALGO:
            return False
        salt = _unb64(salt_b64)
        expected = _unb64(hash_b64)
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iterations))
        return hmac.compare_digest(dk, expected)
    except (ValueError, TypeError, AttributeError):
        return False


def _b64(raw: bytes) -> str:
    return base64.b64encode(raw).decode("ascii")


def _unb64(text: str) -> bytes:
    return base64.b64decode(text.encode("ascii"))


# ================================================================== tokens
def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def create_token(user_id: int, ttl_hours: Optional[int] = None) -> str:
    """Return a signed HS256 JWT (header.payload.signature) for a user id."""
    ttl = config.TOKEN_TTL_HOURS if ttl_hours is None else ttl_hours
    now = int(time.time())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {"sub": str(user_id), "iat": now, "exp": now + int(ttl) * 3600}
    signing_input = ".".join([
        _b64url(json.dumps(header, separators=(",", ":")).encode("utf-8")),
        _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8")),
    ])
    signature = hmac.new(config.JWT_SECRET.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{_b64url(signature)}"


def decode_token(token: str) -> Optional[int]:
    """Verify signature and expiry. Returns the user id, or None if invalid."""
    try:
        header_b64, payload_b64, signature_b64 = token.split(".")
    except (ValueError, AttributeError):
        return None
    signing_input = f"{header_b64}.{payload_b64}"
    expected = hmac.new(config.JWT_SECRET.encode("utf-8"), signing_input.encode("ascii"), hashlib.sha256).digest()
    try:
        if not hmac.compare_digest(expected, _b64url_decode(signature_b64)):
            return None
        payload = json.loads(_b64url_decode(payload_b64))
    except (ValueError, TypeError):
        return None
    if int(payload.get("exp", 0)) < time.time():
        return None
    try:
        return int(payload["sub"])
    except (KeyError, TypeError, ValueError):
        return None


# ============================================================== dependency
_bearer = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(_bearer),
) -> dict:
    """FastAPI dependency: resolve the bearer token into the user row.

    Raises 401 for a missing, malformed or expired token so every protected
    route can simply take a `user: dict = Depends(get_current_user)` argument.
    """
    unauthorized = HTTPException(
        status_code=401,
        detail="Sign in to continue.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None or not credentials.credentials:
        raise unauthorized
    user_id = decode_token(credentials.credentials)
    if not user_id:
        raise unauthorized
    user = db.get_user(user_id)
    if not user:
        raise unauthorized
    return user
