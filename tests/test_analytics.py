from datetime import date
from decimal import Decimal
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.analytics.queries import get_denial_rates, get_payer_anomalies
from app.db.models import Base, Claim


def test_get_denial_rates_returns_aggregated_rows(db_session):
    rows = get_denial_rates(db_session)
    assert len(rows) > 0
    assert all(0.0 <= r.denial_rate <= 1.0 for r in rows)


def test_get_denial_rates_filters_by_payer_and_department(db_session):
    rows = get_denial_rates(db_session, payer="Aetna", department="Radiology")
    assert len(rows) > 0
    assert all(r.payer == "Aetna" and r.department == "Radiology" for r in rows)


def test_get_payer_anomalies_flags_spike(db_session):
    anomalies = get_payer_anomalies(db_session)
    assert len(anomalies) == 1
    flagged = anomalies[0]
    assert flagged.payer == "Cigna"
    assert flagged.weekly_denial_rate > flagged.threshold
    assert flagged.z_score > 2.0


def test_get_payer_anomalies_empty_when_uniform():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    with Session() as db:
        for i in range(20):
            db.add(
                Claim(
                    claim_number=f"U-{i}",
                    payer="Aetna" if i % 2 == 0 else "Cigna",
                    department="Cardiology",
                    amount=Decimal("100.00"),
                    is_denied=(i % 5 == 0),
                    service_date=date(2026, 9, 7 if i < 10 else 14),
                )
            )
        db.commit()
        assert get_payer_anomalies(db) == []
