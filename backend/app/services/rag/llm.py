from dataclasses import dataclass

import httpx

from app.core.config import settings

SYSTEM_RAG_PROMPT = (
    "You are the FactoryFlow OS Automotive Manufacturing Knowledge Assistant. "
    "Answer strictly and exclusively from the provided authorized workshop document excerpts. "
    "Cite document filenames and section labels inline. "
    "If the provided excerpts do not contain the answer, state clearly that the manuals lack sufficient evidence — never fabricate numbers, torque specs, or procedures."
)


@dataclass
class GeneratedAnswer:
    answer: str
    mode: str  # "openai" | "gemini" | "ollama" | "retrieval_fallback" | "provider_error"


def build_context_block(chunks: list[dict]) -> str:
    """Format retrieved chunks with explicit source labels for grounded prompting."""
    blocks = []
    for idx, ch in enumerate(chunks, start=1):
        blocks.append(
            f"[Source {idx}: {ch['filename']} | {ch['section_label']} | similarity={ch['similarity']:.2f}]\n"
            f"{ch['content']}"
        )
    return "\n\n---\n\n".join(blocks)


def generate_grounded_answer(question: str, retrieved_chunks: list[dict]) -> GeneratedAnswer:
    """Send grounded workshop context and user question to the configured LLM provider."""
    if not retrieved_chunks:
        return GeneratedAnswer(
            answer=(
                "No authorized workshop documents matched your query with sufficient confidence. "
                "Please upload relevant SOPs or refine your technical terms."
            ),
            mode="retrieval_fallback",
        )

    context_text = build_context_block(retrieved_chunks)
    provider = settings.LLM_PROVIDER.lower().strip()

    user_prompt = (
        f"Workshop Question:\n{question}\n\n"
        f"Authorized Document Excerpts:\n{context_text}\n\n"
        "Provide a concise, accurate engineering response citing the exact source filenames above."
    )

    if provider == "openai" and settings.OPENAI_API_KEY:
        try:
            resp = httpx.post(
                f"{settings.OPENAI_BASE_URL.rstrip('/')}/chat/completions",
                headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
                json={
                    "model": settings.LLM_MODEL,
                    "temperature": 0.1,
                    "messages": [
                        {"role": "system", "content": SYSTEM_RAG_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=30.0,
            )
            resp.raise_for_status()
            text = resp.json()["choices"][0]["message"]["content"].strip()
            return GeneratedAnswer(answer=text, mode="openai")
        except Exception as exc:
            return _fallback_with_error(retrieved_chunks, f"OpenAI provider error: {exc}")

    if provider == "gemini" and settings.GEMINI_API_KEY:
        try:
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent?key={settings.GEMINI_API_KEY}",
                json={
                    "systemInstruction": {"parts": [{"text": SYSTEM_RAG_PROMPT}]},
                    "contents": [{"parts": [{"text": user_prompt}]}],
                    "generationConfig": {"temperature": 0.1},
                },
                timeout=30.0,
            )
            resp.raise_for_status()
            text = resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
            return GeneratedAnswer(answer=text, mode="gemini")
        except Exception as exc:
            return _fallback_with_error(retrieved_chunks, f"Gemini provider error: {exc}")

    if provider == "ollama":
        try:
            resp = httpx.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/chat",
                json={
                    "model": settings.OLLAMA_MODEL,
                    "stream": False,
                    "messages": [
                        {"role": "system", "content": SYSTEM_RAG_PROMPT},
                        {"role": "user", "content": user_prompt},
                    ],
                },
                timeout=30.0,
            )
            resp.raise_for_status()
            text = resp.json()["message"]["content"].strip()
            return GeneratedAnswer(answer=text, mode="ollama")
        except Exception as exc:
            return _fallback_with_error(retrieved_chunks, f"Ollama provider error: {exc}")

    # Honest, unfabricated retrieval fallback when no external LLM key is configured
    top = retrieved_chunks[0]
    summary = (
        f"Retrieved {len(retrieved_chunks)} authorized source excerpt(s) led by "
        f"{top['filename']} ({top['section_label']}): {top['content']}\n\n"
        "[Note: Generative LLM synthesis is disabled because no external LLM API key/server "
        "is configured in .env (LLM_PROVIDER="
        f"'{settings.LLM_PROVIDER}').]"
    )
    return GeneratedAnswer(answer=summary, mode="retrieval_fallback")


def _fallback_with_error(retrieved_chunks: list[dict], error_detail: str) -> GeneratedAnswer:
    top = retrieved_chunks[0]
    return GeneratedAnswer(
        answer=(
            f"External LLM generation failed ({error_detail}). Showing verified retrieved excerpt from "
            f"{top['filename']} ({top['section_label']}): {top['content']}"
        ),
        mode="provider_error",
    )
