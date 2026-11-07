"""Conversation service: rewrite -> retrieve -> generate -> validate.

Session-scoped history (last MAX_HISTORY_TURNS turns) feeds a follow-up
rewrite so questions like "what about its exceptions?" become standalone
search queries before retrieval. Every answer is passed through the
citation validator before it reaches the caller.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from .citations import CitedSource, ValidatedAnswer, validate
from .clients import ChatClient
from .generator import REFUSAL_EN, REFUSAL_TR, generate_answer
from .retriever import ChunkRetriever

MAX_HISTORY_TURNS = 6

_REWRITE_SYSTEM = (
    "You rewrite follow-up questions as standalone search queries for a legal "
    'document database. Resolve pronouns and references ("it", "that article", '
    '"the exceptions") using the conversation. Output only the rewritten query, '
    "with no commentary, quotes, or markers."
)


@dataclass(frozen=True)
class ChatAnswer:
    """What the UI and (later) the eval harness consume."""

    text: str
    sources: list[CitedSource] = field(default_factory=list)
    invalid_markers: list[int] = field(default_factory=list)
    has_markers: bool = False
    is_refusal: bool = False
    standalone_query: str = ""
    retrieved_count: int = 0
    model: str = ""


@dataclass
class _Turn:
    question: str
    answer_text: str


class MevzuatChatService:
    def __init__(
        self,
        client: ChatClient,
        retriever: ChunkRetriever,
        *,
        max_history_turns: int = MAX_HISTORY_TURNS,
    ) -> None:
        self._client = client
        self._retriever = retriever
        self._max_history = max_history_turns
        self._history: list[_Turn] = []

    def reset(self) -> None:
        """Start a fresh conversation."""
        self._history = []

    def ask(self, question: str) -> ChatAnswer:
        standalone_query = self._rewrite_if_followup(question)
        retrieved = self._retriever.retrieve(standalone_query)
        if standalone_query != question:
            # A rewritten query can drift away from the user's wording and
            # miss the article their follow-up was about. Union in a few
            # chunks retrieved for the raw question as well (multi-query
            # retrieval); dedupe, keeping the standalone ranking first.
            extras = [
                chunk
                for chunk in self._retriever.retrieve(question, top_k=3)
                if chunk.id not in {r.id for r in retrieved}
            ]
            retrieved = retrieved + extras
        answer_text = generate_answer(self._client, question, retrieved)
        validated: ValidatedAnswer = validate(answer_text, retrieved)
        self._history.append(_Turn(question=question, answer_text=answer_text))
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]
        return ChatAnswer(
            text=validated.text,
            sources=validated.sources,
            invalid_markers=validated.invalid_markers,
            has_markers=validated.has_markers,
            is_refusal=answer_text.strip() in (REFUSAL_EN, REFUSAL_TR),
            standalone_query=standalone_query,
            retrieved_count=len(retrieved),
            model=self._client.model_name(),
        )

    def _rewrite_if_followup(self, question: str) -> str:
        if not self._history:
            return question
        transcript = "\n".join(
            f"User: {turn.question}\nAssistant: {turn.answer_text[:400]}" for turn in self._history
        )
        prompt = (
            f"Conversation so far:\n{transcript}\n\n"
            f"Follow-up question: {question}\n\nStandalone search query:"
        )
        rewritten = self._client.chat(_REWRITE_SYSTEM, prompt)
        rewritten = rewritten.strip().strip('"')
        return rewritten or question
