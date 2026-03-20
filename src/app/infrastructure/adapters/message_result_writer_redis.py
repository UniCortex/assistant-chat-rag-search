from redis.asyncio import Redis

from app.application.common.ports.message_result_writer import MessageResultWriter
from app.domain.value_objects.ids_and_text import MessageId, SessionId
from app.infrastructure.adapters.redis_keys import error_payload, result_key


class RedisMessageResultWriter(MessageResultWriter):
    def __init__(self, redis: Redis, result_ttl: int) -> None:
        self._redis = redis
        self._result_ttl = result_ttl

    async def save_answer(
        self,
        session_id: SessionId,
        message_id: MessageId,
        answer: str,
    ) -> None:
        await self._redis.set(
            result_key(session_id, message_id),
            answer,
            ex=self._result_ttl,
        )

    async def save_error(
        self,
        session_id: SessionId,
        message_id: MessageId,
        detail: str,
    ) -> None:
        await self._redis.set(
            result_key(session_id, message_id),
            error_payload(detail),
            ex=self._result_ttl,
        )
