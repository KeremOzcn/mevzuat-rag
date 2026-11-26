# Second local experiment plan — 9 November 2026

The first experiment is retained byte-for-byte. It improved fresh gate publication
from 0/14 to 1/14 but reduced regression publication from 4/41 to zero. Its training
labels were 25% negatives, entirely about one right-of-way article group, with
source-anchored two-chunk contexts. New evaluation used full-index six-chunk
contexts. This supports refusal-prior and distribution-shift hypotheses; it does
not establish either as a causal explanation. Its community base has ambiguous
base-versus-Instruct lineage. Weight-level reversals, actor confusion and copied
English answers are generator failures even when retrieval contains the answer.
The local-034 retrieval miss and known reviewer false approvals/rejections remain
separate. No publication rule will be relaxed.

1. Preserve/package the selected first adapter for a private HF release, with
   adverse results, exact hashes, license/provenance disclosure and a pinned loader.
   Authenticate locally when needed; no tokens enter documentation or chat.
2. Convert the official Qwen/Qwen2.5-1.5B-Instruct revision
   `989aa7980e4cf806f80c7fef2b1adb7bc71aa306` to affine 4-bit/group-64 with
   MLX-LM 0.32.2. Compare the new adapter with these identical converted base weights.
   This changes both base provenance and training data; improvement cannot be
   attributed to one intervention. The 7B app is a historical separate reference.
3. Freeze new article-group final probes before training. Preserve the 27 golden
   article reservations and reserve old fresh articles 5809:31,32,34,47,48,49
   (plus adjacent consumer articles 50–54) from train/validation. Hold out all
   6698:14–18 and 5809:15–21, including related variants and follow-ups.
   These sources remain available through RAG, not through gradient updates.
4. Author a bounded set of concise bilingual targets across provider responsibility,
   telecom authorization/right of way and data-protection institutional roles.
   Use explicit actors, permission/obligation distinctions, conditions and exceptions.
   Keep negative labels a minority. English explanations must explain, not quote.
   Retain literal spans, offsets, original URLs, hashes and separate mechanical,
   agent and empty human/legal review fields. Review every target before export.
   Training uses six ranked split-allowed contexts, disclosing any source anchoring;
   evaluation uses frozen full-index retrieval and unchanged application prompts.
5. Run an 8-update pilot and real reload, then one bounded 48-update run from base,
   batch 1, rank 8, lr 5e-5, seed 17. Select among exact saved weights at 16/32/48
   by validation loss only. No final test is scored before selection; no subsequent
   tuning follows final results. Stop on >512 MiB swap growth during training.
6. Stage real MLX drafts, fixed 7B reviews and requested repairs in separate phases.
   Evaluate new final probes and both old regression suites under identical frozen
   retrieval/settings. Review raw/final output against sources separately from the
   gate; record unsupported claims, omissions, negation, actors and language utility.
   Do not promote on loss/gate scores. Save outcomes even if negative.

No dataset upload, Git staging/commit/push, public release, paid compute or UI/default
model change is authorized or needed. HF upload waits only for working local login.
