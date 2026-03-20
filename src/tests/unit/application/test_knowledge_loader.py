import textwrap
from pathlib import Path

import pytest

from app.infrastructure.knowledge.loader import load_knowledge_documents


def _write_yaml(dir_path: Path, name: str, content: str) -> None:
    (dir_path / name).write_text(textwrap.dedent(content), encoding="utf-8")


@pytest.fixture
def knowledge_dir(tmp_path: Path) -> Path:
    return tmp_path


class TestKnowledgeLoader:
    def test_loads_basic_entry(self, knowledge_dir: Path) -> None:
        _write_yaml(
            knowledge_dir,
            "test.yaml",
            """
            entries:
              - id: "001"
                title: "Library hours"
                body: "Open Mon-Fri 9-21"
                tags: ["library"]
            """,
        )
        docs = load_knowledge_documents(str(knowledge_dir))
        assert len(docs) == 1
        assert docs[0].doc_id == "001"
        assert "Library hours" in docs[0].content
        assert "Open Mon-Fri" in docs[0].content
        assert docs[0].tags == ("library",)

    def test_loads_qa_sections(self, knowledge_dir: Path) -> None:
        _write_yaml(
            knowledge_dir,
            "qa.yaml",
            """
            entries:
              - id: "q1"
                title: "FAQ"
                qa:
                  - question: "When is the canteen open?"
                    answer: "From 8 to 18."
            """,
        )
        docs = load_knowledge_documents(str(knowledge_dir))
        assert len(docs) == 1
        assert "Вопрос: When is the canteen open?" in docs[0].content
        assert "Ответ: From 8 to 18." in docs[0].content

    def test_skips_empty_entries(self, knowledge_dir: Path) -> None:
        _write_yaml(
            knowledge_dir,
            "empty.yaml",
            """
            entries:
              - id: "e1"
                title: ""
                body: "   "
            """,
        )
        docs = load_knowledge_documents(str(knowledge_dir))
        assert len(docs) == 0

    def test_returns_empty_list_for_empty_dir(self, knowledge_dir: Path) -> None:
        docs = load_knowledge_documents(str(knowledge_dir))
        assert docs == []

    def test_skips_broken_yaml_file(self, knowledge_dir: Path) -> None:
        (knowledge_dir / "broken.yaml").write_text(": : invalid\n{{}", encoding="utf-8")
        _write_yaml(
            knowledge_dir,
            "good.yaml",
            """
            entries:
              - id: "g1"
                title: "Good"
                body: "Valid content"
            """,
        )
        docs = load_knowledge_documents(str(knowledge_dir))
        assert len(docs) == 1
        assert docs[0].doc_id == "g1"

    def test_multiple_files(self, knowledge_dir: Path) -> None:
        for i in range(3):
            _write_yaml(
                knowledge_dir,
                f"file{i}.yaml",
                f"""
                entries:
                  - id: "{i}"
                    title: "Title {i}"
                    body: "Content {i}"
                """,
            )
        docs = load_knowledge_documents(str(knowledge_dir))
        assert len(docs) == 3
