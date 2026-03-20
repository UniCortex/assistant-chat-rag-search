import logging
from collections.abc import AsyncGenerator
from typing import Any

from langchain_community.vectorstores import FAISS
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, StateGraph
from pydantic import SecretStr

from app.application.common.ports.rag_pipeline import RagPipeline
from app.domain.value_objects.ids_and_text import QuestionText, SessionId
from app.infrastructure.rag.graph_state import RagState
from app.infrastructure.rag.nodes import (
    finalize,
    make_generate_node,
    make_retrieve_node,
)
from app.infrastructure.rag.prompts import NO_ANSWER_MSG

logger = logging.getLogger(__name__)


def _compile_graph(retriever: Any, llm: ChatOpenAI, checkpointer: MemorySaver) -> Any:
    g: StateGraph[RagState] = StateGraph(RagState)
    g.add_node("retrieve_context", make_retrieve_node(retriever))
    g.add_node("generate_answer", make_generate_node(llm))
    g.add_node("finalize", finalize)
    g.set_entry_point("retrieve_context")
    g.add_edge("retrieve_context", "generate_answer")
    g.add_edge("generate_answer", "finalize")
    g.add_edge("finalize", END)
    compiled = g.compile(checkpointer=checkpointer)
    logger.info("LangGraph compiled successfully")
    return compiled


class LangGraphRagPipeline(RagPipeline):
    def __init__(
        self,
        vector_store: FAISS,
        openai_api_key: str,
        model: str,
        top_k: int = 5,
    ) -> None:
        retriever = vector_store.as_retriever(search_kwargs={"k": top_k})
        llm = ChatOpenAI(
            model=model,
            api_key=SecretStr(openai_api_key),
            streaming=True,
            temperature=0.0,
        )
        self._graph = _compile_graph(
            retriever=retriever,
            llm=llm,
            checkpointer=MemorySaver(),
        )
        self._llm_no_stream = ChatOpenAI(
            model=model,
            api_key=SecretStr(openai_api_key),
            streaming=False,
            temperature=0.0,
        )
        self._retriever = retriever

    async def stream_tokens(
        self,
        session_id: SessionId,
        question: QuestionText,
    ) -> AsyncGenerator[str]:
        config: dict[str, Any] = {"configurable": {"thread_id": str(session_id)}}
        initial_state = RagState(question=str(question))

        yielded_any = False

        async for event in self._graph.astream_events(initial_state, config=config, version="v2"):
            if event.get("event") == "on_chat_model_stream":
                chunk = event.get("data", {}).get("chunk")
                if chunk and hasattr(chunk, "content") and chunk.content:
                    token: str = chunk.content
                    yielded_any = True
                    yield token

        if not yielded_any:
            logger.warning(
                "Stream produced no tokens for session=%s — falling back to invoke",
                session_id,
            )
            result = await self._graph.ainvoke(initial_state, config=config)
            answer: str = result.get("answer") or NO_ANSWER_MSG
            yield answer
