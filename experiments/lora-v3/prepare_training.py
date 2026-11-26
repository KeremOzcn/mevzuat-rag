"""Reuse reviewed training targets in initial/repair views built by the unchanged service."""

import json
import shutil
from contextlib import suppress
from pathlib import Path

from mevzuat_rag.chat.generator import SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.chat.service import MevzuatChatService
from mevzuat_rag.finetune.compare import FrozenRetriever, pipeline_hashes
from mevzuat_rag.finetune.prepare import contextual_question, digest

root = Path("data/experiments/lora-v3")
out = root / "dataset-repair-views"
if out.exists():
    raise ValueError("Training view export exists; preserve it")
records_path = Path("data/experiments/lora-v2/train-records.jsonl")
records = [json.loads(line) for line in records_path.read_text().splitlines()]
reserved = {("5809", f"MADDE {n}") for n in range(61, 67)} | {
    ("5651", "EK MADDE 4"),
    ("5651", "EK MADDE 5"),
}
for record in records:
    assert record["provenance"]["agent_review_status"] == "accepted"
    assert not any((c["mevzuat_no"], c["article_label"]) in reserved for c in record["context"])


class CaptureRepair(Exception):
    pass


class PromptConstructor:
    def __init__(self, first_response):
        self.first_response = first_response
        self.prompts = []

    def model_name(self):
        return "synthetic-training-prompt-construction-no-model"

    def chat(self, system, user):
        self.prompts.append((system, user))
        if len(self.prompts) == 1:
            return self.first_response
        raise CaptureRepair

    def chat_json(self, *a, **kw):
        raise AssertionError("Prompt construction must not invoke a reviewer")


views = []
for record in records:
    context = [RetrievedChunk(**c) for c in record["context"]]
    client = PromptConstructor(
        record["target"] if not record["answerable"] else "Draft without citations."
    )
    with suppress(CaptureRepair):
        MevzuatChatService(client, FrozenRetriever(context)).ask(
            contextual_question(record), language=record["language"]
        )
    assert len(client.prompts) == 2
    assert client.prompts[0] == (
        SYSTEM_PROMPT,
        build_user_prompt(contextual_question(record), context, language=record["language"]),
    )
    for kind, (system, user) in zip(("initial", "repair"), client.prompts, strict=True):
        views.append(
            {
                "source_record_id": record["id"],
                "group": record["group"],
                "view": kind,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user", "content": user},
                    {"role": "assistant", "content": record["target"]},
                ],
            }
        )
out.mkdir()
(out / "train.jsonl").write_text(
    "".join(json.dumps({"messages": v["messages"]}, ensure_ascii=False) + "\n" for v in views)
)
(root / "train-view-provenance.jsonl").write_text(
    "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in views)
)
shutil.copyfile("data/experiments/lora-v2/dataset/valid.jsonl", out / "valid.jsonl")
(out / "manifest.json").write_text(
    json.dumps(
        {
            "unique_source_reviewed_train_examples": len(records),
            "model_facing_train_views": len(views),
            "validation_examples": 7,
            "train_records_sha256": digest(records_path),
            "train_messages_sha256": digest(out / "train.jsonl"),
            "valid_messages_sha256": digest(out / "valid.jsonl"),
            "pipeline_hashes": pipeline_hashes(),
            "target_changes": False,
            "human_review": None,
            "method": (
                "Original reviewed targets unchanged; initial and counterfactual repair prompts "
                "constructed by actual unchanged service. Synthetic first responses "
                "are not actual model outputs or evaluation caches."
            ),
        },
        indent=2,
    )
)
print(f"Exported {len(views)} views of {len(records)} reviewed examples; no target facts added")
