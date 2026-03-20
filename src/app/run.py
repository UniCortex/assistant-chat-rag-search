import uvicorn

from app.setup.app_factory import create_app
from app.setup.config.logging import configure_logging
from app.setup.config.settings import load_worker_settings

app = create_app()


if __name__ == "__main__":
    settings = load_worker_settings()
    log_config = configure_logging(settings)
    uvicorn.run(
        "app.run:app",
        host=settings.host,
        port=settings.port,
        loop="uvloop",
        reload=False,
        log_config=log_config,
        workers=settings.workers,
    )
