import uuid
from dataclasses import FrozenInstanceError

import pytest

from app.domain.exceptions.message import EmptyQuestionError
from app.domain.value_objects.ids_and_text import QuestionText, SessionId
from app.domain.value_objects.knowledge_document import KnowledgeDocument


class TestSessionId:
    def test_roundtrip(self) -> None:
        raw = str(uuid.uuid4())
        assert str(SessionId.from_str(raw)) == raw

    def test_equality(self) -> None:
        raw = str(uuid.uuid4())
        assert SessionId.from_str(raw) == SessionId.from_str(raw)

    def test_invalid_raises(self) -> None:
        with pytest.raises(ValueError):
            SessionId.from_str("not-a-uuid")


class TestQuestionText:
    def test_valid(self) -> None:
        qt = QuestionText(value="When does the library close?")
        assert str(qt) == "When does the library close?"

    def test_empty_raises(self) -> None:
        with pytest.raises(EmptyQuestionError):
            QuestionText(value="")

    def test_whitespace_raises(self) -> None:
        with pytest.raises(EmptyQuestionError):
            QuestionText(value="   ")

    def test_frozen(self) -> None:
        qt = QuestionText(value="Hello")
        with pytest.raises(FrozenInstanceError):
            qt.value = "changed"  # type: ignore[misc]


class TestKnowledgeDocument:
    def test_basic_fields(self) -> None:
        doc = KnowledgeDocument(
            content="Some text",
            doc_id="abc",
            title="Test",
            tags=("tag1",),
            source_file="file.yaml",
        )
        assert doc.content == "Some text"
        assert doc.tags == ("tag1",)

    def test_frozen(self) -> None:
        doc = KnowledgeDocument(content="x", doc_id="1")
        with pytest.raises(FrozenInstanceError):
            doc.content = "y"  # type: ignore[misc]
