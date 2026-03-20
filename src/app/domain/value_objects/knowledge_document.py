from dataclasses import dataclass, field

from .base import ValueObject


@dataclass(frozen=True)
class KnowledgeDocument(ValueObject):
    content: str
    doc_id: str
    title: str = ""
    tags: tuple[str, ...] = field(default_factory=tuple)
    source_file: str = ""
