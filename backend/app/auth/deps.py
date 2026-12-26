import jwt
from fastapi import Depends, HTTPException, Request

from .repository import active_user
from .schemas import User
from .security import COOKIE, decode


def settings(request: Request):
    return request.app.state.settings


def get_current_user(request: Request, config=Depends(settings)) -> User:
    unauthorized = HTTPException(401, "Authentication required")
    try:
        claims = decode(request.cookies.get(COOKIE, ""), config)
    except (jwt.InvalidTokenError, TypeError, ValueError):
        raise unauthorized from None
    if not isinstance(claims["sub"], str):
        raise unauthorized
    user = active_user(config.auth_db_path, claims["sub"])
    if not user or user.role != claims["role"]:
        raise unauthorized
    return user


def require_role(*roles):
    def check(user: User = Depends(get_current_user)):
        if user.role not in roles:
            raise HTTPException(403, "Access denied")
        return user
    return check
