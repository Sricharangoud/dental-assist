import math
from datetime import date
from typing import List, Optional

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.schemas import DenialRateRow, PayerAnomalyRow


def _is_postgres(db: Session) -> bool:
    bind = db.get_bind()
    return bind is not None and bind.dialect.name == "postgresql"


def _parse_date(value: object) -> date:
    if isinstance(value, date):
        return value
    return date.fromisoformat(str(value)[:10])


def get_denial_rates(
    db: Session,
    payer: Optional[str] = None,
    department: Optional[str] = None,
    limit: int = 200,
) -> List[DenialRateRow]:
    """Query weekly denial rates by payer and department using a CTE and window function."""
    week_expr = (
        "DATE_TRUNC('week', service_date)::date"
        if _is_postgres(db)
        else "date(service_date, 'weekday 1', '-7 days')"
    )

    filters = []
    params: dict[str, object] = {"limit": limit}
    if payer:
        filters.append("payer = :payer")
        params["payer"] = payer
    if department:
        filters.append("department = :department")
        params["department"] = department

    where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

    sql = text(
        f"""
        WITH weekly_agg AS (
            SELECT
                payer,
                department,
                {week_expr} AS week_start,
                COUNT(*) AS total_claims,
                SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS denied_claims
            FROM claims
            {where_clause}
            GROUP BY payer, department, {week_expr}
        ),
        with_rates AS (
            SELECT
                payer,
                department,
                week_start,
                total_claims,
                denied_claims,
                CAST(denied_claims AS FLOAT) / NULLIF(total_claims, 0) AS denial_rate,
                AVG(CAST(denied_claims AS FLOAT) / NULLIF(total_claims, 0)) OVER (PARTITION BY payer) AS payer_avg_rate
            FROM weekly_agg
        )
        SELECT
            payer,
            department,
            week_start,
            total_claims,
            denied_claims,
            ROUND(CAST(denial_rate AS NUMERIC), 4) AS denial_rate
        FROM with_rates
        ORDER BY week_start DESC, denial_rate DESC, payer ASC
        LIMIT :limit
        """
    )

    if not _is_postgres(db):
        sql = text(
            f"""
            WITH weekly_agg AS (
                SELECT
                    payer,
                    department,
                    {week_expr} AS week_start,
                    COUNT(*) AS total_claims,
                    SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS denied_claims
                FROM claims
                {where_clause}
                GROUP BY payer, department, {week_expr}
            ),
            with_rates AS (
                SELECT
                    payer,
                    department,
                    week_start,
                    total_claims,
                    denied_claims,
                    CAST(denied_claims AS REAL) / NULLIF(total_claims, 0) AS denial_rate,
                    AVG(CAST(denied_claims AS REAL) / NULLIF(total_claims, 0)) OVER (PARTITION BY payer) AS payer_avg_rate
                FROM weekly_agg
            )
            SELECT
                payer,
                department,
                week_start,
                total_claims,
                denied_claims,
                ROUND(denial_rate, 4) AS denial_rate
            FROM with_rates
            ORDER BY week_start DESC, denial_rate DESC, payer ASC
            LIMIT :limit
            """
        )

    rows = db.execute(sql, params).mappings().all()
    return [
        DenialRateRow(
            payer=row["payer"],
            department=row["department"],
            week_start=_parse_date(row["week_start"]),
            total_claims=int(row["total_claims"]),
            denied_claims=int(row["denied_claims"]),
            denial_rate=float(row["denial_rate"] or 0.0),
        )
        for row in rows
    ]


def get_payer_anomalies(db: Session) -> List[PayerAnomalyRow]:
    """Flag payers whose weekly denial rate exceeds mean + 2 * std using CTEs & window functions."""
    if _is_postgres(db):
        sql = text(
            """
            WITH payer_weekly AS (
                SELECT
                    payer,
                    DATE_TRUNC('week', service_date)::date AS week_start,
                    COUNT(*) AS total_claims,
                    SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS denied_claims,
                    CAST(SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS DOUBLE PRECISION)
                        / NULLIF(COUNT(*), 0) AS weekly_denial_rate
                FROM claims
                GROUP BY payer, DATE_TRUNC('week', service_date)::date
            ),
            stats AS (
                SELECT
                    payer,
                    week_start,
                    total_claims,
                    denied_claims,
                    weekly_denial_rate,
                    AVG(weekly_denial_rate) OVER () AS mean_denial_rate,
                    COALESCE(STDDEV_SAMP(weekly_denial_rate) OVER (), 0.0) AS std_denial_rate
                FROM payer_weekly
            )
            SELECT
                payer,
                week_start,
                total_claims,
                denied_claims,
                weekly_denial_rate,
                mean_denial_rate,
                std_denial_rate,
                (mean_denial_rate + 2.0 * std_denial_rate) AS threshold
            FROM stats
            WHERE std_denial_rate > 0
              AND weekly_denial_rate > (mean_denial_rate + 2.0 * std_denial_rate)
            ORDER BY weekly_denial_rate DESC, week_start DESC
            """
        )
        rows = db.execute(sql).mappings().all()
        results: List[PayerAnomalyRow] = []
        for r in rows:
            std = float(r["std_denial_rate"])
            mean = float(r["mean_denial_rate"])
            rate = float(r["weekly_denial_rate"])
            results.append(
                PayerAnomalyRow(
                    payer=r["payer"],
                    week_start=_parse_date(r["week_start"]),
                    total_claims=int(r["total_claims"]),
                    denied_claims=int(r["denied_claims"]),
                    weekly_denial_rate=round(rate, 4),
                    mean_denial_rate=round(mean, 4),
                    std_denial_rate=round(std, 4),
                    threshold=round(float(r["threshold"]), 4),
                    z_score=round((rate - mean) / std, 2) if std > 0 else 0.0,
                )
            )
        return results

    # SQLite dialect: uses CTEs and window functions; computes sqrt of sample variance in Python
    sql = text(
        """
        WITH payer_weekly AS (
            SELECT
                payer,
                date(service_date, 'weekday 1', '-7 days') AS week_start,
                COUNT(*) AS total_claims,
                SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS denied_claims,
                CAST(SUM(CASE WHEN is_denied THEN 1 ELSE 0 END) AS REAL)
                    / NULLIF(COUNT(*), 0) AS weekly_denial_rate
            FROM claims
            GROUP BY payer, date(service_date, 'weekday 1', '-7 days')
        ),
        stats AS (
            SELECT
                payer,
                week_start,
                total_claims,
                denied_claims,
                weekly_denial_rate,
                AVG(weekly_denial_rate) OVER () AS mean_denial_rate,
                COUNT(*) OVER () AS n_obs,
                SUM(weekly_denial_rate * weekly_denial_rate) OVER () AS sum_sq,
                SUM(weekly_denial_rate) OVER () AS sum_val
            FROM payer_weekly
        )
        SELECT * FROM stats
        ORDER BY weekly_denial_rate DESC, week_start DESC
        """
    )
    rows = db.execute(sql).mappings().all()
    if not rows:
        return []

    n = int(rows[0]["n_obs"])
    if n < 2:
        return []

    mean = float(rows[0]["mean_denial_rate"])
    sum_sq = float(rows[0]["sum_sq"])
    sum_val = float(rows[0]["sum_val"])
    sample_var = max(0.0, (sum_sq - (sum_val * sum_val) / n) / (n - 1))
    std = math.sqrt(sample_var)
    if std <= 0.0:
        return []

    threshold = mean + 2.0 * std
    anomalies: List[PayerAnomalyRow] = []
    for r in rows:
        rate = float(r["weekly_denial_rate"])
        if rate > threshold:
            anomalies.append(
                PayerAnomalyRow(
                    payer=r["payer"],
                    week_start=_parse_date(r["week_start"]),
                    total_claims=int(r["total_claims"]),
                    denied_claims=int(r["denied_claims"]),
                    weekly_denial_rate=round(rate, 4),
                    mean_denial_rate=round(mean, 4),
                    std_denial_rate=round(std, 4),
                    threshold=round(threshold, 4),
                    z_score=round((rate - mean) / std, 2),
                )
            )
    return anomalies
