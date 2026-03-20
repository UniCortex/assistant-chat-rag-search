import logging
from typing import Any

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.infrastructure.rag.graph_state import RagState
from app.infrastructure.rag.prompts import NO_ANSWER_MSG, SYSTEM_PROMPT

logger = logging.getLogger(__name__)


def make_retrieve_node(retriever: Any) -> Any:
    async def retrieve_context(state: RagState) -> dict[str, Any]:
        docs = await retriever.ainvoke(state.question)
        context = "\n\n---\n\n".join(d.page_content for d in docs) if docs else ""
        logger.debug("Retrieved %d docs for question=%.60r", len(docs), state.question)
        return {"retrieved_context": context}

    return retrieve_context


def make_generate_node(llm: ChatOpenAI) -> Any:
    async def generate_answer(state: RagState) -> dict[str, Any]:
        system_content = SYSTEM_PROMPT.format(
            no_answer=NO_ANSWER_MSG,
            context=state.retrieved_context.strip() or "(контекст отсутствует)",
        )
        response = await llm.ainvoke(
            [
                SystemMessage(content=system_content),
                *list(state.messages),
                HumanMessage(content=state.question),
            ]
        )
        answer: str = response.content if isinstance(response.content, str) else str(response.content)
        return {
            "answer": answer,
            "messages": [
                HumanMessage(content=state.question),
                AIMessage(content=answer),
            ],
        }

    return generate_answer


async def finalize(state: RagState) -> dict[str, Any]:  # noqa: ARG001
    return {}
