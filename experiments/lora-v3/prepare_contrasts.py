"""Export four source-reviewed, equal-source-count evidence-absence training contrasts."""

import json
import shutil
from pathlib import Path

from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.finetune.prepare import contextual_question, digest

root = Path("data/experiments/lora-v3")
out = root / "dataset-contrasts"
if out.exists():
    raise ValueError("Contrast export exists; preserve it")
source = root / "contrast-candidates-six.json"
review = Path("docs/experiments/v3-contrastive-source-review.md")
review_text = review.read_text()
if digest(source) not in review_text:
    raise ValueError("Contrast contexts lack exact source-review binding")
rows = json.loads(source.read_text())
parents = {
    r["id"]: r
    for r in map(
        json.loads, Path("data/experiments/lora-v2/train-records.jsonl").read_text().splitlines()
    )
}
views = [
    json.loads(line) for line in (root / "train-view-provenance.jsonl").read_text().splitlines()
]
# Recover the actual service-generated negative repair feedback, rather than inventing it.
negative_view = next(
    v for v in views if v["view"] == "repair" and v["messages"][-1]["content"] == REFUSAL_EN
)
parent = parents[negative_view["source_record_id"]]
feedback = negative_view["messages"][1]["content"].split(
    "\n\nThe previous draft failed these checks: ", 1
)[1][:-1]
if (
    build_user_prompt(
        contextual_question(parent),
        [RetrievedChunk(**c) for c in parent["context"]],
        language=parent["language"],
        feedback=feedback,
    )
    != negative_view["messages"][1]["content"]
):
    raise ValueError("Negative repair feedback does not reconstruct the service prompt")
pool = {c["id"]: c for r in parents.values() for c in r["context"]}
for row in rows:
    if f"| {row['id']} | accepted |" not in review_text:
        raise ValueError("Contrast label has no accepted review")
    parent = parents[row["source_record_id"]]
    if row["question"] != parent["question"] or row["group"] != parent["group"]:
        raise ValueError("Contrast question/group differs from training parent")
    if len(row["context"]) != 6 or len({c["id"] for c in row["context"]}) != 6:
        raise ValueError("Contrast must contain six distinct sources")
    if not all(c["id"] in pool for c in row["context"]):
        raise ValueError("Contrast source is outside the training pool")
    if any(
        [c["mevzuat_no"], c["article_label"]] in row["removed_articles"] for c in row["context"]
    ):
        raise ValueError("Contrast retains its removed supporting article")
    target = REFUSAL_EN if row["language"] == "en" else REFUSAL_TR
    if row["proposed_target"] != target:
        raise ValueError("Contrast target differs from canonical refusal")
    context = [RetrievedChunk(**c) for c in row["context"]]
    for kind, correction in (("initial", ""), ("repair", feedback)):
        views.append(
            {
                "source_record_id": row["source_record_id"],
                "group": row["group"],
                "view": "evidence-absent-" + kind,
                "contrast_id": row["id"],
                "messages": [
                    {"role": "system", "content": SYSTEM_PROMPT},
                    {
                        "role": "user",
                        "content": build_user_prompt(
                            row["question"], context, language=row["language"], feedback=correction
                        ),
                    },
                    {"role": "assistant", "content": target},
                ],
            }
        )
out.mkdir()
(out / "train.jsonl").write_text(
    "".join(json.dumps({"messages": v["messages"]}, ensure_ascii=False) + "\n" for v in views)
)
shutil.copyfile(root / "dataset-repair-views/valid.jsonl", out / "valid.jsonl")
(root / "contrast-view-provenance.jsonl").write_text(
    "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in views)
)
(out / "manifest.json").write_text(
    json.dumps(
        {
            "unique_authored_training_questions": 24,
            "question_context_pairs": 28,
            "train_views": len(views),
            "counterfactual_contexts": 4,
            "negative_views": sum(
                v["messages"][-1]["content"] in (REFUSAL_EN, REFUSAL_TR) for v in views
            ),
            "validation_examples": 7,
            "validation_messages_sha256": digest(out / "valid.jsonl"),
            "train_messages_sha256": digest(out / "train.jsonl"),
            "source_review_sha256": digest(review),
            "contrast_contexts_sha256": digest(source),
            "human_review": None,
            "legal_validation": None,
            "scope": (
                "Training-only paired source-presence/absence; no new questions/facts from "
                "validation or final tests. Synthetic contexts and feedback views are not "
                "actual model response caches."
            ),
        },
        indent=2,
    )
)
print(
    f"Exported {len(views)} training views; "
    "same 24 authored questions, 4 audited counterfactual contexts"
)
