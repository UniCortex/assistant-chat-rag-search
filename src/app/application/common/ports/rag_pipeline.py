from abc import ABC, abstractmethod
from collections.abc import AsyncIterator

from app.domain.value_objects.ids_and_text import QuestionText, SessionId


class RagPipeline(ABC):
    @abstractmethod
    def stream_tokens(
        self,
        session_id: SessionId,
        question: QuestionText,
    ) -> AsyncIterator[str]:
        raise NotImplementedError
