import json
import uuid
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.application.commands.process_question import ProcessQuestionCommand
from app.domain.exceptions.message import InvalidPayloadError
from app.presentation.messaging.nats_consumer import NatsQuestionConsumer


def _make_consumer() -> tuple[NatsQuestionConsumer, AsyncMock]:
    nats_client = AsyncMock()
    handler = AsyncMock()
    consumer = NatsQuestionConsumer(
        nats_client=nats_client,
        handler=handler,
        subject="test.questions",
        queue_group="test-workers",
    )
    return consumer, handler


def _raw(session_id: str, message_id: str, question: str) -> bytes:
    return json.dumps({"session_id": session_id, "message_id": message_id, "question": question}).encode()


class TestNatsConsumerParse:
    def test_valid_payload_parsed(self) -> None:
        sid, mid = str(uuid.uuid4()), str(uuid.uuid4())
        cmd = NatsQuestionConsumer._parse(_raw(sid, mid, "Hello?"))
        assert isinstance(cmd, ProcessQuestionCommand)
        assert cmd.session_id == sid
        assert cmd.message_id == mid
        assert cmd.question == "Hello?"

    def test_missing_field_raises(self) -> None:
        raw = json.dumps({"session_id": "x"}).encode()
        with pytest.raises(InvalidPayloadError):
            NatsQuestionConsumer._parse(raw)

    def test_invalid_json_raises(self) -> None:
        with pytest.raises(InvalidPayloadError):
            NatsQuestionConsumer._parse(b"not-json{{{")


@pytest.mark.asyncio
class TestNatsConsumerDispatch:
    async def test_valid_message_dispatches_to_handler(self) -> None:
        consumer, handler = _make_consumer()
        msg = MagicMock()
        msg.data = _raw(str(uuid.uuid4()), str(uuid.uuid4()), "What time is it?")

        with patch("asyncio.create_task") as mock_task:
            await consumer._on_message(msg)
            mock_task.assert_called_once()

    async def test_invalid_message_does_not_dispatch(self) -> None:
        consumer, handler = _make_consumer()
        msg = MagicMock()
        msg.data = b"garbage"

        with patch("asyncio.create_task") as mock_task:
            await consumer._on_message(msg)
            mock_task.assert_not_called()
