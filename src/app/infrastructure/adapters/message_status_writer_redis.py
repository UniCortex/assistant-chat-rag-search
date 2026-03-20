from redis.asyncio import Redis

from app.application.common.ports.message_status_writer import MessageStatusWriter
from app.domain.enums.message_status import MessageStatus
from app.domain.value_objects.ids_and_text import MessageId, SessionId
from app.infrastructure.adapters.redis_keys import status_key


class RedisMessageStatusWriter(MessageStatusWriter):
    def __init__(
        self,
        redis: Redis,
        processing_ttl: int,
        result_ttl: int,
    ) -> None:
        self._redis = redis
        self._processing_ttl = processing_ttl
        self._result_ttl = result_ttl

    async def set_processing(self, session_id: SessionId, message_id: MessageId) -> None:
        await self._redis.set(
            status_key(session_id, message_id),
            MessageStatus.PROCESSING,
            ex=self._processing_ttl,
        )

    async def set_completed(self, session_id: SessionId, message_id: MessageId) -> None:
        await self._redis.set(
            status_key(session_id, message_id),
            MessageStatus.COMPLETED,
            ex=self._result_ttl,
        )

    async def set_failed(self, session_id: SessionId, message_id: MessageId) -> None:
        await self._redis.set(
            status_key(session_id, message_id),
            MessageStatus.FAILED,
            ex=self._result_ttl,
        )
