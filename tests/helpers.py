"""Shared test doubles for the chat pipeline tests."""

from mevzuat_rag.chat.retriever import RetrievedChunk


def _label_from_id(chunk_id: str) -> str | None:
    slug = chunk_id.split(":")[1]
    if slug == "preamble":
        return None
    words = slug.split("-")
    if words[0] in ("gecici", "ek"):
        return f"{words[0].upper()} MADDE {words[-1]}"
    return f"MADDE {words[-1]}"


def make_chunk(
    chunk_id: str = "6563:madde-5:1",
    text: str = "",
    article_label: str | None = None,
    law_title: str = "6563 sayılı Elektronik Ticaretin Düzenlenmesi Hakkında Kanun",
    source_url: str = "https://www.mevzuat.gov.tr/mevzuat?MevzuatNo=6563&MevzuatTur=1&MevzuatTertip=5",
    distance: float = 0.2,
) -> RetrievedChunk:
    if not text:
        text = f"{_label_from_id(chunk_id) or 'Preamble'} – örnek hüküm metni."
    return RetrievedChunk(
        id=chunk_id,
        mevzuat_no=chunk_id.split(":")[0],
        law_title=law_title,
        article_label=article_label if article_label is not None else _label_from_id(chunk_id),
        article_number=None,
        source_url=source_url,
        text=text,
        distance=distance,
    )


class FakeChatClient:
    """Returns scripted replies in order, then falls back to `default`.

    Records every call so tests can assert on call counts and prompts.
    """

    def __init__(self, replies: list[str], default: str = "Default reply.") -> None:
        self.replies = list(replies)
        self.default = default
        self.calls: list[tuple[str, str]] = []

    def chat(self, system: str, user: str) -> str:
        self.calls.append((system, user))
        if self.replies:
            return self.replies.pop(0)
        return self.default

    def model_name(self) -> str:
        return "fake-chat"


class FakeEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        return [[float(len(text)), 1.0] for text in texts]

    def model_name(self) -> str:
        return "fake-embed"

    def embed_model_name(self) -> str:
        return "fake-embed"


class FakeRetriever:
    """Returns scripted chunks per query (or the default list) and records queries."""

    def __init__(
        self, chunks: list[RetrievedChunk], per_query: dict[str, list[RetrievedChunk]] | None = None
    ) -> None:
        self.chunks = chunks
        self.per_query = per_query or {}
        self.queries: list[str] = []

    def retrieve(self, query: str, *, top_k=None, law_filter=None) -> list[RetrievedChunk]:
        self.queries.append(query)
        return list(self.per_query.get(query, self.chunks))


def chroma_response(chunks: list[RetrievedChunk]) -> dict:
    """Wrap chunks in the shape chromadb's query() returns."""
    return {
        "ids": [[chunk.id for chunk in chunks]],
        "documents": [[chunk.text for chunk in chunks]],
        "metadatas": [
            [
                {
                    "mevzuat_no": chunk.mevzuat_no,
                    "law_title": chunk.law_title,
                    "article_label": chunk.article_label,
                    "article_number": chunk.article_number,
                    "source_url": chunk.source_url,
                }
                for chunk in chunks
            ]
        ],
        "distances": [[chunk.distance for chunk in chunks]],
    }
