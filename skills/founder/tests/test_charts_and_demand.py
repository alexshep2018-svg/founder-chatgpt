import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from charts import cash_points
from evidence_gate import evaluate
from unit_economics import sensitivity


class DemandIntervalTests(unittest.TestCase):
    def cohort(self, contacts, paid, refunds=0):
        return evaluate({
            "source_type": "observed",
            "source_ref": "Anonymized test cohort",
            "observed_on": "2024-01-01",
            "contacts": contacts,
            "qualified_replies": paid,
            "paid_orders": paid,
            "refunds": refunds,
        })

    def test_interval_uses_retained_orders_and_contacts(self):
        result = self.cohort(10, 4, refunds=1)
        self.assertEqual(result["observed_cohort_rate"], 0.3)
        interval = result["observed_cohort_interval"]
        self.assertAlmostEqual(interval["lower"], 0.1077912674)
        self.assertAlmostEqual(interval["upper"], 0.6032218525)

    def test_sparse_and_empty_cohorts(self):
        empty = self.cohort(0, 0)
        self.assertIsNone(empty["observed_cohort_interval"])
        self.assertIsNone(empty["observed_cohort_rate"])
        never = self.cohort(10, 0)["observed_cohort_interval"]
        always = self.cohort(10, 10)["observed_cohort_interval"]
        self.assertEqual(never["lower"], 0)
        self.assertGreater(never["upper"], 0)
        self.assertEqual(always["upper"], 1)
        self.assertLess(always["lower"], 1)

    def test_simulations_do_not_receive_confidence_interval(self):
        self.assertNotIn("observed_cohort_interval", evaluate({"source_type": "simulated"}))


class CashChartTests(unittest.TestCase):
    def test_plot_reaches_same_cash_low_as_model(self):
        spec = {
            "currency": "USD",
            "price": 100,
            "variable": [{"cost": 45}],
            "fixed_monthly": [{"cost": 300}],
            "startup": [{"cost": 250}],
            "days_per_month": 20,
            "capacity_per_day": 1,
            "plan_per_month": 12,
            "ramp_per_month": [5, 6, 25, 16, 20, 20, 0, 12, 12, 6, 4, 0],
        }
        for label, model in sensitivity(spec):
            with self.subTest(scenario=label):
                months, balances = cash_points(model)
                self.assertEqual(months[:3], [0, 0.5, 1])
                self.assertEqual(months[-1], 12)
                self.assertEqual(-min(balances), model["cash_needed_conservative"])
                self.assertEqual(balances[2::2], [row["cumulative"] for row in model["months"]])
