from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class WorkerSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    redis_url: str = Field(..., alias="REDIS_URL")
    nats_url: str = Field(..., alias="NATS_URL")

    openai_api_key: SecretStr = Field(..., alias="OPENAI_API_KEY")
    openai_model: str = Field(..., alias="OPENAI_MODEL")
    openai_embedding_model: str = Field(..., alias="OPENAI_EMBEDDING_MODEL")

    knowledge_dir: str = Field(..., alias="KNOWLEDGE_DIR")
    vector_cache_dir: str = Field(..., alias="VECTOR_CACHE_DIR")

    nats_subject_questions: str = Field(
        default="assistant.questions",
        alias="NATS_SUBJECT_QUESTIONS",
    )
    nats_subject_answers_prefix: str = Field(
        default="assistant.answers.",
        alias="NATS_SUBJECT_ANSWERS_PREFIX",
    )
    nats_queue_group: str = Field(
        default="rag-workers",
        alias="NATS_QUEUE_GROUP",
    )

    processing_ttl: int = Field(default=300, alias="PROCESSING_TTL")
    result_ttl: int = Field(default=900, alias="RESULT_TTL")

    retriever_top_k: int = Field(default=5, alias="RETRIEVER_TOP_K")

    host: str = Field(default="0.0.0.0", alias="HOST")
    port: int = Field(default=8001, alias="PORT")

    log_level: str = Field(default="INFO", alias="LOG_LEVEL")
    workers: int = Field(default=1, alias="WORKERS")


def load_worker_settings() -> WorkerSettings:
    return WorkerSettings()  # type: ignore[call-arg]
