from fastapi import APIRouter, Depends, HTTPException, Response

from .deps import get_current_user, settings
from .repository import active_user
from .schemas import Login, User
from .security import COOKIE, issue

router = APIRouter(prefix="/auth")


@router.post("/login")
def login(body: Login, response: Response, config=Depends(settings)) -> User:
    user = active_user(config.auth_db_path, body.username, body.password)
    if not user:
        raise HTTPException(401, "Invalid username or password")
    response.set_cookie(COOKIE, issue(user, config), max_age=config.jwt_expire_minutes * 60,
                        httponly=True, secure=config.cookie_secure, samesite="lax")
    return user


@router.post("/logout", status_code=204)
def logout(response: Response, config=Depends(settings)):
    response.delete_cookie(COOKIE, httponly=True, secure=config.cookie_secure, samesite="lax")


@router.get("/me")
def me(user: User = Depends(get_current_user)) -> User:
    return user
