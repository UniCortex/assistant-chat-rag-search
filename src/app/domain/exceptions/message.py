from .base import DomainError


class EmptyQuestionError(DomainError):
    pass


class InvalidPayloadError(DomainError):
    pass
