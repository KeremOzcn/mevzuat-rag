# Withhold answers that fail source review

The local model can produce plausible summaries with valid-looking citations
that do not answer the question. We therefore require mechanical citation
binding, structured model review, and matching supporting source passages
before publishing a non-refusal; one bounded repair is allowed before the
draft is withheld. The source matcher tolerates PDF layout whitespace but
renders the original source span.

This retains the zero-paid-API stack at the cost of additional model calls
and conservative false refusals. Review by the generating model is a quality
control, not independent proof of faithfulness; evaluation records its
diagnostics separately and leaves independent quality labels unscored.
