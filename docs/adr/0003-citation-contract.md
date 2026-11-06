# Citation contract

Every answer carries inline numbered citation markers (`[1]`, `[2]`), each
bound to a cited source — statute, article, quoted passage, chunk id — that
was present in the retrieved context for that answer. We enforce this
mechanically instead of accepting free-form model citations because
verifiable answers are the project's differentiator: the evaluation harness
treats any citation that does not resolve to a retrieved chunk as a failure,
not as style.

**Consequence**: the generation prompt, the app UI (source panel), and the
eval harness are coupled to one citation format. Changing the format later
costs all three — which is exactly why it is recorded here.
