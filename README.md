# INSUREAI — Intelligent Insurance Assistant

INSUREAI is a Streamlit application for exploring insurance topics and asking questions about local PDF documents. Its chat uses Ollama embeddings, FAISS similarity search, and an Ollama language model to retrieve relevant passages and show their source files and page numbers.

> **Important:** The app provides general information, not financial or insurance advice. Calculator results are illustrative. Claims are not submitted or tracked, and the subscription prices shown are demo values—not live offers or online database prices. There is no checkout or payment integration.

## Features

- Responsive dashboard with original, locally bundled insurance illustrations.
- Insurance guides for life, car, bike, commercial motor, health, and travel.
- Document-grounded chat with expandable PDF excerpts and page references.
- PDF upload, removal, and FAISS index rebuild tools.
- Policy comparison that shows indexed excerpts and flags information not found.
- Claims guides and document checklists; no connection to insurer claim systems.
- Illustrative coverage and premium-planning calculators.
- Monthly/yearly subscription-plan preview with clearly labeled demo prices.
- Session-only chat history.

## Requirements

- Python 3.10 or later.
- [Ollama](https://ollama.com/) installed and running locally.
- Ollama models `llama3.2` and `nomic-embed-text`.

Python dependencies are listed in [`requirements.txt`](requirements.txt).

## Run locally

From the project directory, create and activate a virtual environment, then install the dependencies:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

In another terminal, start Ollama if it is not already running and download the required models:

```bash
ollama serve
ollama pull llama3.2
ollama pull nomic-embed-text
```

Start the app:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, usually <http://localhost:8501>.

### Windows PowerShell

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
ollama pull llama3.2
ollama pull nomic-embed-text
streamlit run app.py
```

If Ollama is not already running as a service, start `ollama serve` in a separate terminal.

## PDF knowledge base

The app reads PDFs from `data/` and stores its vector index and chunk metadata in `faiss_index/`. This project includes a sample PDF and an existing FAISS index.

To rebuild the index from all PDFs in `data/`:

```bash
python3 ingest.py
```

Ollama must be running and `nomic-embed-text` must be installed. You can also upload or remove PDFs from **Insurance Knowledge Base** in the app, then use **Rebuild FAISS index**. Rebuild the index after adding or removing files so search results match the current PDFs.

PDFs need selectable text. Scanned documents without a text layer are not OCR-processed.

## Project structure

```text
.
├── app.py                       # Streamlit UI and navigation
├── rag_engine.py                # Ollama embeddings, FAISS retrieval, answer generation
├── ingest.py                    # PDF extraction and FAISS index creation
├── insurance_calculators.py     # Illustrative planning calculations
├── requirements.txt
├── assets/
│   └── illustrations/           # Original local SVG illustrations
├── data/                        # Source PDFs
└── faiss_index/                 # FAISS index and chunk metadata
```

## Pricing and integrations

The **Pricing Plans** page currently uses clearly labeled illustrative INR amounts:

- Essential: ₹499 monthly or ₹4,990 yearly.
- Professional: ₹1,499 monthly or ₹14,990 yearly.

These are static demo values. No online pricing API/database, payment processor, tax calculation, or plan-based access control is configured. Do not treat the displayed values as approved or purchasable prices.

The app also has no insurer integration. It cannot provide live insurer quotes, submit claims, or retrieve claim statuses.

## Privacy and Git

Uploaded PDFs are stored in the local `data/` directory, and the FAISS index is stored in `faiss_index/`. Chat history is held in the Streamlit session and is not an insurer record. Before pushing to Git, review the PDFs and index files and only commit documents you are authorized to share. Never commit credentials or confidential policy documents.
