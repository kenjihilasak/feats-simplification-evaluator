import io
import json
import urllib.error
from pathlib import Path

from phase6_degraded_corpus.src.generation.generate_llm_simplifications import (
    call_openai,
    post_checks,
    run,
)


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_post_checks_cover_all_flags():
    original = "The committee approved the detailed proposal yesterday."
    assert post_checks(original, "") == ["empty"]
    assert post_checks(original, original) == ["identical"]
    assert "too_long" in post_checks(original, "This is a much longer sentence with many more words than the original sentence had in total today.")
    assert "preamble" in post_checks(original, "Here is the simpler sentence: The group agreed.")
    assert "quotes" in post_checks(original, '"The group agreed."')
    assert "different_language" in post_checks(original, "Esta es una frase mucho más sencilla para todos.")
    assert post_checks(original, "The group agreed to the plan yesterday.") == []


def test_run_is_resumable_and_limit_selects_same_rows(tmp_path):
    input_path = tmp_path / "input.jsonl"
    output_path = tmp_path / "output.jsonl"
    prompt_path = tmp_path / "prompt.txt"
    prompt_path.write_text("Simplify:\n{original}\n", encoding="utf-8")
    _write_jsonl(
        input_path,
        [
            {"canonical_original_id": f"id-{index}", "original": f"Original sentence number {index}."}
            for index in range(5)
        ],
    )
    calls = []

    def mock_api(prompt, key, model, retries, temperature):
        calls.append(prompt)
        return "A simpler sentence.", {"input_tokens": 10, "output_tokens": 4}, True

    arguments = dict(
        input_path=input_path, output_path=output_path, prompt_path=prompt_path,
        provider="openai", model="mock-model", variant="v2_test", temperature=0.7,
        examples_path=None, limit=3, seed=7, concurrency=2,
        retries=2, api_call=mock_api, key="not-a-real-key",
    )
    first = run(**arguments)
    second = run(**arguments)

    assert first["generated"] == 3
    assert second["generated"] == 0
    assert second["already_present"] == 3
    assert len(calls) == 3
    rows = list(map(json.loads, output_path.read_text(encoding="utf-8").splitlines()))
    assert len(rows) == 3
    assert {row["status"] for row in rows} == {"ok"}
    assert all(row["prompt_sha256"] == first["prompt_sha256"] for row in rows)
    assert all(row["variant"] == "v2_test" for row in rows)
    assert all(row["temperature"] == 0.7 for row in rows)
    assert all(row["temperature_applied"] is True for row in rows)


def test_examples_are_rendered_and_recorded(tmp_path):
    input_path = tmp_path / "input.jsonl"
    output_path = tmp_path / "variant" / "openai.jsonl"
    prompt_path = tmp_path / "prompt.txt"
    examples_path = tmp_path / "examples.jsonl"
    prompt_path.write_text("Examples:\n{examples}\nSentence:\n{original}\n", encoding="utf-8")
    _write_jsonl(input_path, [{"canonical_original_id": "id-1", "original": "Hard text."}])
    _write_jsonl(examples_path, [{"original": "Example text.", "simple": "Easy text."}])
    calls = []

    def mock_api(prompt, key, model, retries, temperature):
        calls.append(prompt)
        return "Easy text.", {}, False

    run(
        input_path=input_path, output_path=output_path, prompt_path=prompt_path,
        provider="openai", model="mock-model", variant="fewshot", temperature=0.7,
        examples_path=examples_path, limit=1, seed=1, concurrency=1, retries=1,
        api_call=mock_api, key="not-a-real-key",
    )

    assert calls == ["Examples:\nSentence: Example text.\nRewritten: Easy text.\nSentence:\nHard text.\n"]
    row = json.loads(output_path.read_text(encoding="utf-8"))
    assert row["temperature_applied"] is False
    manifest = json.loads((output_path.parent / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["examples_sha256"]
    assert manifest["generators"]["openai"]["rows"] == 1


def test_openai_retries_without_unsupported_temperature(monkeypatch):
    requests = []

    def mock_urlopen(request, timeout):
        requests.append(json.loads(request.data))
        if len(requests) == 1:
            raise urllib.error.HTTPError(
                request.full_url, 400, "Bad Request", {},
                io.BytesIO(b'{"error":{"message":"Unsupported parameter: temperature"}}'),
            )
        return io.BytesIO(
            b'{"choices":[{"message":{"content":"Easy text."}}],'
            b'"usage":{"prompt_tokens":10,"completion_tokens":3}}'
        )

    monkeypatch.setattr("urllib.request.urlopen", mock_urlopen)
    text, usage, applied = call_openai(
        "Simplify this.", "not-a-real-key", "mock-model", retries=1, temperature=0.7
    )

    assert text == "Easy text."
    assert usage["completion_tokens"] == 3
    assert requests[0]["temperature"] == 0.7
    assert "temperature" not in requests[1]
    assert applied is False
