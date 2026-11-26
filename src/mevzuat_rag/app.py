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

from .chat.clients import OllamaClient, ProviderError
from .chat.retriever import ChunkRetriever
from .chat.service import ChatAnswer, MevzuatChatService
from .indexing.build import build_index, get_collection

CUSTOM_CSS = """
/* Both theme palettes are light; native controls also ignore the OS color scheme. */
:root, body, .gradio-container { color-scheme: light !important; background: #f5f6f2 !important; }
.gradio-container {
    width: 100% !important; max-width: 1320px !important; margin: 0 auto !important;
    padding: 0 40px 20px !important; color: #253b33;
    -webkit-font-smoothing: antialiased;
}
.gradio-container .main { padding: 0 !important; max-width: none !important; }
.gradio-container .html-container { padding: 0 !important; }
.gradio-container .main, .gradio-container .wrap { gap: 0; }
#app-header, #workspace-intro, #workspace, #disclaimer { margin: 0 !important; }
#app-header { padding: 25px 0 21px; border-bottom: 1px solid #dce1d8; }
.brand-bar, .brand, .header-badges, .panel-title, .source-card-heading,
.source-summary, .source-footer, .workspace-meta { display: flex; align-items: center; }
.brand-bar { justify-content: space-between; gap: 20px; }
.brand { gap: 12px; }
.brand-icon {
    display: grid; place-items: center; width: 40px; height: 42px;
    border-radius: 11px; background: #183f35; color: #f7f5e9;
}
.brand-icon svg { width: 25px; height: 25px; }
.wordmark { font: 29px/1.1 Georgia, 'Times New Roman', serif; letter-spacing: -1px; color: #183f35; }
.wordmark span { color: #788a7c; }
.brand-caption { margin-top: 5px; color: #667369; font-size: 10px; letter-spacing: 1.6px; text-transform: uppercase; }
.header-badges { gap: 9px; flex-wrap: wrap; justify-content: flex-end; }
.header-badge {
    display: inline-flex; align-items: center; gap: 7px; border: 1px solid #d9dfd5;
    border-radius: 6px; padding: 7px 10px; background: #fafbf8;
    color: #536459; font-size: 11px; line-height: 1.4;
}
.header-badge strong { color: #283f34; font-weight: 600; }
.status-dot { width: 6px; height: 6px; border-radius: 50%; background: #557b5d; flex-shrink: 0; }
#workspace-intro { padding: 25px 0 23px; }
.intro-row { display: flex; align-items: flex-end; justify-content: space-between; gap: 18px; }
.eyebrow { color: #66795f; font-size: 10px; font-weight: 600; letter-spacing: 1.8px; text-transform: uppercase; }
#workspace-intro h1 { margin: 7px 0 7px; color: #213e31; font: 35px/1.15 Georgia, 'Times New Roman', serif; letter-spacing: -1px; }
#workspace-intro p { margin: 0; color: #6b756b; font-size: 13px; line-height: 1.6; }
.workspace-meta { gap: 8px; color: #6c766c; font-size: 11px; padding-bottom: 3px; white-space: nowrap; }
.workspace-meta span { color: #a88b5b; font-size: 18px; }
#workspace { gap: 20px; align-items: stretch; }
#conversation-panel, #source-panel {
    gap: 0; min-width: 0; border: 1px solid #dce2d7; border-radius: 14px;
    overflow: hidden; background: #fff; box-shadow: 0 4px 20px #213e3105;
}
#conversation-heading { gap: 12px; flex-wrap: nowrap; align-items: center; padding: 17px 20px; border-bottom: 1px solid #e9ede5; }
.panel-title { gap: 10px; }
.panel-title h2 { margin: 0; color: #293f33; font-size: 14px; font-weight: 600; line-height: 1.5; }
.panel-symbol { color: #9a8256; font: 23px/1 Georgia, 'Times New Roman', serif; }
.language-tag { color: #758273; font-size: 9px; letter-spacing: 0.8px; border: 1px solid #e3e8dd; border-radius: 4px; padding: 3px 6px; }
#reset-button {
    min-height: 31px; padding: 6px 11px; border: 1px solid #dce2d7; border-radius: 6px;
    background: #fff; color: #667361; font-size: 11px; font-weight: 500; box-shadow: none;
}
#reset-button:hover { background: #f2f5ed; border-color: #acbda4; color: #234b35; }
#conversation { border: 0; border-radius: 0; padding: 0; background: #fff; }
#conversation .bubble-wrap { padding: 18px 22px; background: #fff; }
#conversation .message { font-size: 13px; line-height: 1.8; }
#conversation .message.user { background: #eef3e9; border: 1px solid #e2e9db; border-radius: 12px 12px 3px 12px; }
#conversation .message.bot { background: #fff; border: 0; color: #344439; }
#conversation .message p { line-height: 1.8; }
#conversation .message li { margin: 5px 0; }
#conversation .message strong { color: #214331; }
.chat-welcome { max-width: 380px; margin: auto; padding: 24px 12px; text-align: center; }
.welcome-symbol { display: inline-grid; place-items: center; width: 46px; height: 46px; border: 1px solid #dce5d4; border-radius: 12px; background: #f4f7ef; color: #66805a; font: 27px/1 Georgia, serif; }
.chat-welcome h3 { margin: 17px 0 10px; color: #2c4636; font: 26px/1.2 Georgia, serif; letter-spacing: -0.5px; }
.chat-welcome p { margin: 0; color: #74806e; font-size: 13px; line-height: 1.8; }
.welcome-caption { display: block; margin-top: 18px; color: #6a775f; font-size: 10px; letter-spacing: 1px; text-transform: uppercase; }
#composer { width: calc(100% - 40px); margin: 0 20px; padding: 12px; gap: 10px; flex-wrap: nowrap; align-items: center; background: #fafbf8; border: 1px solid #dce3d5; border-radius: 10px; }
#question { min-width: 0; border: 0; padding: 0; background: transparent; box-shadow: none; }
#question textarea { min-height: 36px !important; padding: 7px 4px; border: 0; background: transparent; color: #293f33; font-size: 13px; box-shadow: none; }
#question textarea::placeholder { color: #6a775f; }
#composer:focus-within { border-color: #708b64; box-shadow: 0 0 0 3px #e9efdf; }
#ask-button { min-height: 38px; padding: 9px 20px; border: 1px solid #1d4837; border-radius: 7px; background: #214d3b; color: #fff; font-size: 12px; font-weight: 600; box-shadow: 0 2px 3px #213e3110; }
#ask-button:hover { background: #153b2a; border-color: #153b2a; box-shadow: 0 3px 9px #213e3120; }
#composer-hint { padding: 8px 23px 0; color: #68765e; font-size: 10px; }
#example-questions { padding: 15px 20px 20px; }
#example-questions .label { margin-bottom: 9px; color: #6e7b65; font-size: 10px; font-weight: 500; }
#example-questions > .gallery { gap: 6px; }
#example-questions .gallery-item { min-height: 0; border: 1px solid #e0e6d9; border-radius: 6px; padding: 6px 9px; background: #fff; color: #5c6d52; font-size: 11px; line-height: 1.4; box-shadow: none; transition: background 150ms, border-color 150ms; }
#example-questions .gallery-item:hover { background: #eef4e7; border-color: #a9b99c; color: #274b33; }
#example-questions .gallery-item > div { padding: 0; font-size: inherit; line-height: inherit; color: inherit; }
#source-panel { background: #f0f3ec; }
#source-panel > .block { flex-grow: 0; }
#source-panel > :last-child { margin-top: auto; }
.sources-heading { display: flex; justify-content: space-between; align-items: center; gap: 8px; padding: 21px 20px; border-bottom: 1px solid #dde5d5; background: #fafbf8; }
.sources-heading .eyebrow { font-size: 8px; letter-spacing: 1px; border: 1px solid #d8e1ce; border-radius: 4px; padding: 4px 6px; white-space: nowrap; }
#sources { height: 508px; flex-shrink: 0; overflow-y: auto !important; overflow-x: hidden !important; padding: 18px; scrollbar-width: thin; scrollbar-color: #c4ceba transparent; }
.source-summary { justify-content: space-between; gap: 8px; margin: 1px 0 13px; color: #5f7051; font-size: 9px; font-weight: 600; letter-spacing: 1px; }
.source-card { margin-bottom: 13px; padding: 17px; border: 1px solid #dce4d3; border-radius: 10px; background: #fff; box-shadow: 0 2px 3px #233d2510; transition: border-color 150ms, box-shadow 150ms; }
.source-card:hover { border-color: #a7b899; box-shadow: 0 3px 10px #233d2512; }
.source-card-heading { align-items: flex-start; gap: 11px; }
.source-card .marker { display: grid; place-items: center; flex: 0 0 32px; height: 32px; border: 1px solid #d6e2ca; border-radius: 7px; background: #edf4e5; color: #36592c; font: 600 13px/1 ui-monospace, monospace; }
.source-card .article-label { display: block; margin: 1px 0 4px; color: #46633b; font-size: 10px; font-weight: 600; letter-spacing: 0.7px; text-transform: uppercase; }
.source-card .law-title { margin: 0; color: #35432f; font-size: 12px; font-weight: 600; line-height: 1.6; overflow-wrap: anywhere; }
.source-card .quote { margin: 14px 0; padding: 0 0 0 12px; border: 0; border-left: 2px solid #d9e2cd; color: #68745c; font: italic 14px/1.75 Georgia, 'Times New Roman', serif; overflow-wrap: anywhere; }
.source-card a { display: inline-flex; align-items: center; gap: 7px; color: #46633b; font-size: 10px; font-weight: 600; text-decoration: none; }
.source-card a:hover { color: #173e26; text-decoration: underline; text-underline-offset: 3px; }
.source-card a span { color: #8a9d7c; font-size: 14px; }
.source-footer { justify-content: space-between; gap: 10px; margin-top: auto; padding: 14px 20px; border-top: 1px solid #dce4d2; color: #5f7051; font-size: 10px; }
.source-footer a { color: #526644; text-decoration: none; }
.source-footer a:hover { text-decoration: underline; }
.source-empty { display: flex; flex-direction: column; align-items: center; justify-content: center; min-height: 464px; padding: 22px; text-align: center; }
.evidence-icon { position: relative; display: grid; place-items: center; width: 63px; height: 74px; margin-bottom: 22px; border: 1px solid #cfdac3; border-radius: 7px; background: #fafcf7; color: #789361; font: 28px/1 Georgia, serif; box-shadow: 5px 5px 0 #e4eadc; }
.evidence-icon::after { content: ''; position: absolute; bottom: 13px; width: 26px; height: 1px; background: #cfdac3; box-shadow: 0 5px 0 #cfdac3; }
.source-empty h3 { margin: 0 0 11px; color: #3a5332; font: 25px/1.25 Georgia, serif; letter-spacing: -0.4px; }
.source-empty p { max-width: 250px; margin: 0; color: #657456; font-size: 12px; line-height: 1.8; }
.evidence-path { margin-top: 25px; color: #657456; font-size: 10px; letter-spacing: 0.2px; }
.evidence-path span { padding: 0 7px; color: #9da992; }
#disclaimer { display: flex; justify-content: space-between; align-items: flex-start; gap: 24px; padding: 18px 2px 0; color: #64715b; font-size: 10px; line-height: 1.8; }
#disclaimer p { margin: 0; max-width: 880px; }
.footer-note { flex-shrink: 0; color: #64715b; font: italic 13px/1.8 Georgia, serif; }
#ask-button, #reset-button, .source-card a, .source-footer a { transition: background 150ms, border-color 150ms, box-shadow 150ms; }
.gradio-container :is(button, a):focus-visible { outline: 2px solid #6d8b56; outline-offset: 3px; }
@media (max-width: 1000px) {
    .gradio-container { padding: 0 24px 20px !important; }
    .workspace-meta, .brand-caption { display: none; }
    #workspace { gap: 14px; }
    #conversation-heading, .sources-heading { padding-left: 15px; padding-right: 15px; }
    .sources-heading .eyebrow { display: none; }
    #sources { padding: 14px; }
    #disclaimer .footer-note { display: none; }
}
@media (max-width: 760px) {
    .gradio-container { padding: 0 16px 20px !important; }
    #app-header { padding: 20px 0 16px; }
    .brand-bar { align-items: flex-start; flex-direction: column; gap: 15px; }
    .header-badges { justify-content: flex-start; gap: 6px; }
    .header-badge { font-size: 10px; padding: 5px 8px; }
    #workspace-intro { padding: 23px 0; }
    #workspace-intro h1 { font-size: 30px; }
    #workspace { flex-direction: column; }
    #conversation-panel, #source-panel { width: 100%; min-width: 0 !important; }
    #conversation-heading { gap: 6px; }
    .language-tag { display: none; }
    #reset-button { min-width: 122px !important; padding: 6px 8px; }
    #conversation { height: 320px !important; }
    #composer { width: calc(100% - 28px); margin: 0 14px; padding: 8px; }
    #question textarea { font-size: 12px; }
    #ask-button { padding: 8px 14px; min-width: 65px !important; }
    #example-questions { padding: 15px 14px 18px; }
    #sources { height: auto; max-height: 490px; }
    .source-empty { min-height: 300px; }
}
@media (prefers-reduced-motion: reduce) {
    .gradio-container *, .gradio-container *::after { transition: none !important; transform: none !important; }
}
"""


def _light_theme() -> gr.themes.Base:
    """Use the same light palette even when Gradio detects a dark OS theme."""
    theme = gr.themes.Base(
        primary_hue="emerald",
        secondary_hue="stone",
        neutral_hue="stone",
    ).set(
        body_background_fill="#f5f6f2",
        body_text_color="#253b33",
        body_text_color_subdued="#6b756b",
        background_fill_primary="#ffffff",
        background_fill_secondary="#f0f3ec",
        block_background_fill="#ffffff",
        block_border_color="#dce2d7",
        block_shadow="none",
        input_background_fill="#fafbf8",
        input_border_color="#dce3d5",
        input_text_size="13px",
        button_primary_background_fill="#214d3b",
        button_primary_background_fill_hover="#153b2a",
        button_primary_border_color="#214d3b",
        button_primary_text_color="#ffffff",
        button_secondary_background_fill="#ffffff",
        button_secondary_background_fill_hover="#eef4e7",
        button_secondary_border_color="#dce2d7",
        button_secondary_text_color="#526644",
        border_color_primary="#dce2d7",
        color_accent_soft="#edf4e5",
        link_text_color="#46633b",
        chatbot_text_size="13px",
        layout_gap="0px",
    )
    tokens = theme.to_dict()["theme"]
    return theme.set(
        background_fill_primary=tokens["background_fill_primary"],
        background_fill_secondary=tokens["background_fill_secondary"],
        **{
            key: tokens[key.removesuffix("_dark")]
            for key in tokens
            if key.endswith("_dark") and key.removesuffix("_dark") in tokens
        },
    )


APP_THEME = _light_theme()

_EMPTY_SOURCES = (
    '<div class="source-empty">'
    '<div class="evidence-icon" aria-hidden="true">§</div>'
    "<h3>The evidence behind<br>every answer.</h3>"
    "<p>Ask a question to explore the cited articles, quoted passages, and official texts.</p>"
    '<div class="evidence-path">Answer<span>→</span>Article<span>→</span>Official text</div>'
    "</div>"
)

EXAMPLE_QUESTIONS = [
    "Aracı hizmet sağlayıcıların kimlik doğrulama yükümlülüğü nedir?",
    "E-ticarette cayma hakkı kaç gün içinde kullanılabilir?",
    "KVKK'ya göre veri sorumlusu hangi durumlarda veri işleyebilir?",
    "What are the obligations of internet service providers regarding traffic data?",
    "Dijital hizmet vergisinin konusu ve kapsamı nedir?",
]

_DISCLAIMER = (
    "Demonstration project — not legal advice. Answers cite a downloaded snapshot of "
    "selected statutes from mevzuat.gov.tr. Amendments are not monitored automatically."
)


def render_sources(answer: ChatAnswer) -> str:
    """Render the cited sources as HTML cards for the side panel."""
    if answer.is_refusal:
        if answer.refusal_reason in {"citation_contract", "grounding"}:
            return (
                '<div class="source-empty"><div class="evidence-icon" aria-hidden="true">§</div>'
                "<h3>Answer withheld.</h3>"
                "<p>Source verification did not pass for the generated response. "
                "Try a more specific question or inspect the official text.</p></div>"
            )
        return (
            '<div class="source-empty"><div class="evidence-icon" aria-hidden="true">§</div>'
            "<h3>No supporting articles.</h3>"
            "<p>The assistant declined: the corpus does not contain an answer. "
            "Try a question about one of the five selected statutes.</p></div>"
        )
    if not answer.sources:
        return (
            '<div class="source-empty"><div class="evidence-icon" aria-hidden="true">§</div>'
            "<h3>No citations to display.</h3>"
            "<p>No citations in the last answer. Consult the official text before "
            "relying on this response.</p></div>"
        )
    cards: list[str] = []
    for source in answer.sources:
        label = html.escape(source.article_label or "Preamble")
        title = html.escape(source.law_title)
        quote = html.escape(source.quote) + ("…" if len(source.quote) >= 279 else "")
        url = html.escape(source.url, quote=True)
        cards.append(
            '<article class="source-card">'
            '<div class="source-card-heading">'
            f'<span class="marker">[{source.marker}]</span>'
            f'<div><span class="article-label">{label}</span>'
            f'<h3 class="law-title">{title}</h3></div></div>'
            f'<blockquote class="quote">“{quote}”</blockquote>'
            f'<a href="{url}" target="_blank" rel="noopener noreferrer">'
            'Official text <span aria-hidden="true">↗</span></a>'
            "</article>"
        )
    count = len(answer.sources)
    return (
        '<div class="source-summary">'
        f"<span>{count} CITED {'ARTICLE' if count == 1 else 'ARTICLES'}</span>"
        "<span>LAST ANSWER</span></div>" + "".join(cards)
    )


def _conversation_turns(messages: list[dict]) -> list[tuple[str, str]]:
    """Recover complete text turns from Gradio's browser-owned transcript."""
    turns: list[tuple[str, str]] = []
    question: str | None = None
    for message in messages:
        content = message.get("content", "")
        if isinstance(content, list):
            content = "\n".join(
                block["text"]
                for block in content
                if isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            )
        if not isinstance(content, str):
            continue
        if message.get("role") == "user":
            question = content
        elif message.get("role") == "assistant" and question is not None:
            turns.append((question, content))
            question = None
    return turns


def create_app(service: MevzuatChatService, model_name: str) -> gr.Blocks:
    """Assemble the chat interface around a chat service."""

    def respond(message: str, messages: list[dict]) -> tuple[str, list[dict], str | dict]:
        message = message.strip()
        if not message:
            return "", messages, gr.skip()
        session = service.new_session(history=_conversation_turns(messages))
        try:
            answer = session.ask(message)
        except ProviderError:
            raise gr.Error(
                "The local model service could not complete this request. Check that Ollama "
                "is running and the configured models are installed, then try again."
            ) from None
        messages = messages + [
            {"role": "user", "content": message},
            {"role": "assistant", "content": answer.text},
        ]
        return "", messages, render_sources(answer)

    def reset() -> tuple[list, str]:
        return [], _EMPTY_SOURCES

    with gr.Blocks(title="Mevzuat · Legal research", fill_width=True) as demo:
        gr.HTML(
            '<header class="brand-bar" lang="en"><div class="brand">'
            '<div class="brand-icon" aria-hidden="true">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3" '
            'stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M3 5c3-1 6 0 9 2 3-2 6-3 9-2v14c-3-1-6 0-9 2-3-2-6-3-9-2Z"/>'
            '<path d="M12 7v14M6 9l3 1M6 13l3 1M15 10l3-1M15 14l3-1"/></svg></div>'
            '<div><div class="wordmark">mevzuat<span>.rag</span></div>'
            '<div class="brand-caption">Turkish legislation, in context</div></div></div>'
            '<div class="header-badges">'
            '<span class="header-badge"><span class="status-dot" aria-hidden="true"></span>'
            f"Local model <strong>{html.escape(model_name)}</strong></span>"
            '<span class="header-badge">Official corpus <strong>5 statutes</strong></span>'
            "</div></header>",
            elem_id="app-header",
            apply_default_css=False,
        )
        gr.HTML(
            '<div class="intro-row" lang="en"><div><div class="eyebrow">The legal research workspace</div>'
            "<h1>Clarity, grounded in law.</h1>"
            "<p>Explore Turkish legislation. Follow the citations. Read the source.</p></div>"
            '<div class="workspace-meta"><span aria-hidden="true">§</span>'
            "Article-level citations</div></div>",
            elem_id="workspace-intro",
            apply_default_css=False,
        )

        with gr.Row(elem_id="workspace", equal_height=True):
            with gr.Column(scale=7, min_width=400, elem_id="conversation-panel"):
                with gr.Row(elem_id="conversation-heading"):
                    gr.HTML(
                        '<div class="panel-title"><h2>Conversation</h2>'
                        '<span class="language-tag">TR / EN</span></div>',
                        apply_default_css=False,
                    )
                    reset_button = gr.Button(
                        "New conversation",
                        size="sm",
                        scale=0,
                        min_width=138,
                        elem_id="reset-button",
                    )
                chatbot = gr.Chatbot(
                    height=380,
                    label="Conversation",
                    show_label=False,
                    buttons=["copy"],
                    elem_id="conversation",
                    layout="bubble",
                    placeholder=(
                        '<div class="chat-welcome" lang="en">'
                        '<span class="welcome-symbol" aria-hidden="true">§</span>'
                        "<h3>A clearer starting point.</h3>"
                        "<p>Ask a question about Turkish legislation.<br>"
                        "Find the articles behind the answer.</p>"
                        '<span class="welcome-caption">Your question. The law. Connected.</span>'
                        "</div>"
                    ),
                )
                with gr.Row(elem_id="composer"):
                    question_box = gr.Textbox(
                        placeholder="Ask a question about Turkish legislation…",
                        label="Your question",
                        show_label=False,
                        container=False,
                        lines=1,
                        max_lines=4,
                        autofocus=True,
                        elem_id="question",
                    )
                    ask_button = gr.Button(
                        "Ask", variant="primary", scale=0, min_width=78, elem_id="ask-button"
                    )
                gr.HTML(
                    "Ask in Turkish or English · Press Enter to send",
                    elem_id="composer-hint",
                    apply_default_css=False,
                )
                gr.Examples(
                    examples=EXAMPLE_QUESTIONS,
                    inputs=question_box,
                    label="Try a question",
                    example_labels=[
                        "E-commerce obligations",
                        "Corpus boundary · withdrawal",
                        "Personal data",
                        "Internet traffic data",
                        "Digital services tax",
                    ],
                    elem_id="example-questions",
                )
            with gr.Column(scale=4, min_width=300, elem_id="source-panel"):
                gr.HTML(
                    '<div class="sources-heading" lang="en"><div class="panel-title">'
                    '<span class="panel-symbol" aria-hidden="true">§</span>'
                    "<h2>Sources &amp; citations</h2></div>"
                    '<span class="eyebrow">Official corpus</span></div>',
                    apply_default_css=False,
                )
                sources_panel = gr.HTML(_EMPTY_SOURCES, elem_id="sources", apply_default_css=False)
                gr.HTML(
                    '<div class="source-footer"><span>Primary sources. Open for inspection.</span>'
                    '<a href="https://www.mevzuat.gov.tr/" target="_blank" '
                    'rel="noopener noreferrer">mevzuat.gov.tr ↗</a></div>',
                    apply_default_css=False,
                )

        gr.HTML(
            f'<div id="disclaimer"><p>{_DISCLAIMER}</p>'
            '<span class="footer-note">Built for a closer reading.</span></div>',
            apply_default_css=False,
        )

        ask_event = ask_button.click(
            respond,
            inputs=[question_box, chatbot],
            outputs=[question_box, chatbot, sources_panel],
        )
        submit_event = question_box.submit(
            respond,
            inputs=[question_box, chatbot],
            outputs=[question_box, chatbot, sources_panel],
        )
        reset_button.click(
            reset,
            inputs=[],
            outputs=[chatbot, sources_panel],
            cancels=[ask_event, submit_event],
            queue=False,
        )
    return demo


def build_default_service(data_dir, *, rebuild: bool = False) -> tuple[MevzuatChatService, str]:
    """Wire the default local stack: Ollama client, Chroma retriever, service."""
    chunks_dir = data_dir / "chunks"
    index_dir = data_dir / "index"
    if not chunks_dir.is_dir() or not any(chunks_dir.glob("[0-9]*.jsonl")):
        msg = f"no chunks found in {chunks_dir}; run `python -m mevzuat_rag.ingest all` first"
        raise SystemExit(msg)

    client = OllamaClient()
    build_index(chunks_dir, index_dir, client, rebuild=rebuild)
    collection = get_collection(index_dir)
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
        theme=APP_THEME,
        css=CUSTOM_CSS,
        footer_links=[],
    )


if __name__ == "__main__":
    main()
