"""Conversation service: rewrite -> retrieve -> generate -> validate.

Session-scoped history (last MAX_HISTORY_TURNS turns) feeds a follow-up
rewrite so questions like "what about its exceptions?" become standalone
search queries before retrieval. Every answer is passed through the
citation validator before it reaches the caller.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

from .citations import CitedSource, ValidatedAnswer, validate
from .clients import ChatClient
from .generator import REFUSAL_EN, REFUSAL_TR, detect_language, generate_answer
from .retriever import ChunkRetriever
from .verification import verify_answer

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
    language: str = ""
    refusal_reason: str = ""
    verification_status: str = ""
    validation_errors: list[str] = field(default_factory=list)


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

    def new_session(self, history: list[tuple[str, str]] | None = None) -> MevzuatChatService:
        """Share stateless resources while copying only this conversation's turns."""
        session = MevzuatChatService(
            self._client, self._retriever, max_history_turns=self._max_history
        )
        session._history = [
            _Turn(question=q, answer_text=a) for q, a in (history or [])[-self._max_history :]
        ]
        return session

    def ask(self, question: str, *, language: str | None = None) -> ChatAnswer:
        selected_language = language or detect_language(question)
        if selected_language not in ("tr", "en"):
            raise ValueError("language must be 'tr' or 'en'")
        refusal = REFUSAL_TR if selected_language == "tr" else REFUSAL_EN
        standalone_query = self._rewrite_if_followup(question)
        contextual_question = question
        if standalone_query != question:
            contextual_question += (
                f"\nResolved reference query: {standalone_query}\n"
                "The reference query may be imperfect. Preserve the original question's "
                "intent, including requests for exceptions, limits or changes."
            )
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
        accepted: ValidatedAnswer | None = None
        answer_text = refusal
        refusal_reason = "no_context"
        verification_status = "not_required"
        errors: list[str] = []
        feedback = ""
        if retrieved:
            for attempt in range(2):
                draft = generate_answer(
                    self._client,
                    contextual_question,
                    retrieved,
                    language=selected_language,
                    feedback=feedback,
                ).strip()
                if draft in (REFUSAL_EN, REFUSAL_TR):
                    refusal_reason = "model_refusal"
                    verification_status = "not_required"
                    if attempt == 0:
                        feedback = (
                            "Re-check the numbered sources once for a direct answer, including "
                            "equivalent wording for the requested concept. Do not substitute a "
                            "different law, tax or actor. If still unsupported, refuse again"
                        )
                        continue
                    break
                candidate = validate(draft, retrieved)
                if candidate.contract_errors:
                    errors = candidate.contract_errors
                    refusal_reason = "citation_contract"
                else:
                    review = verify_answer(
                        self._client, contextual_question, draft, retrieved, selected_language
                    )
                    errors = review.errors
                    refusal_reason = "grounding"
                    if review.accepted:
                        accepted = replace(
                            candidate,
                            sources=[
                                replace(source, quote=review.evidence[source.marker])
                                for source in candidate.sources
                            ],
                        )
                        answer_text = draft
                        refusal_reason = ""
                        verification_status = "accepted"
                        break
                verification_status = "rejected"
                feedback = ", ".join(errors)
        self._history.append(_Turn(question=question, answer_text=answer_text))
        if len(self._history) > self._max_history:
            self._history = self._history[-self._max_history :]
        return ChatAnswer(
            text=answer_text,
            sources=accepted.sources if accepted else [],
            invalid_markers=accepted.invalid_markers if accepted else [],
            has_markers=accepted.has_markers if accepted else False,
            is_refusal=accepted is None,
            standalone_query=standalone_query,
            retrieved_count=len(retrieved),
            model=self._client.model_name(),
            language=selected_language,
            refusal_reason=refusal_reason,
            verification_status=verification_status,
            validation_errors=errors,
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
