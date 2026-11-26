# Source release - 26 November 2026

This repository contains the Mevzuat RAG portfolio application: bilingual interaction, article-level source cards, source-review gating, tests, dated evaluation evidence, research methods and aggregate outcomes, and genuine saved demo assets. The [combined portfolio presentation](portfolio/README.md) adds links to seven public Kaggle case studies.

The source release follows the 155-file portfolio candidate assembled on 12 November, with updated repository navigation, explicit private-research exclusions and the combined presentation. Private authored training/holdout labels and case-level research annotations remain local. Dataset/model caches, adapters, environments, credentials, browser logs and generated local data are excluded.

## Checks performed for this release

- 232 tests passed locally on 26 November 2026 after repairing the editable installation for the moved Desktop checkout.
- Ruff lint and format checks passed.
- The saved Kaggle execution outputs and genuine screenshot/video files were checked against their recorded hashes.
- A focused read-only code review found no blockers in the inspected application and release paths.
- Credential-pattern checks found no credential matches in the public source candidate.

These are engineering and artifact checks. The 46-question RAG evaluation remains the saved 8 November run, and the curated browser recording remains the 12 November capture. There was no new model training, full benchmark, browser capture, hosted deployment or independent legal review for this source release.

## Historical records

`portfolio-validation.json`, `portfolio-demo.json`, `portfolio-release-plan.md` and older draft/status documents preserve what was true at their recording dates. In particular, historical fields saying the source was uncommitted or unpushed describe the pre-release checkout. Use the repository's current Git history for source availability; those historical fields are not assertions about every later checkout.

The local model remains Qwen2.5:7b. Adapter experiments did not establish an overall application-quality improvement, so no trained adapter was promoted to the default. Private Hugging Face visibility is unchanged.

The application runs locally. A public source repository does not imply a public hosted app, continuously updated legislation, independent legal validation or legal advice. The LinkedIn text remains a draft for the owner to post separately.
