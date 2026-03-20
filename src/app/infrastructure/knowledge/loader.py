import glob
import logging
import pathlib
import uuid
from typing import Any

import yaml

from app.domain.value_objects.knowledge_document import KnowledgeDocument

logger = logging.getLogger(__name__)


def _entry_to_text(entry: dict[str, Any]) -> str:
    parts: list[str] = []
    if title := entry.get("title"):
        parts.append(f"Заголовок: {title}")
    if summary := entry.get("summary"):
        parts.append(f"Краткое описание: {summary}")
    if (body := entry.get("body", "")) and body.strip():
        parts.append(f"Основной текст:\n{body.strip()}")
    for section in entry.get("sections", []):
        parts.append(f"Раздел «{section.get('title', '')}»:\n{section.get('content', '').strip()}")
    for qa in entry.get("qa", []):
        parts.append(f"Вопрос: {qa.get('question', '')}\nОтвет: {qa.get('answer', '')}")
    return "\n\n".join(parts)


def load_knowledge_documents(knowledge_dir: str) -> list[KnowledgeDocument]:
    pattern = str(pathlib.Path(knowledge_dir) / "*.yaml")
    files = glob.glob(pattern)
    if not files:
        logger.warning("No YAML files found in '%s'", knowledge_dir)
        return []

    docs: list[KnowledgeDocument] = []
    for file_path in files:
        try:
            with open(file_path, encoding="utf-8") as fh:
                data = yaml.safe_load(fh)
        except Exception as exc:  # noqa: BLE001
            logger.error("Failed to load %s: %s", file_path, exc)
            continue

        for entry in data.get("entries", []):
            text = _entry_to_text(entry)
            if text.strip():
                docs.append(
                    KnowledgeDocument(
                        content=text,
                        doc_id=entry.get("id", str(uuid.uuid4())),
                        title=entry.get("title", ""),
                        tags=tuple(entry.get("tags", [])),
                        source_file=pathlib.Path(file_path).name,
                    )
                )

    logger.info("Loaded %d knowledge documents from %s", len(docs), knowledge_dir)
    return docs
