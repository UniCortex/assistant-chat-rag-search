from dishka import Provider, Scope, provide

from app.setup.config.settings import WorkerSettings, load_worker_settings


class SettingsProvider(Provider):
    scope = Scope.APP

    @provide
    def worker_settings(self) -> WorkerSettings:
        return load_worker_settings()
