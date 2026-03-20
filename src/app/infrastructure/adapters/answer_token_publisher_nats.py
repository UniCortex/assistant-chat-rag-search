import json

from nats.aio.client import Client as NatsClient

from app.application.common.ports.answer_token_publisher import AnswerTokenPublisher
from app.domain.value_objects.ids_and_text import MessageId


class NatsAnswerTokenPublisher(AnswerTokenPublisher):
    def __init__(
        self,
        nats_client: NatsClient,
        answers_subject_prefix: str,
    ) -> None:
        self._nats = nats_client
        self._prefix = answers_subject_prefix

    def _subject(self, message_id: MessageId) -> str:
        return f"{self._prefix}{message_id}"

    async def publish_token(self, message_id: MessageId, token: str) -> None:
        payload = json.dumps({"event": "token", "data": token}).encode()
        await self._nats.publish(self._subject(message_id), payload)

    async def publish_done(self, message_id: MessageId) -> None:
        payload = json.dumps({"event": "done", "data": "end"}).encode()
        await self._nats.publish(self._subject(message_id), payload)
