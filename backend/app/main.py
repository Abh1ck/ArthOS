from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import RequestResponseEndpoint
from starlette.responses import Response

from app.api.auth import DemoTokenManager
from app.api.routes import router
from app.api.v1.routes import router as v1_router
from app.core.config import Settings, get_settings
from app.core.errors import install_exception_handlers
from app.core.logging import configure_logging
from app.db.session import create_database_engine, create_session_factory


def create_app(settings: Settings | None = None) -> FastAPI:
    app_settings = settings or get_settings()
    configure_logging(app_settings.log_level)
    database_engine = create_database_engine(app_settings.database_url)

    @asynccontextmanager
    async def lifespan(_application: FastAPI) -> AsyncGenerator[None, None]:
        assert _application.state.db_engine is database_engine
        try:
            yield
        finally:
            database_engine.dispose()

    application = FastAPI(
        title=app_settings.app_name,
        version="0.2.0",
        description=(
            "ArthOS REST API. Financial records and actions are synthetic demo data; "
            "optional Gemini processing is configuration-dependent."
        ),
        lifespan=lifespan,
    )
    application.state.settings = app_settings
    application.state.db_engine = database_engine
    application.state.session_factory = create_session_factory(database_engine)
    application.state.demo_token_manager = (
        DemoTokenManager(app_settings.demo_login_secret)
        if app_settings.demo_login_secret is not None
        else None
    )
    application.include_router(router)
    application.include_router(v1_router)
    application.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.cors_origins,
        allow_credentials=False,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=[
            "Authorization",
            "Content-Type",
            "X-Demo-Login-Key",
            "X-Request-ID",
        ],
        expose_headers=["X-Request-ID"],
    )
    install_exception_handlers(application)

    @application.middleware("http")
    async def add_request_id(
        request: Request,
        call_next: RequestResponseEndpoint,
    ) -> Response:
        request_id = str(uuid4())
        request.state.request_id = request_id
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response

    return application


app = create_app()
