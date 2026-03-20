from abc import ABC, abstractmethod
from collections.abc import Awaitable

from app.domain.value_objects.ids_and_text import MessageId


class AnswerTokenPublisher(ABC):
    @abstractmethod
    def publish_token(self, message_id: MessageId, token: str) -> Awaitable[None]:
        raise NotImplementedError

    @abstractmethod
    def publish_done(self, message_id: MessageId) -> Awaitable[None]:
        raise NotImplementedError
