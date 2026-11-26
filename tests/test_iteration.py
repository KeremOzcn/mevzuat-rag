"""Regressions for article-group protection and precise reviewed evidence."""

from copy import deepcopy

import pytest

from mevzuat_rag.finetune.iteration import validate_iteration


def example():
    return {
        "id": "new",
        "split": "train",
        "group": "institution",
        "language": "en",
        "question": "Which body decides?",
        "answerable": True,
        "target": "The Board decides. [1]",
        "context": [
            {
                "id": "x",
                "mevzuat_no": "6698",
                "article_label": "MADDE 19",
                "text": "The Board decides.",
            }
        ],
        "support": [{"source_id": "x", "quote": "The Board decides.", "start": 0, "end": 18}],
        "provenance": {
            "method": "source authored",
            "semantic_review": "agent",
            "agent_review_status": "accepted",
            "human_review": None,
        },
    }


def test_reviewed_record_with_exact_offsets_passes():
    validate_iteration([example()], [], [])


@pytest.mark.parametrize("article", ["MADDE 14", "MADDE 18"])
def test_entire_final_article_group_excluded_from_updates(article):
    r = example()
    r["context"][0]["article_label"] = article
    with pytest.raises(ValueError, match="Reserved"):
        validate_iteration([r], [], [])


def test_old_fresh_distractors_are_reserved_even_when_not_target_article():
    r = example()
    old = deepcopy(r)
    old["question"] = "Old test"
    with pytest.raises(ValueError, match="golden article"):
        validate_iteration([r], [], [old])


@pytest.mark.parametrize("field,value", [("start", 1), ("end", 17)])
def test_literal_quote_alone_does_not_validate_incorrect_offsets(field, value):
    r = example()
    r["support"][0][field] = value
    with pytest.raises(ValueError, match="offsets"):
        validate_iteration([r], [], [])


def test_unreviewed_labels_never_export():
    r = example()
    r["provenance"]["agent_review_status"] = "pending"
    with pytest.raises(ValueError, match="review"):
        validate_iteration([r], [], [])


def test_editing_a_reviewed_label_invalidates_agent_acceptance(tmp_path):
    from mevzuat_rag.finetune.iteration import validate_review
    from mevzuat_rag.finetune.prepare import digest

    path = tmp_path / "seeds.json"
    path.write_text('{"target": "initial"}')
    review = f"Reviewed input: `seeds.json`, SHA-256\n`{digest(path)}`."
    validate_review(path, review)
    path.write_text('{"target": "changed"}')
    with pytest.raises(ValueError, match="reviewed"):
        validate_review(path, review)


def test_missing_final_source_has_no_fictitious_numeric_reference():
    from mevzuat_rag.chat.retriever import RetrievedChunk
    from mevzuat_rag.finetune.iteration import bind_reference

    seed = {"answerable": True, "source_id": "expected", "target": "The Board decides. [E]"}
    unrelated = RetrievedChunk("other", "5809", "Statute", "MADDE 60", 60, "", "Other rule", 0.1)
    assert bind_reference(seed, [unrelated]) is None
    expected = RetrievedChunk("expected", "6698", "Statute", "MADDE 19", 19, "", "Board", 0.2)
    assert bind_reference(seed, [unrelated, expected]) == "The Board decides. [2]"
