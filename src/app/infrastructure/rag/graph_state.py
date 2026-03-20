from collections.abc import Sequence
from dataclasses import dataclass, field
from typing import Annotated

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


@dataclass
class RagState:
    question: str = ""
    retrieved_context: str = ""
    answer: str = ""
    messages: Annotated[Sequence[BaseMessage], add_messages] = field(default_factory=list)
