from pathlib import Path

from eval import run_eval


def test_run_evaluation_generates_report(tmp_path: Path, monkeypatch) -> None:
    report_file = tmp_path / "report.md"

    def fake_generate(prompt: str) -> str:
        # Echo the retrieved context so expected keywords from the sample PDF are present
        return prompt

    monkeypatch.setattr(run_eval, "generate_answer", fake_generate)

    hit_rate, kw_rate = run_eval.run_evaluation(report_path=report_file, k=5)
    assert hit_rate >= 80.0
    assert kw_rate >= 80.0
    assert report_file.exists()
    content = report_file.read_text(encoding="utf-8")
    assert "Retrieval Hit Rate" in content
    assert "Answer Keyword Match Rate" in content
