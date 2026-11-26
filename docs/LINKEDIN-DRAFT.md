# LinkedIn post — draft

Publication checklist: the final source snapshot must be on GitHub before posting
this draft. Attach the reviewed screenshots or captioned demo. This file has not
been posted, and the private Hugging Face archive remains private.

---

I built **Mevzuat-RAG**, a local research assistant for five Turkish statutes,
with questions in Turkish and English and inspectable article-level citations.

The goal was to make the evidence visible alongside the answer.

The workflow brings together official PDF ingestion, article-aware chunking,
multilingual retrieval with BGE-M3 and Chroma, local Qwen2.5 inference through
Ollama, and a Gradio interface with quoted passages and official-source links.
It also supports follow-up questions and separate browser conversations.

I added citation and evidence checks, a bounded repair step, automated tests and
recorded evaluation. In the retained evaluation, retrieval found the expected
article for all 41 answerable questions. The application published 25 answers
and withheld 16—a useful reminder that retrieval, answer coverage and factual
correctness are different measurements. Known limitations are documented.

This is an independent capstone applying concepts from the IBM Generative AI
Engineering Professional Certificate. It runs locally against a downloaded
legislation snapshot; the project is a research demonstration, not legal advice.

Code, setup and evaluation:
https://github.com/KeremOzcn/mevzuat-rag

#RAG #GenerativeAI #Python #LLM #Portfolio

---

Optional research sentence, if useful for the post:

> I also trained and evaluated local QLoRA adapters, retained the negative results,
> and kept the original application model when improvement was not established.

No certificate-completion, legal-accuracy, public-hosting or adapter-quality claim
should be added without its corresponding evidence.
