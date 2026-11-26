"""Record actual local Gradio interactions; retain evidence without substituting answers.

Run with temporary browser tooling: uv run --with playwright python scripts/showcase.py
--output-dir data/showcase-YYYYMMDD/run. No application dependency changes are needed.
"""

import argparse
import hashlib
import importlib.metadata
import json
import re
import time
from datetime import UTC, datetime
from pathlib import Path
from urllib.parse import urlparse

from mevzuat_rag.chat.generator import REFUSAL_EN


def validate_capture(ident: str, answer: str, sources: list, *, expected_sources: bool) -> None:
    """Require cited positive outputs and the actual boundary-refusal contract."""
    if expected_sources:
        if not sources or not re.search(r"\[\d+\]", answer):
            raise AssertionError(f"{ident}: expected a real cited answer; retained result")
    elif sources or answer.strip() != REFUSAL_EN:
        raise AssertionError(f"{ident}: expected the canonical refusal without source cards")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:7861")
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--browser-executable", type=Path)
    args = parser.parse_args()
    if urlparse(args.url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise ValueError("Record the local application only")
    out = args.output_dir.resolve()
    out.mkdir(parents=True, exist_ok=False)

    from playwright.sync_api import expect, sync_playwright

    proof = {
        "status": "running",
        "recorded_at_utc": datetime.now(UTC).isoformat(),
        "url": args.url,
        "viewport": {"width": 1440, "height": 960},
        "playwright_version": importlib.metadata.version("playwright"),
        "recorder_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        "model": None,
        "scope": "Real browser callbacks and local inference; curated workflow, not accuracy score",
        "source_review": "Pending attributed review of these exact answers",
        "cases": [],
        "console_errors": [],
        "page_errors": [],
    }
    proof_path = out / "proof.json"

    def save() -> None:
        proof_path.write_text(json.dumps(proof, ensure_ascii=False, indent=2))

    def fail(exc: BaseException) -> None:
        proof.update(status="failed", error={"type": type(exc).__name__, "message": str(exc)})
        save()

    def cleanup(label: str, operation) -> bool:
        try:
            operation()
            return True
        except Exception as exc:
            proof.setdefault("cleanup_errors", []).append(
                {"operation": label, "type": type(exc).__name__, "message": str(exc)}
            )
            return False
        finally:
            save()

    save()
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(
                executable_path=str(args.browser_executable) if args.browser_executable else None
            )
        except BaseException as exc:
            fail(exc)
            raise
        proof["browser_version"] = browser.version
        context = None
        try:
            context = browser.new_context(
                viewport=proof["viewport"],
                device_scale_factor=1,
                color_scheme="light",
                record_video_dir=str(out / "raw-video"),
                record_video_size=proof["viewport"],
            )
            page = context.new_page()
        except BaseException as exc:
            fail(exc)
            if context is not None:
                cleanup("context close after setup failure", context.close)
            cleanup("browser close after setup failure", browser.close)
            raise
        page.on("pageerror", lambda error: proof["page_errors"].append(str(error)))
        page.on(
            "console",
            lambda msg: proof["console_errors"].append(msg.text) if msg.type == "error" else None,
        )
        began = time.monotonic()

        def now() -> float:
            return time.monotonic() - began

        def reset() -> None:
            page.get_by_role("button", name="New conversation", exact=True).click()
            expect(page.locator("#conversation .bot")).to_have_count(0)
            expect(page.locator("#sources .source-card")).to_have_count(0)
            expect(page.locator("#conversation")).to_contain_text("A clearer starting point")
            page.wait_for_timeout(1500)  # Deliberate presentation dwell, not inference polling.

        def ask(ident: str, question: str, *, expected_sources: bool = True) -> None:
            previous = page.locator("#conversation .bot").count()
            row = {"id": ident, "question": question, "started_seconds": now()}
            proof["cases"].append(row)
            save()
            box = page.locator("#question textarea")
            box.fill(question)
            page.wait_for_timeout(1200)  # Keep the actual question readable in the recording.
            row["submitted_seconds"] = now()
            box.press("Enter")
            answer = page.locator("#conversation .bot").nth(previous)
            expect(answer).to_be_visible(timeout=120_000)
            expect(box).to_have_value("", timeout=120_000)
            row["answered_seconds"] = now()
            row["answer"] = answer.inner_text()
            row["answer_sha256"] = hashlib.sha256(row["answer"].encode()).hexdigest()
            row["source_html"] = page.locator("#sources").inner_html()
            row["sources"] = page.locator("#sources .source-card").evaluate_all(
                "cards => cards.map(c => ({marker:c.querySelector('.marker').innerText,"
                "article:c.querySelector('.article-label').innerText,"
                "statute:c.querySelector('.law-title').innerText,"
                "quote:c.querySelector('blockquote').innerText,"
                "url:c.querySelector('a').href}))"
            )
            row["conversation"] = page.locator("#conversation").inner_text()
            save()
            validate_capture(
                ident, row["answer"], row["sources"], expected_sources=expected_sources
            )
            page.screenshot(path=str(out / f"{ident}.png"), animations="disabled")
            page.wait_for_timeout(5500)  # Deliberate reading time in the raw video.
            row["shown_until_seconds"] = now()
            save()
            print(f"Recorded {ident}: {len(row['sources'])} source cards", flush=True)

        try:
            page.goto(args.url, wait_until="networkidle")
            expect(page.get_by_role("button", name="Ask", exact=True)).to_be_visible()
            proof["model"] = page.locator("#app-header strong").first.inner_text()
            if proof["model"] != "qwen2.5:7b":
                raise ValueError("Showcase app is not using the agreed default model")
            expect(page.locator("#disclaimer")).to_contain_text("downloaded snapshot")
            page.screenshot(path=str(out / "empty.png"), animations="disabled")
            page.wait_for_timeout(2500)
            ask("turkish", "KVKK'da açık rıza nasıl tanımlanır?")
            ask("follow-up", "Bu tanımdaki rızanın özgür iradeyle verilmesi gerekir mi?")
            reset()
            ask(
                "english",
                "What is 'açık rıza' under Article 3 of Law No. 6698? "
                "Quote the Turkish definition and explain it in English.",
            )
            reset()
            ask("boundary", "What is the general VAT rate in Turkey?", expected_sources=False)
            reset()
            proof["reset_verified"] = True
            proof["elapsed_seconds"] = now()
            proof["status"] = "completed_browser_workflow"
        except BaseException as exc:
            fail(exc)
            cleanup(
                "failure screenshot",
                lambda: page.screenshot(path=str(out / "failure.png"), animations="disabled"),
            )
            raise
        finally:
            failed_before_cleanup = proof["status"] == "failed"
            context_closed = cleanup("context close", context.close)

            def video_path() -> None:
                proof["raw_video"] = str(page.video.path())

            # Video.path waits for closure; do not wait forever after a failed close.
            if context_closed:
                cleanup("video path", video_path)
            cleanup("browser close", browser.close)
            if proof.get("cleanup_errors") and not failed_before_cleanup:
                error = RuntimeError("Recording cleanup failed; inspect retained proof")
                fail(error)
                raise error
    print(proof_path, flush=True)


if __name__ == "__main__":
    main()
