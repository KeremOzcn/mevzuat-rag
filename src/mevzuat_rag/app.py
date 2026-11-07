"""Gradio interface for mevzuat-rag.

UI contract: English labels, a citation source panel bound to the markers
in each answer, example questions in both languages, session reset, and a
visible not-legal-advice disclaimer. The look is deliberately custom — a
default-themed demo undercuts the product story.
"""

from __future__ import annotations

import argparse
import html

import gradio as gr

from .chat.clients import OllamaClient
from .chat.retriever import ChunkRetriever
from .chat.service import ChatAnswer, MevzuatChatService
from .indexing.build import build_index, get_collection

CUSTOM_CSS = """
/* Header band */
#app-header {
    background: linear-gradient(135deg, #0f2440 0%, #1d3a63 100%);
    border-radius: 14px;
    padding: 22px 28px !important;
    margin-bottom: 10px !important;
}
#app-header .title { color: #ffffff; font-size: 1.65em; font-weight: 700; letter-spacing: 0.2px; }
#app-header .title .accent { color: #e8b93c; }
#app-header .tagline { color: #c9d6e8; font-size: 0.95em; margin-top: 4px; }
#app-header .badge {
    display: inline-block; background: rgba(232,185,60,0.16); color: #e8b93c;
    border: 1px solid rgba(232,185,60,0.45); border-radius: 999px;
    padding: 2px 10px; font-size: 0.72em; margin-top: 10px; margin-right: 6px;
}
/* Source cards */
#sources .source-card {
    border: 1px solid #d8dee9; border-left: 4px solid #1d3a63;
    border-radius: 10px; padding: 10px 14px; margin-bottom: 10px;
    background: #fbfcfe;
}
#sources .source-card .marker {
    display: inline-block; background: #1d3a63; color: #fff;
    border-radius: 6px; padding: 1px 8px; font-size: 0.8em; font-weight: 600;
    margin-right: 8px;
}
#sources .source-card .where { font-weight: 600; color: #0f2440; }
#sources .source-card .quote { color: #44506a; font-size: 0.88em; margin-top: 6px; font-style: italic; }
#sources .source-card a { color: #2563ab; font-size: 0.8em; text-decoration: none; }
#sources .notice { color: #6b7688; font-size: 0.85em; }
/* Footer */
#disclaimer { color: #6b7688; font-size: 0.78em; text-align: center; margin-top: 14px; }
"""

EXAMPLE_QUESTIONS = [
    "Aracı hizmet sağlayıcıların kimlik doğrulama yükümlülüğü nedir?",
    "E-ticarette cayma hakkı kaç gün içinde kullanılabilir?",
    "KVKK'ya göre veri sorumlusu hangi durumlarda veri işleyebilir?",
    "What are the obligations of internet service providers regarding traffic data?",
    "Dijital hizmet vergisinin konusu ve kapsamı nedir?",
]

_DISCLAIMER = (
    "Demonstration project — not legal advice. Answers are grounded in the consolidated "
    "current texts of selected statutes from mevzuat.gov.tr and cite the source articles."
)


def render_sources(answer: ChatAnswer) -> str:
    """Render the cited sources as HTML cards for the side panel."""
    if answer.is_refusal:
        return '<div class="notice">The assistant declined: the corpus does not contain an answer.</div>'
    if not answer.sources:
        return '<div class="notice">No citations in the last answer.</div>'
    cards: list[str] = []
    for source in answer.sources:
        label = html.escape(source.article_label or "Preamble")
        title = html.escape(source.law_title)
        quote = html.escape(source.quote) + ("…" if len(source.quote) >= 279 else "")
        url = html.escape(source.url, quote=True)
        cards.append(
            f'<div class="source-card">'
            f'<span class="marker">[{source.marker}]</span>'
            f'<span class="where">{label} — {title}</span>'
            f'<div class="quote">“{quote}”</div>'
            f'<a href="{url}" target="_blank">official text ↗</a>'
            f"</div>"
        )
    return "".join(cards)


def create_app(service: MevzuatChatService, model_name: str) -> gr.Blocks:
    """Assemble the chat interface around a chat service."""

    def respond(message: str, messages: list[dict]) -> tuple[str, list[dict], str]:
        message = message.strip()
        if not message:
            return "", messages, '<div class="notice">No citations yet.</div>'
        answer = service.ask(message)
        messages = messages + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer.text},
        ]
        return "", messages, render_sources(answer)

    def reset() -> tuple[list, str]:
        service.reset()
        return [], '<div class="notice">Conversation reset. No citations yet.</div>'

    with gr.Blocks(title="mevzuat-rag") as demo:
        with gr.Column(elem_id="app-header"):
            gr.HTML(
                '<div class="title">mevzuat<span class="accent">-rag</span></div>'
                '<div class="tagline">Ask questions about Turkish legislation — every answer '
                "carries verifiable article-level citations.</div>"
                f'<div><span class="badge">model: {html.escape(model_name)} (local)</span>'
                '<span class="badge">corpus: 5 statutes, mevzuat.gov.tr</span></div>'
            )

        with gr.Row():
            with gr.Column(scale=3):
                chatbot = gr.Chatbot(
                    height=430,
                    label="Conversation",
                    buttons=["copy"],
                )
                question_box = gr.Textbox(
                    placeholder="Ask about Turkish e-commerce, KVKK, internet law…",
                    label="Your question",
                    autofocus=True,
                )
                with gr.Row():
                    ask_button = gr.Button("Ask", variant="primary")
                    reset_button = gr.Button("New conversation")
                gr.Examples(examples=EXAMPLE_QUESTIONS, inputs=question_box)
            with gr.Column(scale=2):
                sources_panel = gr.HTML(
                    '<div class="notice">No citations yet.</div>', elem_id="sources"
                )

        gr.HTML(f'<div id="disclaimer">{_DISCLAIMER}</div>')

        inputs = [question_box, chatbot]
        outputs = [question_box, chatbot, sources_panel]
        ask_button.click(respond, inputs=inputs, outputs=outputs)
        question_box.submit(respond, inputs=inputs, outputs=outputs)
        reset_button.click(reset, inputs=[], outputs=[chatbot, sources_panel])
    return demo


def build_default_service(data_dir, *, rebuild: bool = False) -> tuple[MevzuatChatService, str]:
    """Wire the default local stack: Ollama client, Chroma retriever, service."""
    chunks_dir = data_dir / "chunks"
    index_dir = data_dir / "index"
    if not chunks_dir.is_dir() or not any(chunks_dir.glob("[0-9]*.jsonl")):
        msg = f"no chunks found in {chunks_dir}; run `python -m mevzuat_rag.ingest all` first"
        raise SystemExit(msg)

    client = OllamaClient()
    collection = get_collection(index_dir, rebuild=rebuild)
    if collection.count() == 0:
        print("index is empty; embedding chunks with", client.embed_model_name(), "…")
        build_index(chunks_dir, index_dir, client, rebuild=False)
    retriever = ChunkRetriever(client, collection)
    return MevzuatChatService(client, retriever), client.model_name()


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="mevzuat-rag", description=__doc__)
    parser.add_argument("--data-dir", default="data")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=7860)
    parser.add_argument("--rebuild-index", action="store_true")
    args = parser.parse_args(argv)

    from pathlib import Path

    service, model_name = build_default_service(Path(args.data_dir), rebuild=args.rebuild_index)
    demo = create_app(service, model_name)
    demo.launch(
        server_name=args.host,
        server_port=args.port,
        theme=gr.themes.Soft(),
        css=CUSTOM_CSS,
    )


if __name__ == "__main__":
    main()
