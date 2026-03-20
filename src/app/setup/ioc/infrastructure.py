import logging
from collections.abc import AsyncGenerator

import nats as nats_lib
from dishka import Provider, Scope, provide
from langchain_community.vectorstores import FAISS
from nats.aio.client import Client as NatsClient
from redis.asyncio import Redis, from_url

from app.application.common.ports.answer_token_publisher import AnswerTokenPublisher
from app.application.common.ports.message_result_writer import MessageResultWriter
from app.application.common.ports.message_status_writer import MessageStatusWriter
from app.application.common.ports.rag_pipeline import RagPipeline
from app.infrastructure.adapters.answer_token_publisher_nats import (
    NatsAnswerTokenPublisher,
)
from app.infrastructure.adapters.message_result_writer_redis import (
    RedisMessageResultWriter,
)
from app.infrastructure.adapters.message_status_writer_redis import (
    RedisMessageStatusWriter,
)
from app.infrastructure.knowledge.loader import load_knowledge_documents
from app.infrastructure.knowledge.vector_store import build_or_load_vector_store
from app.infrastructure.rag.pipeline import LangGraphRagPipeline
from app.setup.config.settings import WorkerSettings

logger = logging.getLogger(__name__)


class InfrastructureProvider(Provider):
    scope = Scope.APP

    @provide
    async def redis(self, settings: WorkerSettings) -> AsyncGenerator[Redis]:
        client: Redis = await from_url(settings.redis_url, decode_responses=True)
        logger.info("Redis connected: %s", settings.redis_url)
        try:
            yield client
        finally:
            await client.aclose()
            logger.info("Redis disconnected")

    @provide
    async def nats_client(self, settings: WorkerSettings) -> AsyncGenerator[NatsClient]:
        client = await nats_lib.connect(settings.nats_url)
        logger.info("NATS connected: %s", settings.nats_url)
        try:
            yield client
        finally:
            await client.drain()
            logger.info("NATS drained")

    @provide
    def vector_store(self, settings: WorkerSettings) -> FAISS:
        logger.info("Loading knowledge base from %s", settings.knowledge_dir)
        documents = load_knowledge_documents(settings.knowledge_dir)
        store = build_or_load_vector_store(
            documents=documents,
            knowledge_dir=settings.knowledge_dir,
            cache_dir=settings.vector_cache_dir,
            openai_api_key=settings.openai_api_key.get_secret_value(),
            embedding_model=settings.openai_embedding_model,
        )
        return store

    @provide
    def message_status_writer(
        self,
        redis: Redis,
        settings: WorkerSettings,
    ) -> MessageStatusWriter:
        return RedisMessageStatusWriter(
            redis=redis,
            processing_ttl=settings.processing_ttl,
            result_ttl=settings.result_ttl,
        )

    @provide
    def message_result_writer(
        self,
        redis: Redis,
        settings: WorkerSettings,
    ) -> MessageResultWriter:
        return RedisMessageResultWriter(
            redis=redis,
            result_ttl=settings.result_ttl,
        )

    @provide
    def answer_token_publisher(
        self,
        nats_client: NatsClient,
        settings: WorkerSettings,
    ) -> AnswerTokenPublisher:
        return NatsAnswerTokenPublisher(
            nats_client=nats_client,
            answers_subject_prefix=settings.nats_subject_answers_prefix,
        )

    @provide
    def rag_pipeline(
        self,
        vector_store: FAISS,
        settings: WorkerSettings,
    ) -> RagPipeline:
        return LangGraphRagPipeline(
            vector_store=vector_store,
            openai_api_key=settings.openai_api_key.get_secret_value(),
            model=settings.openai_model,
            top_k=settings.retriever_top_k,
        )
