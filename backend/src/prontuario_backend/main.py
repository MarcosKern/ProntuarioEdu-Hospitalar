import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from starlette.exceptions import HTTPException
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, Response

from prontuario_backend.config.http import SecurityMiddleware
from prontuario_backend.config.settings import get_settings
from prontuario_backend.config.swagger import enable_bearer_token_input, swagger_config
from prontuario_backend.routes.agendamentos import router as agendamentos_router
from prontuario_backend.routes.api import router
from prontuario_backend.routes.atendimentos import router as atendimentos_router
from prontuario_backend.routes.contextos_assistenciais import (
    router as contextos_assistenciais_router,
)
from prontuario_backend.routes.grupos import router as grupos_router
from prontuario_backend.routes.leitos import router as leitos_router
from prontuario_backend.routes.medicamentos import router as medicamentos_router
from prontuario_backend.routes.pacientes import router as pacientes_router
from prontuario_backend.routes.profissionais import router as profissionais_router
from prontuario_backend.routes.sinais_vitais import router as sinais_vitais_router
from prontuario_backend.routes.turmas import router as turmas_router
from prontuario_backend.routes.unidades import router as unidades_router
from prontuario_backend.views.errors import error_body


def create_app() -> FastAPI:
    settings = get_settings()
    production = settings.app_env == "production"
    logger = logging.getLogger("prontuario.requests")
    logger.setLevel(logging.INFO)
    if not logger.handlers:
        logger.addHandler(logging.StreamHandler())
    app = FastAPI(**swagger_config(settings))
    enable_bearer_token_input(app)
    app.add_middleware(SecurityMiddleware, settings=settings)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE"],
        allow_headers=["Authorization", "Content-Type"],
        expose_headers=["X-Request-ID"],
    )
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.allowed_hosts)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc):
        message = (
            exc.detail if isinstance(exc.detail, str) else "Requisição não concluída"
        )
        return JSONResponse(
            error_body(f"http_{exc.status_code}", request.state.request_id, message),
            exc.status_code,
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc):
        # Never echo invalid input values, which may contain credentials or records.
        return JSONResponse(
            error_body("validation_error", request.state.request_id), 422
        )

    app.include_router(router)
    if not production:
        app.include_router(pacientes_router)
        app.include_router(agendamentos_router)
        app.include_router(grupos_router)
        app.include_router(atendimentos_router)
        app.include_router(medicamentos_router)
        app.include_router(turmas_router)
        app.include_router(unidades_router)
        app.include_router(contextos_assistenciais_router)
        app.include_router(leitos_router)
        app.include_router(profissionais_router)
        app.include_router(sinais_vitais_router)

        @app.get("/metrics", include_in_schema=False)
        def metrics():
            registry = getattr(app.state, "metrics", None)
            return Response(
                generate_latest(registry) if registry else b"",
                media_type=CONTENT_TYPE_LATEST,
            )

    return app


app = create_app()
