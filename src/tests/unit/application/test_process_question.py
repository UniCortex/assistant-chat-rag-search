import uuid
from collections.abc import AsyncGenerator
from typing import Any
from unittest.mock import AsyncMock, MagicMock

import pytest

from app.application.commands.process_question import (
    ProcessQuestionCommand,
    ProcessQuestionHandler,
)
from app.application.common.ports.answer_token_publisher import AnswerTokenPublisher
from app.application.common.ports.message_result_writer import MessageResultWriter
from app.application.common.ports.message_status_writer import MessageStatusWriter
from app.application.common.ports.rag_pipeline import RagPipeline
from app.domain.exceptions.message import EmptyQuestionError


def _async_methods(mock: AsyncMock, *names: str) -> None:
    """Ports use sync defs returning Awaitable; AsyncMock(spec=...) still makes MagicMock children."""
    for name in names:
        setattr(mock, name, AsyncMock())


def _make_command(**kwargs: Any) -> ProcessQuestionCommand:
    defaults: dict[str, Any] = dict(
        session_id=str(uuid.uuid4()),
        message_id=str(uuid.uuid4()),
        question="What is the exam schedule?",
    )
    defaults.update(kwargs)
    return ProcessQuestionCommand(**defaults)


def _make_handler(
    tokens: list[str],
    rag_raises: Exception | None = None,
) -> tuple[ProcessQuestionHandler, dict[str, Any]]:
    mocks: dict[str, Any] = {
        "status": AsyncMock(spec=MessageStatusWriter),
        "result": AsyncMock(spec=MessageResultWriter),
        "publisher": AsyncMock(spec=AnswerTokenPublisher),
        "rag": MagicMock(spec=RagPipeline),
    }
    _async_methods(
        mocks["status"],
        "set_processing",
        "set_completed",
        "set_failed",
    )
    _async_methods(mocks["result"], "save_answer", "save_error")
    _async_methods(mocks["publisher"], "publish_token", "publish_done")

    if rag_raises is not None:

        async def _failing_stream(*_a: Any, **_kw: Any) -> AsyncGenerator[str]:
            raise rag_raises
            yield

        mocks["rag"].stream_tokens.side_effect = _failing_stream
    else:

        async def _token_stream(*_a: Any, **_kw: Any) -> AsyncGenerator[str]:
            for t in tokens:
                yield t

        mocks["rag"].stream_tokens.side_effect = _token_stream

    handler = ProcessQuestionHandler(
        status_writer=mocks["status"],
        result_writer=mocks["result"],
        token_publisher=mocks["publisher"],
        rag_pipeline=mocks["rag"],
    )
    return handler, mocks


@pytest.mark.asyncio
class TestProcessQuestionHandler:
    async def test_happy_path_publishes_all_tokens(self) -> None:
        handler, mocks = _make_handler(tokens=["Hello", " world"])
        await handler.handle(_make_command())

        assert mocks["publisher"].publish_token.await_count == 2
        mocks["publisher"].publish_done.assert_awaited_once()

    async def test_happy_path_saves_full_answer(self) -> None:
        handler, mocks = _make_handler(tokens=["Hello", " world"])
        await handler.handle(_make_command())

        mocks["result"].save_answer.assert_awaited_once()
        _, kwargs = mocks["result"].save_answer.call_args
        assert "Hello world" in (
            mocks["result"].save_answer.call_args[0][2]
            if mocks["result"].save_answer.call_args[0]
            else mocks["result"].save_answer.call_args[1].get("answer", "")
        )

    async def test_happy_path_marks_completed(self) -> None:
        handler, mocks = _make_handler(tokens=["ok"])
        await handler.handle(_make_command())
        mocks["status"].set_completed.assert_awaited_once()

    async def test_on_rag_error_marks_failed(self) -> None:
        handler, mocks = _make_handler(tokens=[], rag_raises=RuntimeError("GPU OOM"))
        await handler.handle(_make_command())

        mocks["status"].set_failed.assert_awaited_once()
        mocks["result"].save_error.assert_awaited_once()

    async def test_on_rag_error_still_publishes_done(self) -> None:
        handler, mocks = _make_handler(tokens=[], rag_raises=RuntimeError("crash"))
        await handler.handle(_make_command())
        mocks["publisher"].publish_done.assert_awaited_once()

    async def test_sets_processing_on_entry(self) -> None:
        handler, mocks = _make_handler(tokens=["hi"])
        await handler.handle(_make_command())
        mocks["status"].set_processing.assert_awaited_once()

    async def test_empty_question_raises_before_rag(self) -> None:
        handler, mocks = _make_handler(tokens=[])
        with pytest.raises(EmptyQuestionError):
            await handler.handle(_make_command(question=""))
        mocks["rag"].stream_tokens.assert_not_called()
