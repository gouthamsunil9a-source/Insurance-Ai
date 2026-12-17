"""Local Ollama + FAISS retrieval and answer generation."""

from __future__ import annotations

import json
from collections.abc import Iterator
from pathlib import Path
from typing import Any

import faiss
import numpy as np
import ollama


ROOT = Path(__file__).resolve().parent
LLM_MODEL = "llama3.2"
EMBED_MODEL = "nomic-embed-text"
INDEX_PATH = ROOT / "faiss_index" / "insurance.index"
META_PATH = ROOT / "faiss_index" / "metadata.json"
TOP_K = 5
MAX_CONTEXT_DOCUMENTS = 3


def load_database() -> tuple[Any, list[dict[str, Any]] | None]:
    """Load the existing FAISS index and its matching chunk metadata."""
    if not INDEX_PATH.exists():
        print("FAISS database not found. Run python3 ingest.py first.")
        return None, None
    if not META_PATH.exists():
        raise FileNotFoundError(f"FAISS metadata file not found: {META_PATH}")

    index = faiss.read_index(str(INDEX_PATH))
    with META_PATH.open("r", encoding="utf-8") as file:
        metadata = json.load(file)
    if not isinstance(metadata, list):
        raise ValueError("FAISS metadata must contain a JSON list.")
    if index.ntotal != len(metadata):
        raise ValueError(
            f"FAISS index contains {index.ntotal} vectors but metadata contains "
            f"{len(metadata)} chunks. Rebuild the index."
        )
    return index, metadata


def retrieve_documents(
    question: str, index: Any, metadata: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Find relevant passages using the configured Ollama embedding model."""
    if not question.strip():
        return []
    if index is None or index.ntotal == 0:
        return []

    result = ollama.embed(model=EMBED_MODEL, input=question)
    vector = np.asarray([result["embeddings"][0]], dtype=np.float32)
    faiss.normalize_L2(vector)
    scores, indices = index.search(vector, min(TOP_K, index.ntotal))

    documents = []
    for score, idx in zip(scores[0], indices[0]):
        if idx < 0 or score < 0.20:
            continue
        if idx >= len(metadata):
            raise ValueError("FAISS result has no matching metadata. Rebuild the index.")
        documents.append(metadata[idx])
    return documents


def _answer_messages(
    question: str, documents: list[dict[str, Any]]
) -> list[dict[str, str]]:
    context = "\n\n".join(
        f"--- RETRIEVED PDF SOURCE: {doc['source']} | PDF page {doc['page']} ---\n"
        f"{doc['text']}"
        for doc in documents
    )
    return [
        {
            "role": "system",
            "content": (
                "You are an Indian insurance chatbot. Answer using only the "
                "provided document context. Never invent premiums, coverage or "
                "claim decisions. Explain when information is unavailable. "
                "Keep answers under 35 words with no more than 3 short bullets. "
                "Skip preambles. The app displays source filenames and page "
                "numbers separately; do not repeat them in the answer."
            ),
        },
        {
            "role": "user",
            "content": (
                f"Insurance documents:\n{context}\n\n"
                f"Customer question:\n{question}\n\nAnswer using the documents."
            ),
        },
    ]


def stream_answer(question: str, documents: list[dict[str, Any]]) -> Iterator[str]:
    """Yield generated answer text as soon as Ollama produces each token."""
    if not documents:
        yield "Sorry, I couldn't find this information in the insurance database."
        return

    response = ollama.chat(
        model=LLM_MODEL,
        messages=_answer_messages(question, documents[:MAX_CONTEXT_DOCUMENTS]),
        stream=True,
        options={"temperature": 0.2, "num_ctx": 1536, "num_predict": 80},
        keep_alive="10m",
    )
    for chunk in response:
        message = chunk.get("message", {}) if isinstance(chunk, dict) else chunk.message
        content = message.get("content", "") if isinstance(message, dict) else message.content
        if content:
            yield content


def generate_answer(question: str, documents: list[dict[str, Any]]) -> str:
    """Generate an insurance answer grounded in retrieved PDF passages."""
    return "".join(stream_answer(question, documents))
