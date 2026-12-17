
import json
import os
from pathlib import Path

import faiss
import numpy as np
import ollama

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent
DATA_FOLDER = ROOT / "data"
INDEX_FOLDER = ROOT / "faiss_index"

EMBED_MODEL = "nomic-embed-text"

CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200
BATCH_SIZE = 32


def split_text(text):
    chunks = []
    start = 0

    while start < len(text):
        end = start + CHUNK_SIZE

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = end - CHUNK_OVERLAP

    return chunks


def load_pdfs():

    documents = []

    DATA_FOLDER.mkdir(parents=True, exist_ok=True)

    for filename in os.listdir(DATA_FOLDER):

        if not filename.lower().endswith(".pdf"):
            continue

        path = DATA_FOLDER / filename

        print("Reading:", filename)

        reader = PdfReader(str(path))

        for page_number, page in enumerate(reader.pages, 1):

            text = page.extract_text() or ""

            for chunk in split_text(text):

                documents.append({
                    "text": chunk,
                    "source": filename,
                    "page": page_number
                })

    return documents


def create_embeddings(texts):

    result = ollama.embed(
        model=EMBED_MODEL,
        input=texts
    )

    return np.array(
        result["embeddings"],
        dtype=np.float32
    )


def main():

    INDEX_FOLDER.mkdir(parents=True, exist_ok=True)

    documents = load_pdfs()

    if not documents:
        pdf_files = list(DATA_FOLDER.glob("*.pdf"))
        if pdf_files:
            raise ValueError(
                "PDF files were found, but no selectable text was extracted. "
                "The existing index was left unchanged."
            )
        existing_index = INDEX_FOLDER / "insurance.index"
        if not existing_index.exists():
            print("No PDF documents found in data folder.")
            return
        previous = faiss.read_index(str(existing_index))
        index = faiss.IndexFlatIP(previous.d)
        print("No PDFs found. Clearing the previous index.")
    else:
        print("Total chunks:", len(documents))

        all_embeddings = []
        for i in range(0, len(documents), BATCH_SIZE):
            batch = documents[i:i + BATCH_SIZE]
            texts = [item["text"] for item in batch]
            embeddings = create_embeddings(texts)
            faiss.normalize_L2(embeddings)
            all_embeddings.append(embeddings)
            print(f"Embedded {min(i + BATCH_SIZE, len(documents))}/{len(documents)}")

        vectors = np.vstack(all_embeddings)
        index = faiss.IndexFlatIP(vectors.shape[1])
        index.add(vectors)

    index_path = INDEX_FOLDER / "insurance.index"
    metadata_path = INDEX_FOLDER / "metadata.json"
    temporary_index = INDEX_FOLDER / "insurance.index.tmp"
    temporary_metadata = INDEX_FOLDER / "metadata.json.tmp"
    try:
        faiss.write_index(index, str(temporary_index))
        with temporary_metadata.open("w", encoding="utf-8") as file:
            json.dump(documents, file, ensure_ascii=False, indent=2)
        os.replace(temporary_metadata, metadata_path)
        os.replace(temporary_index, index_path)
    finally:
        temporary_index.unlink(missing_ok=True)
        temporary_metadata.unlink(missing_ok=True)

    print("\nFAISS database created successfully!")
    print("Total vectors:", index.ntotal)


if __name__ == "__main__":
    main()
