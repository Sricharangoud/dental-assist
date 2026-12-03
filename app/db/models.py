from datetime import date
from decimal import Decimal
from sqlalchemy import Boolean, Date, Integer, Numeric, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    """SQLAlchemy declarative base."""


class Claim(Base):
    """Synthetic healthcare claim record for denial analytics."""

    __tablename__ = "claims"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    claim_number: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    payer: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    department: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    is_denied: Mapped[bool] = mapped_column(Boolean, index=True, nullable=False, default=False)
    denial_code: Mapped[str | None] = mapped_column(String(32), index=True, nullable=True)
    denial_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    service_date: Mapped[date] = mapped_column(Date, index=True, nullable=False)
