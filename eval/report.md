# Evaluation Report

## Summary
- **Dataset:** `sample_guide.pdf` (20 questions)
- **Chunk Size / Overlap:** 500 / 50 tokens
- **Top-k:** 5
- **LLM Model:** `openai/gpt-oss-20b`
- **Retrieval Hit Rate (top-5):** 100.0% (20/20)
- **Answer Keyword Match Rate:** 90.0% (18/20)

## Per-Question Results

| ID | Question | Expected Page | Retrieved Pages | Retrieval | Answer Keywords |
|---:|----------|:-------------:|-----------------|:---------:|:---------------:|
| 1 | What backend web framework does DocChat use? | p.1 | [1, 3, 5, 4, 2] | PASS | PASS |
| 2 | Which library is used to extract text per page from PDFs? | p.1 | [1, 5, 2, 4, 3] | PASS | PASS |
| 3 | What is the chunk size and overlap used when splitting documents? | p.1 | [1, 4, 5, 2, 3] | PASS | PASS |
| 4 | Which frontend library is used in DocChat? | p.1 | [1, 2, 3, 4, 5] | PASS | PASS |
| 5 | Which sentence-transformers model is used for local embeddings? | p.2 | [2, 1, 5, 3, 4] | PASS | FAIL |
| 6 | Where is the persistent FAISS vector index stored? | p.2 | [2, 3, 4, 5, 1] | PASS | PASS |
| 7 | What happens to the FAISS index when a document is deleted? | p.2 | [2, 1, 5, 4, 3] | PASS | PASS |
| 8 | Which vector database or library stores the sentence embeddings? | p.2 | [2, 1, 5, 3, 4] | PASS | PASS |
| 9 | What local LLM service does DocChat fall back to if GROQ_API_KEY is not configured? | p.3 | [3, 4, 1, 2, 5] | PASS | PASS |
| 10 | On which port does local Ollama run? | p.3 | [3, 4, 1, 5, 2] | PASS | PASS |
| 11 | Which cloud LLM provider is used for answer generation? | p.3 | [3, 5, 1, 2, 4] | PASS | PASS |
| 12 | How are relevant chunks selected before calling the LLM? | p.3 | [3, 5, 2, 4, 1] | PASS | FAIL |
| 13 | What is the maximum allowed PDF file size for uploads? | p.4 | [4, 1, 5, 3, 2] | PASS | PASS |
| 14 | Where are secrets like GROQ_API_KEY loaded from? | p.4 | [3, 4, 5, 2, 1] | PASS | PASS |
| 15 | Are API secrets ever hardcoded in the source code? | p.4 | [4, 3, 2, 1, 5] | PASS | PASS |
| 16 | What file format is accepted for document uploads? | p.4 | [4, 1, 2, 5, 3] | PASS | PASS |
| 17 | How many questions are included in the evaluation suite? | p.5 | [5, 1, 3, 2, 4] | PASS | PASS |
| 18 | What is the target retrieval hit rate for the evaluation suite? | p.5 | [5, 2, 3, 1, 4] | PASS | PASS |
| 19 | What caching mechanism is used for repeated queries? | p.5 | [3, 5, 2, 1, 4] | PASS | PASS |
| 20 | What two things are each evaluation question checked against? | p.5 | [5, 3, 1, 2, 4] | PASS | PASS |
