import json
from pathlib import Path
import sys
import tempfile

# Ensure project root is on sys.path when invoked as `python eval/run_eval.py`
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from backend.app.config import settings
from backend.app.ingestion import chunk_pages, extract_pages
from backend.app.llm import build_prompt, generate_answer
from backend.app.vector_store import VectorStore

QUESTIONS_PATH = PROJECT_ROOT / "eval" / "questions.json"
REPORT_PATH = PROJECT_ROOT / "eval" / "report.md"
SAMPLE_PDF_PATH = PROJECT_ROOT / "data" / "sample_pdfs" / "sample_guide.pdf"


def run_evaluation(
    pdf_path: Path = SAMPLE_PDF_PATH,
    questions_path: Path = QUESTIONS_PATH,
    report_path: Path = REPORT_PATH,
    k: int = 5,
) -> tuple[float, float]:
    questions = json.loads(questions_path.read_text(encoding="utf-8"))
    _, pages = extract_pages(pdf_path.read_bytes())
    chunks = chunk_pages(
        doc_id="eval-doc",
        filename=pdf_path.name,
        pages=pages,
        chunk_size=settings.chunk_size_tokens,
        overlap=settings.chunk_overlap_tokens,
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        store = VectorStore(index_dir=Path(tmp_dir))
        store.init_model()
        store.add_chunks(chunks)

        retrieval_hits = 0
        answer_matches = 0
        rows: list[str] = []

        for q in questions:
            results = store.search(q["question"], k=k)
            retrieved_pages = [r["page"] for r in results]
            hit = q["expected_page"] in retrieved_pages
            if hit:
                retrieval_hits += 1

            prompt = build_prompt(q["question"], results)
            answer = generate_answer(prompt)
            answer_lower = answer.lower()
            kw_match = all(kw.lower() in answer_lower for kw in q["expected_keywords"])
            if kw_match:
                answer_matches += 1

            rows.append(
                f"| {q['id']} | {q['question']} | p.{q['expected_page']} | "
                f"{retrieved_pages} | {'PASS' if hit else 'FAIL'} | {'PASS' if kw_match else 'FAIL'} |"
            )

    total = len(questions)
    hit_rate = (retrieval_hits / total) * 100 if total else 0.0
    kw_rate = (answer_matches / total) * 100 if total else 0.0

    report_lines = [
        "# Evaluation Report",
        "",
        "## Summary",
        f"- **Dataset:** `{pdf_path.name}` ({total} questions)",
        f"- **Chunk Size / Overlap:** {settings.chunk_size_tokens} / {settings.chunk_overlap_tokens} tokens",
        f"- **Top-k:** {k}",
        f"- **LLM Model:** `{settings.groq_model if settings.groq_api_key.strip() else settings.ollama_model}`",
        f"- **Retrieval Hit Rate (top-{k}):** {hit_rate:.1f}% ({retrieval_hits}/{total})",
        f"- **Answer Keyword Match Rate:** {kw_rate:.1f}% ({answer_matches}/{total})",
        "",
        "## Per-Question Results",
        "",
        "| ID | Question | Expected Page | Retrieved Pages | Retrieval | Answer Keywords |",
        "|---:|----------|:-------------:|-----------------|:---------:|:---------------:|",
        *rows,
        "",
    ]
    report_path.write_text("\n".join(report_lines), encoding="utf-8")

    print(f"Retrieval Hit Rate (top-{k}): {hit_rate:.1f}% ({retrieval_hits}/{total})")
    print(f"Answer Keyword Match Rate: {kw_rate:.1f}% ({answer_matches}/{total})")
    return hit_rate, kw_rate


if __name__ == "__main__":
    run_evaluation()
