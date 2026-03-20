import asyncio
import json
import logging

from nats.aio.client import Client as NatsClient
from nats.aio.msg import Msg
from nats.aio.subscription import Subscription

from app.application.commands.process_question import (
    ProcessQuestionCommand,
    ProcessQuestionHandler,
)
from app.domain.exceptions.message import InvalidPayloadError

logger = logging.getLogger(__name__)


class NatsQuestionConsumer:
    def __init__(
        self,
        nats_client: NatsClient,
        handler: ProcessQuestionHandler,
        subject: str,
        queue_group: str,
    ) -> None:
        self._nats = nats_client
        self._handler = handler
        self._subject = subject
        self._queue_group = queue_group
        self._sub: Subscription | None = None

    async def start(self) -> None:
        self._sub = await self._nats.subscribe(
            self._subject,
            queue=self._queue_group,
            cb=self._on_message,
        )
        logger.info(
            "Subscribed to '%s' (queue group: '%s')",
            self._subject,
            self._queue_group,
        )

    async def stop(self) -> None:
        if self._sub is not None:
            await self._sub.unsubscribe()
            logger.info("Unsubscribed from '%s'", self._subject)

    async def _on_message(self, msg: Msg) -> None:
        try:
            command = self._parse(msg.data)
        except InvalidPayloadError as exc:
            logger.error("Skipping unparseable message: %s", exc)
            return

        asyncio.create_task(self._handler.handle(command))

    @staticmethod
    def _parse(raw: bytes) -> ProcessQuestionCommand:
        try:
            payload = json.loads(raw.decode())
            return ProcessQuestionCommand(
                session_id=payload["session_id"],
                message_id=payload["message_id"],
                question=payload["question"],
            )
        except Exception as exc:  # noqa: BLE001
            raise InvalidPayloadError(str(exc)) from exc
