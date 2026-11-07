"""Citation-enforced answer generation (ADR-0003).

The system prompt is the enforcement mechanism: the model may only state
what the numbered context articles support, must mark each claim with its
marker, and must fall back to a canonical refusal when the context does
not contain the answer. The refusal strings are constants so the service
and the evaluation harness can detect refusals mechanically.
"""

from __future__ import annotations

from .clients import ChatClient
from .retriever import RetrievedChunk

REFUSAL_EN = "The corpus does not contain enough information to answer this question."
REFUSAL_TR = "Mevcut mevzuat derlemi bu soruyu yanıtlamak için yeterli bilgi içermiyor."

SYSTEM_PROMPT = f"""You are mevzuat-rag, an assistant for questions about Turkish legislation.

Strict rules:
1. Answer ONLY from the numbered law articles given in the context. Never use outside knowledge.
2. Immediately after each claim taken from an article, mark it with that article's marker, like [1] or [2]. Only use markers for articles you actually relied on, and only in this bracket form.
3. If the provided articles do not contain the answer, output exactly one of these lines and nothing else:
   - For an English question: "{REFUSAL_EN}"
   - For a Turkish question: "{REFUSAL_TR}"
4. Answer in the language of the question: a Turkish question gets a Turkish answer, an English question gets an English answer. When quoting the law, quote the original Turkish text.
5. Identify articles precisely, using the law number and MADDE label exactly as given in the context header (e.g. the article under marker [1] whose header says "6563 sayılı Kanun — MADDE 6" must be referred to as "6563 sayılı Kanun, MADDE 6"). Never invent or renumber articles; temporary and additional articles keep their labels (GEÇİCİ MADDE, EK MADDE).
6. Be concise: answer the question directly, then stop. Do not invent articles, numbers, dates, or amounts."""


def build_user_prompt(question: str, retrieved: list[RetrievedChunk]) -> str:
    """Render the numbered context articles plus the question."""
    articles: list[str] = []
    for index, chunk in enumerate(retrieved, start=1):
        label = chunk.article_label or "Preamble"
        articles.append(f"[{index}] {chunk.law_title} — {label}\n{chunk.text}")
    context = "\n\n".join(articles)
    return f"Context articles:\n\n{context}\n\nQuestion: {question}"


def generate_answer(
    client: ChatClient,
    question: str,
    retrieved: list[RetrievedChunk],
) -> str:
    """Produce the raw answer text under the citation contract."""
    return client.chat(SYSTEM_PROMPT, build_user_prompt(question, retrieved))
