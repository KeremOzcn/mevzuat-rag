# Mevzuat RAG

A citation-enforced question-answering system over Turkish legislation. This
glossary defines the domain language used in code, documentation, and the
golden set.

## Language

### Legal sources

**Mevzuat**:
The body of Turkish legislation published on the official mevzuat.gov.tr
portal; this project's corpus.
_Avoid_: laws, legal data

**Statute (Kanun)**:
A law enacted by parliament, identified by its law number (e.g. 6563); the
primary corpus unit.
_Avoid_: act, code

**Regulation (Yönetmelik)**:
Secondary legislation issued under a statute's authorization; only satellite
documents to an in-scope statute.

**Consolidated text**:
The current text of a statute with all amendments applied inline, as served
by mevzuat.gov.tr; the only thing this system answers from.
_Avoid_: latest version, current law

**Amendment annotation**:
An inline marker recording where and when an article was added or changed
(e.g. "(Ek:1/7/2022-7416/1 md.)"); metadata, never answer content.

### Document structure

**Article (Madde)**:
The numbered provision of a statute ("MADDE 5"); the atomic retrieval and
citation unit.
_Avoid_: section, clause

**Paragraph (Fıkra)**:
A numbered sub-part of an article, e.g. "(1)"; chunk overflow may split an
article between paragraphs, never inside one.

**Preamble**:
The unnumbered front matter of a statute (title, law number, adoption date,
gazette reference) before its first article.

### Answers and evaluation

**Citation contract**:
Every answer carries numbered markers, each bound to a cited source that was
present in the retrieved context; enforced mechanically.

**Cited source**:
A chunk-backed reference (statute + article + quoted passage) attached to an
answer marker.
_Avoid_: reference, footnote

**Retrieved context**:
The chunks the retriever returned for a query; the only material an answer
may state as law.

**Faithfulness**:
The property that every answer claim appears in, or is a trivial rephrasing
of, the retrieved context.

**Refusal**:
An answer that declines because the retrieved context does not support one;
the correct behavior for out-of-corpus questions.
_Avoid_: fallback, "I don't know" mode

**Golden set**:
A hand-curated list of questions with known source articles used to score
retrieval and answer quality.
_Avoid_: test set, benchmark
