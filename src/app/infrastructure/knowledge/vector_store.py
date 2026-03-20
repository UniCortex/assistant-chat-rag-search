import hashlib
import json
import logging
import os
import pathlib

from langchain_community.vectorstores import FAISS
from langchain_core.documents import Document as LcDocument
from langchain_openai import OpenAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import SecretStr

from app.domain.value_objects.knowledge_document import KnowledgeDocument

logger = logging.getLogger(__name__)

_CHUNK_SIZE = 800
_CHUNK_OVERLAP = 100
_SEPARATORS = ["\n\n", "\n", ". ", " ", ""]

_PLACEHOLDER_DOC = LcDocument(
    page_content="База знаний пуста.",
    metadata={"id": "placeholder", "title": "", "tags": [], "source_file": ""},
)


def _to_lc_document(doc: KnowledgeDocument) -> LcDocument:
    return LcDocument(
        page_content=doc.content,
        metadata={
            "id": doc.doc_id,
            "title": doc.title,
            "tags": list(doc.tags),
            "source_file": doc.source_file,
        },
    )


def _compute_signature(knowledge_dir: str) -> str:
    import glob

    files = sorted(glob.glob(str(pathlib.Path(knowledge_dir) / "*.yaml")))
    hasher = hashlib.sha256()
    for fp in files:
        try:
            stat = os.stat(fp)
        except OSError:
            continue
        hasher.update(f"{fp}:{stat.st_mtime_ns}:{stat.st_size}".encode())
    return hasher.hexdigest()


def _build_from_documents(
    documents: list[KnowledgeDocument],
    embeddings: OpenAIEmbeddings,
) -> FAISS:
    lc_docs = [_to_lc_document(d) for d in documents]
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=_CHUNK_SIZE,
        chunk_overlap=_CHUNK_OVERLAP,
        separators=_SEPARATORS,
    )
    chunks = splitter.split_documents(lc_docs) or [_PLACEHOLDER_DOC]
    store = FAISS.from_documents(chunks, embeddings)
    logger.info("Vector store built — %d vectors", store.index.ntotal)
    return store


def build_or_load_vector_store(
    documents: list[KnowledgeDocument],
    knowledge_dir: str,
    cache_dir: str,
    openai_api_key: str,
    embedding_model: str,
) -> FAISS:
    cache_path = pathlib.Path(cache_dir)
    cache_path.mkdir(parents=True, exist_ok=True)
    meta_path = cache_path / "meta.json"

    embeddings = OpenAIEmbeddings(
        model=embedding_model,
        api_key=SecretStr(openai_api_key),
    )
    signature = _compute_signature(knowledge_dir)

    if meta_path.exists():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
            if meta.get("signature") == signature:
                logger.info("Loading vector store from cache: %s", cache_path)
                store = FAISS.load_local(
                    str(cache_path),
                    embeddings,
                    allow_dangerous_deserialization=True,
                )
                logger.info(
                    "Vector store loaded from cache — %d vectors",
                    store.index.ntotal,
                )
                return store
            logger.info("Knowledge changed — rebuilding vector store")
        except Exception as exc:  # noqa: BLE001
            logger.warning("Cache load failed (%s) — rebuilding", exc)

    store = _build_from_documents(documents, embeddings)
    try:
        store.save_local(str(cache_path))
        meta_path.write_text(json.dumps({"signature": signature}), encoding="utf-8")
        logger.info("Vector store cached at %s", cache_path)
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to cache vector store: %s", exc)

    return store
