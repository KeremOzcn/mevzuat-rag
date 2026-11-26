"""Check validation-only generation failures; these checks do not certify legal accuracy."""

import argparse
import json
from pathlib import Path

from mevzuat_rag.chat.citations import validate
from mevzuat_rag.chat.generator import REFUSAL_EN, REFUSAL_TR, SYSTEM_PROMPT, build_user_prompt
from mevzuat_rag.chat.retriever import RetrievedChunk
from mevzuat_rag.finetune.prepare import contextual_question

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--responses", type=Path, required=True)
parser.add_argument(
    "--records", type=Path, default=Path("data/experiments/lora-v2/valid-records.jsonl")
)
parser.add_argument("--ids", nargs="+")
parser.add_argument("--output", type=Path)
args = parser.parse_args()
responses = [json.loads(line) for line in args.responses.read_text().splitlines()]
records = [json.loads(line) for line in args.records.read_text().splitlines()]
rows = []
for record in records:
    if args.ids and record["id"] not in args.ids:
        continue
    context = [RetrievedChunk(**c) for c in record["context"]]
    prompt = build_user_prompt(contextual_question(record), context, language=record["language"])
    matching = [r for r in responses if r["system"] == SYSTEM_PROMPT and r["user"] == prompt]
    errors = []
    if len(matching) != 1:
        errors.append("missing_or_duplicate_exact_prompt")
        response = ""
    else:
        response = matching[0]["response"].strip()
        if record["answerable"]:
            if response in (REFUSAL_EN, REFUSAL_TR):
                errors.append("unnecessary_validation_refusal")
            else:
                errors.extend(validate(response, context).contract_errors)
                if len(response.split()) > 150:
                    errors.append("exceeds_original_150_word_instruction")
        elif response != (REFUSAL_EN if record["language"] == "en" else REFUSAL_TR):
            errors.append("negative_not_canonical_refusal")
    rows.append({"id": record["id"], "passed": not errors, "errors": errors, "response": response})
if not rows:
    raise ValueError("No validation cases selected")
report = {
    "scope": "Validation-only citation/length/refusal checks; agent source review still required",
    "passed": sum(r["passed"] for r in rows),
    "total": len(rows),
    "rows": rows,
}
if args.output:
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2))
print(
    json.dumps(
        {
            "passed": report["passed"],
            "total": len(rows),
            "failures": [{"id": r["id"], "errors": r["errors"]} for r in rows if r["errors"]],
        },
        indent=2,
    )
)
raise SystemExit(0 if all(r["passed"] for r in rows) else 1)
