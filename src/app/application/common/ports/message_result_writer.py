from abc import ABC, abstractmethod
from collections.abc import Awaitable

from app.domain.value_objects.ids_and_text import MessageId, SessionId


class MessageResultWriter(ABC):
    @abstractmethod
    def save_answer(
        self,
        session_id: SessionId,
        message_id: MessageId,
        answer: str,
    ) -> Awaitable[None]:
        raise NotImplementedError

    @abstractmethod
    def save_error(
        self,
        session_id: SessionId,
        message_id: MessageId,
        detail: str,
    ) -> Awaitable[None]:
        raise NotImplementedError
