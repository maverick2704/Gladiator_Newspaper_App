"""FastAPI application for the Prodify Newspaper."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .auth.router import router as auth
from .config import Settings
from .repository import MappingError
from .router import router as data


def create_app() -> FastAPI:
    app = FastAPI(title="Prodify Newspaper")
    config = app.state.settings = Settings()
    app.add_middleware(CORSMiddleware, allow_origins=[config.vite_origin],
                       allow_credentials=True, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])

    @app.middleware("http")
    async def private_responses(request: Request, call_next):
        response = await call_next(request)
        response.headers["Cache-Control"] = "private, no-store"
        return response

    @app.exception_handler(RequestValidationError)
    async def validation(request: Request, exc):
        if request.url.path == "/auth/login":
            return JSONResponse({"detail": "Invalid username or password"}, status_code=401)
        return JSONResponse({"detail": "Invalid request parameters"}, status_code=422)

    @app.exception_handler(MappingError)
    async def mapping(request: Request, exc):
        return JSONResponse({"detail": str(exc)}, status_code=500)

    app.include_router(auth)
    app.include_router(data)
    return app


app = create_app()
