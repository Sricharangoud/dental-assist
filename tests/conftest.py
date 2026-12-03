from datetime import date, timedelta
from decimal import Decimal
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db.models import Base, Claim
from app.db.session import get_db
from app.llm.base import LLMClient
from app.main import create_app
from app.rag.explainer import DenialExplainer
from app.rag.retriever import RetrievedChunk


class FakeRetriever:
    """Lightweight deterministic retriever for unit tests (no model download)."""

    chunk_count = 40

    def __init__(self, chunks: list[RetrievedChunk] | None = None) -> None:
        self._chunks = chunks if chunks is not None else [
            RetrievedChunk(
                chunk_id="01_missing_prior_authorization.md#0",
                source="01_missing_prior_authorization.md",
                category="Missing Authorization",
                text="Document: Missing Prior Authorization\nCategory: Missing Authorization\n## Root Cause\nPrior authorization missing.",
                score=0.86,
            ),
            RetrievedChunk(
                chunk_id="01_missing_prior_authorization.md#1",
                source="01_missing_prior_authorization.md",
                category="Missing Authorization",
                text="## Generic Next-Step Guidance\nVerify authorization in portal and submit corrected claim.",
                score=0.79,
            ),
        ]

    def retrieve(self, query: str, top_k: int = 4) -> list[RetrievedChunk]:
        return self._chunks[:top_k]


class MockLLMClient(LLMClient):
    """Mock LLM client returning queued responses for testing retries and validation."""

    def __init__(self, responses: list[str]) -> None:
        self.responses = list(responses)
        self.calls: list[tuple[str, str]] = []

    def generate_json(self, system_prompt: str, user_prompt: str) -> str:
        self.calls.append((system_prompt, user_prompt))
        if not self.responses:
            raise RuntimeError("No more mock responses queued")
        return self.responses.pop(0)


@pytest.fixture()
def db_session():
    """Provide an isolated in-memory SQLite session with synthetic test claims."""
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
    session = TestingSessionLocal()

    # Seed 6 weeks across 3 payers: Aetna & BlueCross ~10% denied, Cigna has 90% spike in week 5
    base_monday = date(2026, 9, 7)
    claims = []
    idx = 1
    for week in range(6):
        week_date = base_monday + timedelta(weeks=week)
        for payer in ["Aetna", "BlueCross", "Cigna"]:
            for i in range(10):
                is_denied = (i == 0)  # 10% baseline
                if payer == "Cigna" and week == 5:
                    is_denied = (i < 9)  # 90% anomaly spike
                claims.append(
                    Claim(
                        claim_number=f"TST-{idx:05d}",
                        payer=payer,
                        department="Radiology" if i % 2 == 0 else "Cardiology",
                        amount=Decimal("250.00"),
                        is_denied=is_denied,
                        denial_code="CARC 197" if is_denied else None,
                        denial_reason="Missing prior auth" if is_denied else None,
                        service_date=week_date + timedelta(days=i % 5),
                    )
                )
                idx += 1

    session.add_all(claims)
    session.commit()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def test_client(db_session):
    """FastAPI TestClient with mocked LLM, fake retriever, and in-memory DB."""
    fake_retriever = FakeRetriever()
    mock_llm = MockLLMClient(
        [
            '{"category": "Missing Authorization", "root_cause": "Prior authorization was absent.", '
            '"recommended_action": "Verify auth in portal and submit corrected claim.", '
            '"sources": ["01_missing_prior_authorization.md"]}'
        ]
    )
    explainer = DenialExplainer(
        retriever=fake_retriever,
        llm_client=mock_llm,
        top_k=4,
        confidence_threshold=0.35,
    )
    app = create_app(retriever=fake_retriever, explainer=explainer)
    app.dependency_overrides[get_db] = lambda: db_session
    return TestClient(app)
