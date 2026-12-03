"""Run RAG evaluation on eval/golden.json and write results to eval/results.md."""

import json
import re
import sys
import time
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from app.config import get_settings
from app.llm.base import LLMClient
from app.llm.factory import get_llm_client
from app.rag.explainer import DenialExplainer
from app.rag.retriever import VectorRetriever


class ContextGroundedMockLLM(LLMClient):
    """Deterministic fallback LLM for offline evals when LLM_API_KEY is not set."""

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        cat_match = re.search(r"Category:\s*(.+)", user_prompt)
        src_match = re.search(r"\[Source:\s*([^|\]]+)", user_prompt)
        category = cat_match.group(1).strip() if cat_match else "General"
        source = src_match.group(1).strip() if src_match else "unknown.md"
        return json.dumps(
            {
                "category": category,
                "root_cause": f"Grounded from retrieved context ({source}).",
                "recommended_action": "Follow the payer-specific next steps documented in the retrieved KB.",
                "sources": [source],
            }
        )


def run_evaluation() -> dict:
    cfg = get_settings()
    golden_path = ROOT_DIR / "eval" / "golden.json"
    cases = json.loads(golden_path.read_text(encoding="utf-8"))

    retriever = VectorRetriever(
        embedding_model=cfg.embedding_model,
        kb_dir=str(ROOT_DIR / cfg.kb_dir),
        index_dir=str(ROOT_DIR / cfg.faiss_index_dir),
    )
    chunk_count = retriever.load_or_build()

    use_live_llm = bool(cfg.llm_api_key and cfg.llm_api_key != "your_groq_api_key_here")
    llm_client = get_llm_client(cfg) if use_live_llm else ContextGroundedMockLLM()
    mode_label = f"Live Groq ({cfg.llm_model})" if use_live_llm else "Offline Context-Grounded Mock (no LLM_API_KEY)"

    explainer = DenialExplainer(
        retriever=retriever,
        llm_client=llm_client,
        top_k=cfg.rag_top_k,
        confidence_threshold=cfg.rag_confidence_threshold,
    )

    hits_at_4 = 0
    category_correct = 0
    latencies_ms: list[float] = []
    rows_md: list[str] = []

    for case in cases:
        query = f"Denial Code: {case['denial_code']}. Reason: {case['reason_text']}"
        t0 = time.perf_counter()
        retrieved = retriever.retrieve(query, top_k=4)
        response = explainer.explain(case["denial_code"], case["reason_text"])
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        latencies_ms.append(elapsed_ms)

        retrieved_sources = [c.source for c in retrieved]
        hit = case["expected_source"] in retrieved_sources
        cat_ok = response.category.strip().lower() == case["expected_category"].strip().lower()

        if hit:
            hits_at_4 += 1
        if cat_ok:
            category_correct += 1

        rows_md.append(
            f"| {case['id']} | `{case['denial_code']}` | {case['expected_category']} | "
            f"{response.category} | {'PASS' if cat_ok else 'FAIL'} | {'PASS' if hit else 'FAIL'} | {elapsed_ms:.1f} ms |"
        )

    total = len(cases)
    hit_rate = (hits_at_4 / total) * 100.0 if total else 0.0
    cat_acc = (category_correct / total) * 100.0 if total else 0.0
    avg_latency = sum(latencies_ms) / total if total else 0.0

    summary = {
        "total_cases": total,
        "kb_chunks": chunk_count,
        "category_accuracy": round(cat_acc, 2),
        "retrieval_hit_at_4": round(hit_rate, 2),
        "avg_latency_ms": round(avg_latency, 2),
        "mode": mode_label,
    }

    print("=== RCM Denial Insight Assistant — Evaluation Summary ===")
    print(f"Mode:              {mode_label}")
    print(f"Test Cases:        {total}")
    print(f"KB Chunks Indexed: {chunk_count}")
    print(f"Category Accuracy: {cat_acc:.2f}% ({category_correct}/{total})")
    print(f"Retrieval Hit@4:   {hit_rate:.2f}% ({hits_at_4}/{total})")
    print(f"Avg Latency:       {avg_latency:.2f} ms")

    results_md = [
        "# RAG Evaluation Results",
        "",
        f"- **Evaluation Mode:** {mode_label}",
        f"- **Test Cases:** {total}",
        f"- **KB Chunks Indexed:** {chunk_count}",
        f"- **Category Accuracy:** {cat_acc:.2f}% ({category_correct}/{total})",
        f"- **Retrieval Hit@4:** {hit_rate:.2f}% ({hits_at_4}/{total})",
        f"- **Average Latency:** {avg_latency:.2f} ms",
        "",
        "## Per-Case Breakdown",
        "",
        "| ID | Code | Expected Category | Predicted Category | Cat Match | Hit@4 | Latency |",
        "|---|---|---|---|---|---|---|",
        *rows_md,
        "",
    ]
    out_path = ROOT_DIR / "eval" / "results.md"
    out_path.write_text("\n".join(results_md), encoding="utf-8")
    print(f"Saved detailed results to {out_path}")
    return summary


if __name__ == "__main__":
    run_evaluation()
