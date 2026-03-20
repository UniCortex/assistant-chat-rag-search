import logging
from dataclasses import dataclass

from app.application.common.ports.answer_token_publisher import AnswerTokenPublisher
from app.application.common.ports.message_result_writer import MessageResultWriter
from app.application.common.ports.message_status_writer import MessageStatusWriter
from app.application.common.ports.rag_pipeline import RagPipeline
from app.domain.value_objects.ids_and_text import MessageId, QuestionText, SessionId

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class ProcessQuestionCommand:
    session_id: str
    message_id: str
    question: str


class ProcessQuestionHandler:
    def __init__(
        self,
        status_writer: MessageStatusWriter,
        result_writer: MessageResultWriter,
        token_publisher: AnswerTokenPublisher,
        rag_pipeline: RagPipeline,
    ) -> None:
        self._status = status_writer
        self._result = result_writer
        self._publisher = token_publisher
        self._rag = rag_pipeline

    async def handle(self, command: ProcessQuestionCommand) -> None:
        session_id = SessionId.from_str(command.session_id)
        message_id = MessageId.from_str(command.message_id)
        question = QuestionText(value=command.question)

        logger.info(
            "Processing message_id=%s session_id=%s question=%.60r",
            message_id,
            session_id,
            command.question,
        )

        await self._status.set_processing(session_id, message_id)

        full_answer: str = ""
        try:
            async for token in self._rag.stream_tokens(session_id, question):
                full_answer += token
                await self._publisher.publish_token(message_id, token)

            await self._result.save_answer(session_id, message_id, full_answer)
            await self._status.set_completed(session_id, message_id)
            logger.info("Completed message_id=%s answer_len=%d", message_id, len(full_answer))

        except Exception as exc:  # noqa: BLE001
            logger.error("Failed message_id=%s: %s", message_id, exc, exc_info=True)
            await self._result.save_error(session_id, message_id, str(exc))
            await self._status.set_failed(session_id, message_id)

        finally:
            await self._publisher.publish_done(message_id)
