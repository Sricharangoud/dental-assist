# RCM Denial Insight Assistant

An end-to-end Healthcare Revenue Cycle Management (RCM) Denial Insight Assistant that explains claim denials using Retrieval-Augmented Generation (RAG) and detects anomalous weekly payer denial spikes via SQL analytics.

> **Disclaimer:** This project uses **100% synthetic data only**. No real patient data (PHI/PII) is used anywhere in the knowledge base, database, or evaluation suite.

---

## Problem Statement

Healthcare billing teams lose significant revenue and staff time manually researching claim denial codes (CARC/RARC) across fragmented payer policies and spotting sudden payer-specific denial spikes. This assistant automates:
1. **Denial Explanation & Next Steps (RAG):** Retrieves top-4 relevant operational guidance chunks from a curated RCM knowledge base and generates strict, schema-validated JSON explanations (`category`, `root_cause`, `recommended_action`, `sources`) with a confidence gate (`needs human review` on low retrieval confidence).
2. **Weekly Denial Analytics & Anomaly Detection (SQL):** Aggregates weekly denial rates by payer and department using SQL CTEs and window functions, and flags payer-weeks whose denial rate exceeds `mean + 2 * std`.

---

## Architecture

```mermaid
flowchart LR
    UI["React / HTML Frontend"] --> API["FastAPI App"]
    API -->|POST /explain| RAG["DenialExplainer + Safety Gate"]
    RAG -->|Top-4 Cosine Search| FAISS["FAISS + all-MiniLM-L6-v2"]
    FAISS --> KB["20 Synthetic KB Docs (data/kb)"]
    RAG -->|Swappable LLMClient| Groq["Groq API (llama-3.1-8b-instant)"]
    API -->|GET /analytics/denial-rates & /anomalies| SQL["SQL CTEs & Window Functions"]
    SQL --> DB["PostgreSQL / SQLite (2,000 Synthetic Claims)"]
```

---

## Setup & Local Run

1. **Clone & create virtual environment**
   ```bash
   python -m venv .venv
   source .venv/bin/activate  # Windows: .venv\Scripts\activate
   pip install -r requirements.txt
   ```

2. **Configure environment**
   ```bash
   cp .env.example .env
   # Set DATABASE_URL (PostgreSQL or SQLite) and LLM_API_KEY (Groq API key)
   ```

3. **Seed 2,000 synthetic claims**
   ```bash
   python scripts/seed_claims.py
   ```

4. **Run the API & Frontend**
   ```bash
   uvicorn app.main:app --reload --port 8000
   ```
   Open `http://localhost:8000` in your browser, or `http://localhost:8000/docs` for Swagger UI.

---

## API Examples

### Health Check
```bash
curl http://localhost:8000/health
```

### Explain a Claim Denial
```bash
curl -X POST http://localhost:8000/explain \
  -H "Content-Type: application/json" \
  -d '{"denial_code": "CARC 197", "reason_text": "Precertification/authorization/notification absent for outpatient MRI."}'
```

### Weekly Denial Rates
```bash
curl "http://localhost:8000/analytics/denial-rates?payer=Cigna&limit=10"
```

### Payer Anomalies (`> mean + 2 * std`)
```bash
curl http://localhost:8000/anomalies
```

---

## Evaluation Results

Evaluated on 40 hand-written test cases in [`eval/golden.json`](eval/golden.json) using [`eval/run_eval.py`](eval/run_eval.py). Full per-case breakdown is saved in [`eval/results.md`](eval/results.md).

| Metric | Value |
|---|---|
| KB Documents | 20 (40 indexed chunks) |
| Synthetic Claims Seeded | 2,000 |
| Golden Eval Cases | 40 |
| Category Accuracy | 95.00% (38/40) — Offline Context-Grounded Mock (no `LLM_API_KEY`) |
| Retrieval Hit@4 | 97.50% (39/40) |
| Avg Latency | 172.18 ms |
| Pytest Suite | 20 passed |

---

## Limitations

- **Synthetic Data Only:** All 20 KB documents and 2,000 claims are synthetically generated; real-world payer contracts, LCD/NCD nuances, and EDI 835 nuances are not represented.
- **Generic Guidance:** Next-step recommendations are operational templates, not legal or payer-contractual advice.
- **Single-Node FAISS:** In-memory `IndexFlatIP` is ideal for small-to-medium KBs (<100k chunks) but would need `pgvector` or a managed vector DB for multi-tenant scale.

---

## Decision Log (4 Trade-offs)

1. **FAISS `IndexFlatIP` + `all-MiniLM-L6-v2` vs. Managed Vector DB:** Chose local FAISS + MiniLM to eliminate external vector-DB network latency and cost for a 20-doc KB, trading off horizontal multi-node sharding.
2. **Swappable `LLMClient` Interface + Groq `llama-3.1-8b-instant`:** Abstracted the LLM behind `LLMClient.generate_json()` so providers can be swapped via `LLM_PROVIDER` without touching RAG or API code; chose Groq 8B for sub-second inference over larger, higher-latency models.
3. **Confidence Gate (`< 0.35` -> `"needs human review"`) + Strict Pydantic Retries:** Prioritized precision and safety over forced generation—low-similarity queries short-circuit before calling the LLM, and malformed JSON triggers up to 2 corrective retries.
4. **Dialect-Aware SQL CTEs & Window Functions:** Implemented PostgreSQL-native `DATE_TRUNC` + `STDDEV_SAMP() OVER ()` alongside SQLite-compatible CTE + window queries so the full analytics stack runs identically in CI/local SQLite and production PostgreSQL.
