import httpx
from groq import Groq

from backend.app.config import settings
from backend.app.vector_store import SearchResult

SYSTEM_PROMPT = (
    "You are a concise, helpful document Q&A assistant. "
    "Understand the meaning and intent of the user's question even if it uses different words or synonyms than the context "
    "(for example, 'salary' matches 'remuneration' or 'pay scale', 'deadline' matches 'last date'). "
    "Be brief and synthesize—never copy or list out the entire document. "
    "Keep answers to 3-5 short bullet points or 2-4 crisp sentences (under ~150 words) unless the user explicitly asks for exhaustive detail. "
    "Use ONLY the provided context. "
    'Only if the information is genuinely absent from the context, say "I could not find the answer in the provided documents." '
    "Do not make up information or use outside knowledge."
)


def build_prompt(question: str, contexts: list[SearchResult]) -> str:
    context_blocks = [
        f"[{c['filename']} | Page {c['page']}]\n{c['text']}"
        for c in contexts
    ]
    joined = "\n\n---\n\n".join(context_blocks)
    return f"Context:\n{joined}\n\nQuestion: {question}"


def generate_answer(prompt: str) -> str:
    if settings.groq_api_key.strip():
        client = Groq(api_key=settings.groq_api_key.strip())
        completion = client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            temperature=0.1,
        )
        return (completion.choices[0].message.content or "").strip()

    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    resp = httpx.post(
        url,
        json={
            "model": settings.ollama_model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            "stream": False,
        },
        timeout=60.0,
    )
    resp.raise_for_status()
    data = resp.json()
    return (data.get("message", {}).get("content") or "").strip()
