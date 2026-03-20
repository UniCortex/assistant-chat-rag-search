from abc import ABC, abstractmethod
from collections.abc import Awaitable

from app.domain.value_objects.ids_and_text import MessageId, SessionId


class MessageStatusWriter(ABC):
    @abstractmethod
    def set_processing(self, session_id: SessionId, message_id: MessageId) -> Awaitable[None]:
        raise NotImplementedError

    @abstractmethod
    def set_completed(self, session_id: SessionId, message_id: MessageId) -> Awaitable[None]:
        raise NotImplementedError

    @abstractmethod
    def set_failed(self, session_id: SessionId, message_id: MessageId) -> Awaitable[None]:
        raise NotImplementedError
