"""Recorder failures must retain evidence; uncited guesses cannot pass as refusals."""

import json
import runpy
import sys
from contextlib import nullcontext
from pathlib import Path
from types import ModuleType, SimpleNamespace

import pytest

from mevzuat_rag.chat.generator import REFUSAL_EN

SCRIPT = Path(__file__).resolve().parents[1] / "scripts/showcase.py"


@pytest.mark.parametrize(
    "answer,sources,expected",
    [("A source-bound answer. [1]", [{}], True), (REFUSAL_EN, [], False)],
)
def test_capture_accepts_cited_output_or_canonical_boundary(answer, sources, expected):
    runpy.run_path(str(SCRIPT))["validate_capture"](
        "case", answer, sources, expected_sources=expected
    )


@pytest.mark.parametrize(
    "answer,sources,expected",
    [
        ("An unreferenced answer", [], True),
        ("The VAT rate is 999%.", [], False),
        (REFUSAL_EN, [{}], False),
    ],
)
def test_capture_rejects_missing_evidence_and_uncited_boundary_guesses(answer, sources, expected):
    with pytest.raises(AssertionError):
        runpy.run_path(str(SCRIPT))["validate_capture"](
            "case", answer, sources, expected_sources=expected
        )


@pytest.mark.parametrize("failure", ["setup", "runtime"])
def test_original_failure_survives_screenshot_and_cleanup_errors(tmp_path, monkeypatch, failure):
    def fail(message):
        raise RuntimeError(message)

    page = SimpleNamespace(
        on=lambda *a: None,
        goto=lambda *a, **kw: fail("runtime failure"),
        screenshot=lambda **kw: fail("screenshot failure"),
        video=SimpleNamespace(path=lambda: fail("video failure")),
    )
    context = SimpleNamespace(
        new_page=lambda: page,
        close=lambda: fail("context close failure"),
    )
    browser = SimpleNamespace(
        version="stub",
        new_context=lambda **kw: fail("setup failure") if failure == "setup" else context,
        close=lambda: fail("browser close failure"),
    )
    module = ModuleType("playwright.sync_api")
    module.expect = lambda *a: None
    module.sync_playwright = lambda: nullcontext(
        SimpleNamespace(chromium=SimpleNamespace(launch=lambda **kw: browser))
    )
    monkeypatch.setitem(sys.modules, "playwright", ModuleType("playwright"))
    monkeypatch.setitem(sys.modules, "playwright.sync_api", module)
    monkeypatch.setattr("importlib.metadata.version", lambda name: "stub")
    output = tmp_path / "capture"
    monkeypatch.setattr(sys, "argv", ["showcase", "--output-dir", str(output)])
    with pytest.raises(RuntimeError, match=f"{failure} failure"):
        runpy.run_path(str(SCRIPT))["main"]()
    proof = json.loads((output / "proof.json").read_text())
    assert proof["status"] == "failed"
    assert proof["error"]["message"] == f"{failure} failure"
    assert any("browser close" in e["operation"] for e in proof["cleanup_errors"])
    if failure == "runtime":
        assert len(proof["cleanup_errors"]) == 3
        assert not any(e["operation"] == "video path" for e in proof["cleanup_errors"])
