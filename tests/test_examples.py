"""Meaningful business-boundary and calculation checks for the runnable labs."""
from pathlib import Path
import sqlite3
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from capacity_lab import expected_cost, kv_bytes, simulate_mm1
from semantic_analytics import Plan, build_demo_db, query


class CapacityTests(unittest.TestCase):
    def test_kv_memory_uses_kv_heads_not_query_heads(self):
        self.assertEqual(kv_bytes(layers=32, kv_heads=8, head_dim=128, bytes_per_element=2,
                                  tokens=8192, sequences=16), 16 * 2**30)

    def test_cost_with_cache_and_retry_factor(self):
        cost = expected_cost(calls=1_000_000, input_tokens=2400, output_tokens=400,
                             cached_fraction=0.4, input_price=3, cached_price=0.3,
                             output_price=12, attempt_factor=1.1)
        self.assertAlmostEqual(cost, 10348.8)

    def test_unstable_queue_is_rejected(self):
        for rho in (0, 1, 1.1):
            with self.assertRaises(ValueError):
                simulate_mm1(rho)

    def test_mm1_matches_analytical_mean_with_fixed_seed(self):
        result = simulate_mm1(0.7, requests=100_000, seed=42)
        self.assertLess(abs(result["mean_response_seconds"] / result["theory_mean_seconds"] - 1), 0.08)


class AnalyticsTests(unittest.TestCase):
    def setUp(self):
        self.db = build_demo_db()
        self.plan = {"metric": "net_revenue", "dimension": "region",
                     "start_date": "2026-01-01", "end_date": "2026-02-01"}

    def tearDown(self):
        self.db.close()

    def test_exact_cents_date_boundaries_and_cancelled_rows(self):
        result = query(self.db, self.plan, principal="analyst-a")
        self.assertEqual(result["rows"], [{"region": "east", "value": 33000},
                                          {"region": "west", "value": 10000}])
        self.assertEqual(result["source_rows"], 4)

    def test_tenants_are_isolated_and_not_controlled_by_plan(self):
        result = query(self.db, self.plan, principal="analyst-b")
        self.assertEqual(result["rows"], [{"region": "east", "value": 999000}])
        with self.assertRaises(ValueError):
            query(self.db, self.plan | {"tenant_id": "tenant-b"}, principal="analyst-a")
        with self.assertRaises(PermissionError):
            query(self.db, self.plan, principal="unknown")

    def test_ratio_aggregates_amounts_before_dividing(self):
        result = query(self.db, self.plan | {"metric": "refund_amount_rate", "dimension": None},
                       principal="analyst-a")
        self.assertAlmostEqual(result["rows"][0]["value"], 0.14)

    def test_no_rows_are_distinct_from_zero_money(self):
        result = query(self.db, self.plan | {"dimension": None, "start_date": "2025-01-01",
                                            "end_date": "2025-02-01"}, principal="analyst-a")
        self.assertEqual(result["source_rows"], 0)
        self.assertIsNone(result["rows"][0]["value"])

    def test_injection_and_untyped_values_are_rejected(self):
        for invalid in (
            {"metric": "SUM(gross_cents); DROP TABLE orders"},
            {"dimension": "region UNION SELECT tenant_id FROM orders"},
            {"sql": "SELECT * FROM orders"},
            {"limit": True}, {"limit": 0}, {"limit": 101},
            {"start_date": "2026-01-01' OR 1=1 --"},
            {"end_date": "2026-01-01"}, {"end_date": "2028-02-01"},
        ):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                Plan.from_dict(self.plan | invalid)

    def test_truncation_is_disclosed(self):
        result = query(self.db, self.plan | {"limit": 1}, principal="analyst-a")
        self.assertTrue(result["truncated"])
        self.assertEqual(len(result["rows"]), 1)

    def test_direct_writes_schema_reads_and_extensions_are_denied(self):
        for sql in ("DELETE FROM orders", "SELECT * FROM sqlite_master",
                    "ATTACH DATABASE ':memory:' AS other", "PRAGMA query_only=OFF",
                    "SELECT load_extension('untrusted')"):
            with self.subTest(sql=sql), self.assertRaises(sqlite3.DatabaseError):
                self.db.execute(sql).fetchall()


if __name__ == "__main__":
    unittest.main()
