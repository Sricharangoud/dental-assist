from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.analytics.queries import get_denial_rates, get_payer_anomalies
from app.config import Settings, get_settings
from app.db.models import Base
from app.db.session import engine, get_db
from app.llm.base import LLMError
from app.llm.factory import get_llm_client
from app.rag.explainer import DenialExplainer
from app.rag.retriever import VectorRetriever
from app.schemas import DenialRateRow, ExplainRequest, ExplainResponse, HealthResponse, PayerAnomalyRow


def create_app(
    settings: Optional[Settings] = None,
    retriever: Optional[VectorRetriever] = None,
    explainer: Optional[DenialExplainer] = None,
) -> FastAPI:
    """Create and configure the FastAPI application."""
    cfg = settings or get_settings()

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        Base.metadata.create_all(bind=engine)
        if getattr(application.state, "retriever", None) is None:
            vec_retriever = VectorRetriever(
                embedding_model=cfg.embedding_model,
                kb_dir=cfg.kb_dir,
                index_dir=cfg.faiss_index_dir,
            )
            vec_retriever.load_or_build()
            application.state.retriever = vec_retriever
        yield

    application = FastAPI(
        title="RCM Denial Insight Assistant",
        description="RAG-powered healthcare claim denial explanation and analytics API (synthetic data only).",
        version="1.0.0",
        lifespan=lifespan,
    )

    if retriever is not None:
        application.state.retriever = retriever
    if explainer is not None:
        application.state.explainer = explainer

    def get_explainer() -> DenialExplainer:
        cached = getattr(application.state, "explainer", None)
        if cached is not None:
            return cached
        vec_retriever = getattr(application.state, "retriever", None)
        if vec_retriever is None:
            vec_retriever = VectorRetriever(
                embedding_model=cfg.embedding_model,
                kb_dir=cfg.kb_dir,
                index_dir=cfg.faiss_index_dir,
            )
            vec_retriever.load_or_build()
            application.state.retriever = vec_retriever
        llm_client = get_llm_client(cfg)
        return DenialExplainer(
            retriever=vec_retriever,
            llm_client=llm_client,
            top_k=cfg.rag_top_k,
            confidence_threshold=cfg.rag_confidence_threshold,
        )

    @application.get("/health", response_model=HealthResponse, tags=["system"])
    def health_check(db: Session = Depends(get_db)) -> HealthResponse:
        db_status = "ok"
        try:
            db.execute(text("SELECT 1"))
        except Exception as exc:
            db_status = f"error: {exc}"

        vec_retriever = getattr(application.state, "retriever", None)
        kb_chunks = vec_retriever.chunk_count if vec_retriever is not None else 0
        return HealthResponse(
            status="ok" if db_status == "ok" else "degraded",
            database=db_status,
            kb_chunks=kb_chunks,
            llm_provider=cfg.llm_provider,
        )

    @application.post("/explain", response_model=ExplainResponse, tags=["rag"])
    def explain_denial(payload: ExplainRequest) -> ExplainResponse:
        try:
            service = get_explainer()
            return service.explain(payload.denial_code, payload.reason_text)
        except LLMError as exc:
            raise HTTPException(status_code=503, detail=str(exc)) from exc

    @application.get("/analytics/denial-rates", response_model=list[DenialRateRow], tags=["analytics"])
    def denial_rates(
        payer: Optional[str] = Query(default=None),
        department: Optional[str] = Query(default=None),
        limit: int = Query(default=200, ge=1, le=1000),
        db: Session = Depends(get_db),
    ) -> list[DenialRateRow]:
        return get_denial_rates(db=db, payer=payer, department=department, limit=limit)

    @application.get("/anomalies", response_model=list[PayerAnomalyRow], tags=["analytics"])
    def anomalies(db: Session = Depends(get_db)) -> list[PayerAnomalyRow]:
        return get_payer_anomalies(db=db)

    static_dir = Path(__file__).resolve().parent.parent / "frontend"
    if static_dir.exists():
        application.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

        @application.get("/", include_in_schema=False)
        def serve_index():
            index_file = static_dir / "index.html"
            if index_file.exists():
                return FileResponse(str(index_file))
            raise HTTPException(status_code=404, detail="Frontend not found")

    return application


app = create_app()
