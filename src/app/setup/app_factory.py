from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import structlog
from dishka import make_async_container
from dishka.integrations.fastapi import setup_dishka
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.infrastructure.web.tracing import tracing_middleware
from app.presentation.messaging.nats_consumer import NatsQuestionConsumer
from app.setup.config.logging import configure_logging
from app.setup.config.settings import load_worker_settings
from app.setup.ioc.application import ApplicationProvider
from app.setup.ioc.infrastructure import InfrastructureProvider
from app.setup.ioc.settings import SettingsProvider

logger = structlog.get_logger(__name__)


def create_app() -> FastAPI:
    settings = load_worker_settings()
    configure_logging(settings)

    container = make_async_container(
        SettingsProvider(),
        InfrastructureProvider(),
        ApplicationProvider(),
    )

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        logger.info("rag_worker_startup")
        async with container() as request_container:
            consumer = await request_container.get(NatsQuestionConsumer)
            await consumer.start()
            logger.info("rag_worker_ready")
            yield
            logger.info("rag_worker_shutdown")
            await consumer.stop()
        logger.info("rag_worker_stopped")

    app = FastAPI(
        title="University AI Assistant — RAG Worker",
        version="1.0.0",
        lifespan=lifespan,
        description=("Clean-Architecture worker that consumes questions from NATS, " "runs a LangGraph RAG pipeline, and streams tokens back."),
    )

    app.middleware("http")(tracing_middleware)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/health", tags=["general"])
    async def health() -> JSONResponse:
        return JSONResponse({"status": "ok"})

    setup_dishka(container, app)
    return app
