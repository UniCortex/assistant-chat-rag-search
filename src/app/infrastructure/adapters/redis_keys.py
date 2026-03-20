import json

from app.domain.value_objects.ids_and_text import MessageId, SessionId


def status_key(session_id: SessionId, message_id: MessageId) -> str:
    return f"message:{session_id}:{message_id}:status"


def result_key(session_id: SessionId, message_id: MessageId) -> str:
    return f"message:{session_id}:{message_id}:result"


def error_payload(detail: str) -> str:
    return json.dumps({"detail": detail})
