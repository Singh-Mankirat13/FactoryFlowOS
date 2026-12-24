import hashlib
import math
import re

import httpx

from app.core.config import settings

_TOKEN_RE = re.compile(r"[a-z0-9]{2,}")


def local_deterministic_embedding(text: str, dims: int = settings.EMBEDDING_DIMENSIONS) -> list[float]:
    """L2-normalized signed feature-hashing vector over word unigrams + bigrams for offline pgvector search."""
    vec = [0.0] * dims
    tokens = _TOKEN_RE.findall(text.lower())
    if not tokens:
        vec[0] = 1.0
        return vec

    features = list(tokens) + [f"{tokens[i]}_{tokens[i + 1]}" for i in range(len(tokens) - 1)]
    for feat in features:
        digest = hashlib.sha256(feat.encode("utf-8")).digest()
        idx = int.from_bytes(digest[:4], "big") % dims
        sign = 1.0 if digest[4] % 2 == 0 else -1.0
        weight = 1.5 if "_" in feat else 1.0
        vec[idx] += sign * weight

    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]


def _fit_dimensions(vector: list[float], target_dims: int = settings.EMBEDDING_DIMENSIONS) -> list[float]:
    """Ensure provider vectors match the configured pgvector column dimension cleanly."""
    if len(vector) == target_dims:
        return vector
    if len(vector) > target_dims:
        sliced = vector[:target_dims]
        norm = math.sqrt(sum(v * v for v in sliced)) or 1.0
        return [v / norm for v in sliced]
    return vector + [0.0] * (target_dims - len(vector))


def generate_embeddings(texts: list[str]) -> tuple[list[list[float]], str]:
    """Generate dense embeddings via configured provider, returning (vectors, provider_label)."""
    provider = settings.EMBEDDING_PROVIDER.lower().strip()
    if not texts:
        return [], provider

    if provider == "openai":
        if not settings.OPENAI_API_KEY:
            raise RuntimeError("EMBEDDING_PROVIDER=openai requires OPENAI_API_KEY in environment.")
        resp = httpx.post(
            f"{settings.OPENAI_BASE_URL.rstrip('/')}/embeddings",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"model": settings.EMBEDDING_MODEL, "input": texts},
            timeout=30.0,
        )
        resp.raise_for_status()
        data = resp.json()["data"]
        vectors = [_fit_dimensions(item["embedding"]) for item in sorted(data, key=lambda d: d["index"])]
        return vectors, "openai"

    if provider == "gemini":
        if not settings.GEMINI_API_KEY:
            raise RuntimeError("EMBEDDING_PROVIDER=gemini requires GEMINI_API_KEY in environment.")
        vectors: list[list[float]] = []
        for txt in texts:
            resp = httpx.post(
                f"https://generativelanguage.googleapis.com/v1beta/models/text-embedding-004:embedContent?key={settings.GEMINI_API_KEY}",
                json={"content": {"parts": [{"text": txt}]}},
                timeout=30.0,
            )
            resp.raise_for_status()
            vectors.append(_fit_dimensions(resp.json()["embedding"]["values"]))
        return vectors, "gemini"

    if provider == "ollama":
        vectors = []
        for txt in texts:
            resp = httpx.post(
                f"{settings.OLLAMA_BASE_URL.rstrip('/')}/api/embeddings",
                json={"model": settings.OLLAMA_MODEL, "prompt": txt},
                timeout=30.0,
            )
            resp.raise_for_status()
            vectors.append(_fit_dimensions(resp.json()["embedding"]))
        return vectors, "ollama"

    return [local_deterministic_embedding(txt) for txt in texts], "local_deterministic"
