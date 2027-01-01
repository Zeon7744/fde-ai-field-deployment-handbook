"""Constrained analytical plan compiler on synthetic data; never accepts arbitrary SQL."""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date
import json
import re
import sqlite3
import time


METRICS = {
    "net_revenue": "SUM(gross_cents - refund_cents)",
    "paid_orders": "COUNT(*)",
    "refund_amount_rate": "1.0 * SUM(refund_cents) / NULLIF(SUM(gross_cents), 0)",
}
DIMENSIONS = {"region": "region", "paid_date": "paid_date"}
PRINCIPALS = {"analyst-a": "tenant-a", "analyst-b": "tenant-b"}
METRIC_VERSION = "paid-cohort-v1"
DATA_AS_OF = "2026-02-02T00:00:00Z"


@dataclass(frozen=True)
class Plan:
    metric: str
    dimension: str | None
    start_date: str
    end_date: str
    limit: int = 100

    @classmethod
    def from_dict(cls, raw):
        if not isinstance(raw, dict):
            raise ValueError("Plan must be an object")
        required = {"metric", "dimension", "start_date", "end_date"}
        if not required <= raw.keys() or raw.keys() - (required | {"limit"}):
            raise ValueError("Missing or unexpected plan fields")
        if not isinstance(raw["metric"], str) or raw["metric"] not in METRICS:
            raise ValueError("Unknown metric")
        dim = raw["dimension"]
        if dim is not None and (not isinstance(dim, str) or dim not in DIMENSIONS):
            raise ValueError("Unknown dimension")
        dates = []
        for field in ("start_date", "end_date"):
            value = raw[field]
            if not isinstance(value, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise ValueError("Dates must be YYYY-MM-DD")
            dates.append(date.fromisoformat(value))
        if not 0 < (dates[1]-dates[0]).days <= 366:
            raise ValueError("Date interval must be in (0, 366] days")
        limit = raw.get("limit", 100)
        if type(limit) is not int or not 1 <= limit <= 100:
            raise ValueError("Limit must be an integer in [1, 100]")
        return cls(raw["metric"], dim, raw["start_date"], raw["end_date"], limit)


def build_demo_db():
    connection = sqlite3.connect(":memory:")
    connection.row_factory = sqlite3.Row
    connection.execute("""CREATE TABLE orders (
        tenant_id TEXT NOT NULL, order_id TEXT NOT NULL, region TEXT NOT NULL,
        paid_date TEXT NOT NULL, status TEXT NOT NULL,
        gross_cents INTEGER NOT NULL, refund_cents INTEGER NOT NULL,
        PRIMARY KEY (tenant_id, order_id)
    )""")
    connection.executemany("INSERT INTO orders VALUES (?, ?, ?, ?, ?, ?, ?)", [
        ("tenant-a", "a1", "east", "2026-01-01", "paid", 10000, 2000),
        ("tenant-a", "a2", "east", "2026-01-12", "paid", 20000, 0),
        ("tenant-a", "a3", "west", "2026-01-15", "paid", 15000, 5000),
        ("tenant-a", "a4", "west", "2026-01-16", "cancelled", 50000, 0),
        ("tenant-a", "a5", "east", "2026-01-31", "paid", 5000, 0),
        ("tenant-a", "a6", "east", "2026-02-01", "paid", 7000, 0),
        ("tenant-b", "b1", "east", "2026-01-20", "paid", 999000, 0),
    ])
    connection.commit()
    connection.execute("PRAGMA query_only=ON")
    if connection.execute("PRAGMA query_only").fetchone()[0] != 1:
        raise RuntimeError("Read-only setting was not applied")
    allowed_columns = {"tenant_id", "order_id", "region", "paid_date", "status",
                       "gross_cents", "refund_cents", ""}

    def authorize(action, arg1, arg2, database, source):
        if action == sqlite3.SQLITE_SELECT:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_READ and arg1 == "orders" and arg2 in allowed_columns:
            return sqlite3.SQLITE_OK
        if action == sqlite3.SQLITE_FUNCTION and arg2 in {"sum", "count", "nullif"}:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    connection.set_authorizer(authorize)
    return connection


def compile_plan(plan, *, trusted_tenant):
    """The caller must derive trusted_tenant from server authentication, never model output."""
    expression = METRICS[plan.metric]
    dimension = DIMENSIONS[plan.dimension] if plan.dimension else None
    columns = (dimension + ", " if dimension else "") + expression + " AS value"
    sql = ("SELECT " + columns + " FROM orders WHERE tenant_id = ? AND status = ? "
           "AND paid_date >= ? AND paid_date < ?")
    if dimension:
        sql += " GROUP BY " + dimension + " ORDER BY " + dimension
    sql += " LIMIT ?"
    return sql, (trusted_tenant, "paid", plan.start_date, plan.end_date, plan.limit + 1)


def query(connection, raw_plan, *, principal):
    # This allowlist stands in for a server-authenticated identity, not a login system.
    if principal not in PRINCIPALS:
        raise PermissionError("Unknown principal")
    plan = Plan.from_dict(raw_plan)
    sql, parameters = compile_plan(plan, trusted_tenant=PRINCIPALS[principal])
    deadline = time.monotonic() + 1.0
    remaining = 200_000

    def progress():
        nonlocal remaining
        remaining -= 100
        return int(remaining <= 0 or time.monotonic() > deadline)

    connection.set_progress_handler(progress, 100)
    try:
        rows = [dict(row) for row in connection.execute(sql, parameters).fetchall()]
        total_sql = ("SELECT COUNT(*) FROM orders WHERE tenant_id = ? AND status = ? "
                     "AND paid_date >= ? AND paid_date < ?")
        source_count = connection.execute(total_sql, parameters[:4]).fetchone()[0]
    finally:
        connection.set_progress_handler(None, 0)
    truncated = len(rows) > plan.limit
    rows = rows[:plan.limit]
    return {
        "metric": plan.metric, "metric_version": METRIC_VERSION,
        "unit": "CNY cents" if plan.metric == "net_revenue" else "ratio" if plan.metric == "refund_amount_rate" else "orders",
        "time_semantics": "paid_date cohort; [start_date, end_date)",
        "source_rows": source_count, "data_as_of": DATA_AS_OF,
        "truncated": truncated, "rows": rows,
        "warning": "Synthetic fixture. SQLite application filtering is not database row-level security.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--principal", choices=sorted(PRINCIPALS), default="analyst-a")
    parser.add_argument("--plan-file", help="Optional UTF-8 JSON plan; no SQL field is accepted")
    args = parser.parse_args()
    if args.plan_file:
        with open(args.plan_file, encoding="utf-8") as stream:
            raw_plan = json.load(stream)
    else:
        raw_plan = {"metric": "net_revenue", "dimension": "region",
                    "start_date": "2026-01-01", "end_date": "2026-02-01"}
    connection = build_demo_db()
    try:
        print(json.dumps(query(connection, raw_plan, principal=args.principal), indent=2))
    finally:
        connection.close()


if __name__ == "__main__":
    main()
