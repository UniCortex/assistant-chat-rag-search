import uuid
from dataclasses import dataclass

from .base import ValueObject


@dataclass(frozen=True)
class SessionId(ValueObject):
    value: uuid.UUID

    @classmethod
    def from_str(cls, raw: str) -> "SessionId":
        return cls(value=uuid.UUID(raw))

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class MessageId(ValueObject):
    value: uuid.UUID

    @classmethod
    def from_str(cls, raw: str) -> "MessageId":
        return cls(value=uuid.UUID(raw))

    def __str__(self) -> str:
        return str(self.value)


@dataclass(frozen=True)
class QuestionText(ValueObject):
    value: str

    def __post_init__(self) -> None:
        if not self.value or not self.value.strip():
            from app.domain.exceptions.message import EmptyQuestionError

            raise EmptyQuestionError("Question text cannot be empty.")

    def __str__(self) -> str:
        return self.value
