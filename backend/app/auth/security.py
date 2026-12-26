from datetime import datetime, timedelta, timezone
from secrets import token_bytes

import bcrypt
import jwt

COOKIE = "prodify_session"
_DUMMY = bcrypt.hashpw(token_bytes(32), bcrypt.gensalt(rounds=12))


def verify(password, digest):
    try:
        raw = password.get_secret_value().encode()
    except UnicodeError:
        return False
    if not 1 <= len(raw) <= 72:
        return False
    try:
        matches = bcrypt.checkpw(raw, digest.encode() if digest else _DUMMY)
        return matches and bool(digest)
    except ValueError:
        return False


def issue(user, settings):
    expires = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expire_minutes)
    return jwt.encode(
        {"sub": user.username, "role": user.role, "exp": expires},
        settings.jwt_secret.get_secret_value(), algorithm="HS256"
    )


def decode(token, settings):
    return jwt.decode(
        token, settings.jwt_secret.get_secret_value(), algorithms=["HS256"],
        options={"require": ["sub", "role", "exp"]},
    )
