# mevzuat.gov.tr PDFs as the corpus source

The corpus must be Turkish legislation ingested from the official
mevzuat.gov.tr portal. We fetch statute PDFs at their predictable URLs
(`mevzuatmetin/1.{tertip}.{no}.pdf`, embedded text) rather than the HTML
site — a JavaScript shell that serves no law text server-side — and rather
than pre-built Hugging Face datasets. Owning the downloader keeps provenance
primary and auditable, gives us control over normalization, and the polite
crawling is uncontroversial: robots.txt has no disallow or crawl-delay, and
statute text is outside copyright (FSEK No. 5846 art. 1/4).

**Considered options**

- Hugging Face `mevzuat-gov-dataset` / `turkish-legislation-corpus`:
  rejected as the primary source (someone else's cleaning decisions, weaker
  provenance), kept as a cross-check to validate our extraction quality.
- resmigazete.gov.tr originals: out of scope for v1 (consolidated text
  only); kept as the future source for amendment-history questions.

**Consequence**: corpus growth (e.g. all ~912 in-force statutes) is a data
task, never a code change.
