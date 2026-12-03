"""Seed 2,000 synthetic healthcare claims into PostgreSQL/SQLite."""

import random
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import func
from app.db.models import Base, Claim
from app.db.session import SessionLocal, engine

PAYERS = [
    "Aetna",
    "BlueCross",
    "Cigna",
    "UnitedHealthcare",
    "Medicare",
    "Medicaid",
]

DEPARTMENTS = [
    "Cardiology",
    "Radiology",
    "Orthopedics",
    "Primary Care",
    "Oncology",
    "Dental Surgery",
]

DENIAL_CATALOG = [
    ("CARC 197", "Precertification/authorization/notification absent."),
    ("CARC 27", "Expenses incurred after coverage terminated."),
    ("CARC 31", "Patient cannot be identified as our insured."),
    ("CARC 18", "Exact duplicate claim/service."),
    ("CARC 29", "The time limit for filing has expired."),
    ("CARC 50", "Non-covered services because not deemed medically necessary."),
    ("CARC 4", "The procedure code is inconsistent with the modifier used."),
    ("CARC 97", "Payment adjusted because benefit for this service is included in another service."),
    ("CARC 16", "Claim/service lacks information or has submission/billing error."),
    ("CARC 96", "Non-covered charge(s) under patient benefit plan."),
    ("CARC 22", "Care may be covered by another payer per coordination of benefits."),
    ("CARC 11", "The diagnosis is inconsistent with the procedure."),
    ("CARC 242", "Services not provided by network/primary care providers."),
    ("CARC 119", "Benefit maximum for this time period or occurrence has been reached."),
    ("CARC 5", "The procedure code/type of bill is inconsistent with the place of service."),
    ("CARC 55", "Procedure/treatment is deemed experimental/investigational."),
    ("CARC 149", "Lifetime benefit maximum or waiting period not met."),
    ("CARC 185", "The rendering provider is not eligible to perform the service billed."),
    ("CARC 151", "Payment adjusted because submitted information does not support billed units."),
]


def seed_claims(total_claims: int = 2000, seed: int = 42, reset: bool = True) -> int:
    """Create tables and insert `total_claims` synthetic claim records."""
    Base.metadata.create_all(bind=engine)
    rng = random.Random(seed)
    start_date = date(2026, 9, 7)  # Monday

    with SessionLocal() as db:
        if reset:
            db.query(Claim).delete()
            db.commit()
        else:
            existing = db.query(func.count(Claim.id)).scalar() or 0
            if existing >= total_claims:
                return existing

        claims: list[Claim] = []
        for idx in range(1, total_claims + 1):
            week_offset = rng.randint(0, 11)
            day_offset = rng.randint(0, 6)
            service_dt = start_date + timedelta(weeks=week_offset, days=day_offset)

            payer = rng.choice(PAYERS)
            department = rng.choice(DEPARTMENTS)
            amount = Decimal(f"{rng.uniform(85.0, 4800.0):.2f}")

            # Baseline ~18% denial rate; inject realistic anomaly spike for Cigna in week 10
            denial_prob = 0.18
            if payer == "Cigna" and week_offset == 10:
                denial_prob = 0.78

            is_denied = rng.random() < denial_prob
            if is_denied:
                if payer == "Cigna" and week_offset == 10 and rng.random() < 0.7:
                    denial_code, denial_reason = DENIAL_CATALOG[0]  # CARC 197 spike
                else:
                    denial_code, denial_reason = rng.choice(DENIAL_CATALOG)
            else:
                denial_code, denial_reason = None, None

            claims.append(
                Claim(
                    claim_number=f"SYN-{idx:06d}",
                    payer=payer,
                    department=department,
                    amount=amount,
                    is_denied=is_denied,
                    denial_code=denial_code,
                    denial_reason=denial_reason,
                    service_date=service_dt,
                )
            )

        db.bulk_save_objects(claims)
        db.commit()
        return len(claims)


if __name__ == "__main__":
    inserted = seed_claims()
    print(f"Seeded {inserted} synthetic claims.")
