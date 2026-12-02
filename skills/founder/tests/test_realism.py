import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unit_economics as ue
import compile as cp
import van_westendorp as vw

BASE = dict(currency='RUB', price=1000, variable=[{'cost':400}], fixed_monthly=[{'cost':1000}], startup=[], days_per_month=20, plan_per_month=100, capacity_per_day=1)
class Realism(unittest.TestCase):
    def test_capacity(self):
        m=ue.analyse(BASE)
        self.assertEqual(m['plan_monthly_revenue'],20000)
        self.assertEqual(m['plan_monthly_profit'],11000)
        self.assertEqual(m['requested_plan_per_day'],5)
        self.assertEqual(m['year1_revenue'],240000)
    def test_combined_stress(self):
        m=dict(ue.sensitivity(BASE))['Combined downside']
        self.assertAlmostEqual(m['contribution'],440)
        self.assertEqual(m['plan_monthly_revenue'],18000)
    def test_oversold_plan_not_profitable_verdict(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,'numbers.json').write_text(json.dumps(BASE))
            self.assertEqual(cp.verdict(d)[0],'Not yet')
    def test_no_demand_claim(self):
        with tempfile.TemporaryDirectory() as d:
            Path(d,'numbers.json').write_text(json.dumps(dict(BASE,plan_per_month=10)))
            _, report=cp.compile_plan(d)
            self.assertIn('Demand evidence: UNVALIDATED',report)
    def test_panel_not_survey(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(vw.main([d,'--provenance','survey']),2)
    def test_zero_startup_payback(self):
        self.assertEqual(ue.analyse(dict(BASE,plan_per_month=10))['payback_month'],0)
    def test_missing_currency(self):
        b=dict(BASE); del b['currency']
        with self.assertRaises(ValueError): ue.analyse(b)
    def test_rate_invalid(self):
        with self.assertRaises(ValueError): ue.analyse(dict(BASE,variable=[{'rate':1.01}]))
    def test_evidence_no_simulation(self):
        from evidence_gate import evaluate
        r=evaluate({'source_type':'simulated','contacts':10,'qualified_replies':5,'paid_orders':2,'refunds':0,'source_ref':'panel/results.json','observed_on':'2026-12-01'})
        self.assertEqual(r['status'],'UNVALIDATED')
    def test_evidence_pilot_not_scale(self):
        from evidence_gate import evaluate
        r=evaluate({'source_type':'observed','contacts':10,'qualified_replies':2,'paid_orders':1,'refunds':0,'source_ref':'payment log','observed_on':'2026-12-01'})
        self.assertEqual(r['status'],'PAID_PILOT_REPORTED')
        self.assertEqual(r['net_paid_orders'],1)
    def test_evidence_invalid_counts(self):
        from evidence_gate import evaluate
        with self.assertRaises(ValueError): evaluate({'source_type':'observed','contacts':2,'qualified_replies':3,'paid_orders':1,'refunds':0,'source_ref':'log','observed_on':'2026-12-01'})
if __name__=='__main__': unittest.main()
