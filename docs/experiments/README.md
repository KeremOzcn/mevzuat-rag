# Model-training research archive

These experiments support the Mevzuat-RAG portfolio. The application continues
to use `qwen2.5:7b`; none of the adapters established an overall answering-quality
improvement sufficient for application promotion. Further training is outside
the agreed portfolio-release scope.

| Experiment | Completed work | Outcome |
|---|---|---|
| [V1](lora-report.md) | Training, exact-checkpoint selection, paired evaluation, reload and private Hub download/inference | Mixed/negative quality result; archived privately |
| [V2](v2-report.md) | Reviewed data across four groups, training and completed 78-case evaluation per arm | No supported new-holdout publications; not promoted |
| [V3](v3-report.md) | Stronger official 4B base, pilot, three full recipes and 18 saved-checkpoint reviews | No qualifying checkpoint; final comparison stopped during base review for swap growth |

V3 retains 96 real base first drafts and 22 reviewer-call responses. These are
partial evidence, not a completed paired result. The adapter arm did not run.
The research reports preserve failed attempts, source-review limits and provenance.

The [V1 private release](huggingface-v1-release.md) has an immutable revision,
separate download and real-inference proof. Its incorrect smoke answer is retained:
execution proof is not answer-quality proof. The repository remains private under
the existing sharing policy. Datasets, base weights, credentials, caches and virtual
environments were not uploaded.

The research generators were not their own sole judges. Attributed agent source
review remains distinct from human or independent legal validation. Training loss,
gate acceptance and mechanically valid citations are reported separately.

Authored training and fresh-holdout seed files remain local. Public code documents
methods and provenance; rerunning those training procedures requires authorized
source-reviewed inputs. The application itself can rebuild its corpus from the
public manifest. Local-only evidence paths in historical reports are deliberately
marked as local, rather than represented as downloadable public artifacts.

Historical manifests describe their recorded research versions, not the final
portfolio source tree. Immutable released V1 evidence remains separately retained.
