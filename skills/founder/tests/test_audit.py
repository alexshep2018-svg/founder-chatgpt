import json, tempfile, unittest, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import unit_economics as ue
import compile as cp
BASE=dict(currency='RUB',price=1000,variable=[{'cost':400}],fixed_monthly=[{'cost':1000}],startup=[],days_per_month=20,plan_per_month=10,capacity_per_day=1)
class AuditRegression(unittest.TestCase):
    def verdict(self, spec):
        with tempfile.TemporaryDirectory() as d:
            Path(d,'numbers.json').write_text(json.dumps(spec))
            return cp.verdict(d)[0]
    def test_unknown_capacity(self):
        s=dict(BASE); del s['capacity_per_day']; self.assertNotEqual(self.verdict(s),'Profitable')
    def test_startup_loss(self):
        self.assertNotEqual(self.verdict(dict(BASE,startup=[{'cost':100000}])),'Profitable')
    def test_high_fee_stress(self):
        s=dict(BASE,variable=[{'rate':0.95}]); m=dict(ue.sensitivity(s))['Combined downside']; self.assertAlmostEqual(m['contribution'],900-900*.95*1.15)
    def test_whole_days(self):
        with self.assertRaises(ValueError): ue.analyse(dict(BASE,days_per_month=20.5))
    def test_zero_startup_losing(self):
        self.assertIsNone(ue.analyse(dict(BASE,plan_per_month=0))['payback_month'])
    def test_audit_missing(self):
        from audit_gate import evaluate
        r=evaluate({'numbers':BASE,'claims':[], 'reviews':[],'decision':'scale'})
        self.assertEqual(r['status'],'BLOCKED')
    def test_audit_forged_profit(self):
        from audit_gate import evaluate
        r=evaluate({'numbers':BASE,'claims':[], 'reviews':[],'decision':'pilot','reported':{'plan_monthly_profit':90000}})
        self.assertTrue(any(x['code']=='FIN_MISMATCH' for x in r['issues']))

class GateTests(unittest.TestCase):
    def packet(self):
        from audit_gate import ROLES, fingerprint, METRICS, COST_SCOPE
        m=ue.analyse(BASE)
        p={'numbers':BASE,'reported':{k:m[k] for k in METRICS},'cash_budget':10000,'cash_timing':{'mode':'same_month','basis':'Synthetic fixture only'},'decision':'pilot','claims':[{'id':'C1','text':'Conditional projection','kind':'calculation','source':'numbers.json'}]}
        p['cost_scope']={k:{'status':'zero_justified','basis':'Synthetic zero-cost test fixture only'} for k in COST_SCOPE}
        from deliberation import core_digest, REVIEWERS, digest
        p['deliberation']={'core_digest':core_digest(p), 'rounds':1,
            'challenges':[dict(id=f'Q{i}',by=r,target=REVIEWERS[(i+1)%6],mode='same_model_pass',question='Test fixture challenge',evidence='Synthetic fixture',response='Test fixture response',severity='minor',status='rejected',verified_by=REVIEWERS[(i+2)%6],resolution='Fixture only',verification='Fixture check') for i,r in enumerate(REVIEWERS)],
            'prior_lessons':[], 'journal_digest':digest([]), 'new_lessons':[], 'replays':[],
            'alternatives':[dict(id=x,option=x,cost_basis='Fixture',risk='Fixture',test='Fixture',tradeoff='Fixture') for x in ('pilot','research')], 'selected':'pilot','selection_basis':'Synthetic fixture'}
        p['reviews']=[dict(role=r,mode='same_model_pass',fingerprint=fingerprint(p),checked='C1 input data',finding='Conditional only',verdict='pass') for r in ROLES]
        return p
    def test_complete_is_conditional_only(self):
        from audit_gate import evaluate
        self.assertEqual(evaluate(self.packet())['status'],'CONDITIONAL_ONLY')
    def test_changed_numbers_invalidates_reviews(self):
        from audit_gate import evaluate
        p=self.packet(); p['numbers']=dict(BASE,price=1200)
        self.assertIn('REVIEW_STALE',{x['code'] for x in evaluate(p)['issues']})
    def test_veto_blocks(self):
        from audit_gate import evaluate
        p=self.packet(); p['reviews'][0]['verdict']='block'
        self.assertEqual(evaluate(p)['status'],'BLOCKED')
    def test_duplicate_role(self):
        from audit_gate import evaluate
        p=self.packet(); p['reviews'].append(p['reviews'][0]); self.assertIn('REVIEW_DUPLICATE',{x['code'] for x in evaluate(p)['issues']})
    def test_simulation_as_fact(self):
        from audit_gate import evaluate
        p=self.packet(); p['claims']=[dict(id='X',text='Fake demand',kind='simulated',used_as_fact=True,limitations='synthetic')]
        self.assertIn('CLAIM_UNCERTAIN_AS_FACT',{x['code'] for x in evaluate(p)['issues']})
    def test_budget_shortfall(self):
        from audit_gate import evaluate
        p=self.packet(); p['cash_budget']=0; p['numbers']=dict(BASE,startup=[{'cost':200}]); self.assertIn('CASH_SHORTFALL',{x['code'] for x in evaluate(p)['issues']})
    def test_missing_metric(self):
        from audit_gate import evaluate
        p=self.packet(); del p['reported']['year1_profit']; self.assertIn('FIN_METRIC_MISSING',{x['code'] for x in evaluate(p)['issues']})
    def test_scale_even_with_all_pass(self):
        from audit_gate import evaluate,fingerprint
        p=self.packet(); p['decision']='scale'; h=fingerprint(p)
        for r in p['reviews']: r['fingerprint']=h
        self.assertEqual(evaluate(p)['status'],'BLOCKED')
    def test_independent_ramp_and_rate(self):
        from audit_gate import independent_numbers,METRICS
        s=dict(BASE,variable=[{'rate':.04},{'cost':200}],ramp_per_month=[0,1,2,3,4,5,6,7,8,9,10,99],startup=[{'cost':12000}]); m=ue.analyse(s); q=independent_numbers(s)
        for k in METRICS: self.assertAlmostEqual(m[k],float(q[k]))
    def test_unknown_cost_blocks_pilot(self):
        from audit_gate import evaluate
        p=self.packet(); p['cost_scope']['tax']={'status':'unknown','basis':'not verified'}
        self.assertIn('COST_SCOPE_UNKNOWN',{x['code'] for x in evaluate(p)['issues']})
    def test_source_missing(self):
        from audit_gate import evaluate
        p=self.packet(); p['claims']=[dict(id='X',text='Market size',kind='observed',date='2026-01-01')]
        self.assertIn('CLAIM_SOURCE_MISSING',{x['code'] for x in evaluate(p)['issues']})
    def test_compile_stale_packet(self):
        with tempfile.TemporaryDirectory() as d:
            p=self.packet(); Path(d,'numbers.json').write_text(json.dumps(dict(BASE,price=999)))
            Path(d,'audit-packet.json').write_text(json.dumps(p))
            self.assertIn('Audit gate: BLOCKED',cp.compile_plan(d)[1])
    def test_randomized_arithmetic_crosscheck(self):
        import random, math
        from audit_gate import independent_numbers, METRICS
        rng=random.Random(420)
        for i in range(500):
            spec=dict(BASE,price=rng.randint(1,100000),variable=[{'cost':rng.randint(0,100000)},{'rate':rng.random()}],fixed_monthly=[{'cost':rng.randint(0,100000)}],startup=[{'cost':rng.randint(0,100000)}],days_per_month=rng.randint(1,31),capacity_per_day=rng.randint(0,20),plan_per_month=rng.randint(0,1000),ramp_per_month=[rng.randint(0,1000) for _ in range(12)])
            if i%2:
                spec['plan_per_day']=spec.pop('plan_per_month')/spec['days_per_month']
            m=ue.analyse(spec); q=independent_numbers(spec)
            for k in METRICS:
                if q[k] is None: self.assertIsNone(m[k])
                else: self.assertTrue(math.isclose(m[k],float(q[k]),rel_tol=1e-10,abs_tol=1e-8),(i,k,m[k],q[k]))
            for label, scenario in ue.sensitivity(spec):
                self.assertLessEqual(scenario['plan_per_day'],spec['capacity_per_day'])
                self.assertTrue(math.isfinite(scenario['year1_after_startup']))
