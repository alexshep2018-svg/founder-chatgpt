import copy, json, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import test_audit
import audit_gate as gate
import compile as cp

class DeliberationTests(unittest.TestCase):
    def packet(self):
        return copy.deepcopy(test_audit.GateTests().packet())
    def refresh(self,p):
        for r in p['reviews']: r['fingerprint']=gate.fingerprint(p)
        return p
    def codes(self,p):
        return {x['code'] for x in gate.evaluate(self.refresh(p))['issues']}
    def test_missing_debate(self):
        p=self.packet(); p.pop('deliberation',None)
        self.assertIn('DEBATE_MISSING',self.codes(p))
    def test_no_self_review(self):
        p=self.packet(); p['deliberation']['challenges'][0]['target']=p['deliberation']['challenges'][0]['by']
        self.assertIn('DEBATE_INVALID',self.codes(p))
    def test_unresolved_major(self):
        p=self.packet(); p['deliberation']['challenges'][0].update(severity='major',status='open')
        self.assertIn('DEBATE_UNRESOLVED',self.codes(p))
    def test_stale_debate(self):
        p=self.packet(); p['claims'][0]['text']='Changed text'
        self.assertIn('DEBATE_STALE',self.codes(p))
    def test_no_evidence_for_correction(self):
        p=self.packet(); p['deliberation']['challenges'][0].update(status='fixed',resolution='',verification='')
        self.assertIn('DEBATE_INVALID',self.codes(p))
    def test_learning_replay(self):
        p=self.packet(); p['deliberation']['prior_lessons']=[{'id':'L1','symptom':'Overstated margin','root_cause':'Omitted fee','prevention':'Check cost','regression':'Recalculate'}]
        self.assertIn('LESSON_REPLAY_MISSING',self.codes(p))
    def test_learning_failure(self):
        p=self.packet(); p['deliberation']['prior_lessons']=[{'id':'L1','symptom':'Overstated margin','root_cause':'Omitted fee','prevention':'Check cost','regression':'Recalculate'}]
        p['deliberation']['replays']=[{'id':'L1','by':'finance','result':'fail','evidence':'Recalculation mismatch'}]
        self.assertIn('LESSON_REPLAY_FAILED',self.codes(p))
    def test_same_model_not_separate(self):
        p=self.packet(); p['deliberation']['challenges'][0]['mode']='separate_agent'
        self.assertIn('DEBATE_MODE_MISMATCH',self.codes(p))
    def test_no_alternative(self):
        p=self.packet(); p['deliberation']['alternatives']=[]
        self.assertIn('DEBATE_ALTERNATIVES',self.codes(p))
    def test_unhashable_role(self):
        p=self.packet(); p['reviews'][0]['role']=[]
        self.assertEqual(gate.evaluate(p)['status'],'BLOCKED')
    def test_malformed_claim(self):
        p=self.packet(); p['claims'][0]['kind']={}
        self.assertEqual(gate.evaluate(p)['status'],'BLOCKED')
    def test_non_numeric_json(self):
        p=self.packet(); p['cash_budget']=float('nan')
        self.assertEqual(gate.evaluate(p)['status'],'BLOCKED')
    def test_report_changed_after_review(self):
        from deliberation import report_digest, core_digest, report_snapshot
        with tempfile.TemporaryDirectory() as d:
            p=self.packet(); Path(d,'numbers.json').write_text(json.dumps(p['numbers']))
            Path(d,'offer.md').write_text('Offer A')
            p['report_digest']=report_digest(report_snapshot(d,cp.SECTIONS))
            p['deliberation']['core_digest']=core_digest(p)
            self.refresh(p); Path(d,'audit-packet.json').write_text(json.dumps(p))
            self.assertIn('Audit gate: CONDITIONAL_ONLY',cp.compile_plan(d)[1])
            Path(d,'offer.md').write_text('Offer B')
            self.assertIn('Audit gate: BLOCKED',cp.compile_plan(d)[1])
    def test_finite_overflow_input(self):
        p=self.packet(); p['numbers']['price']=1e308
        self.assertEqual(gate.evaluate(p)['status'],'BLOCKED')
    def test_journal_replay_cannot_be_omitted(self):
        from deliberation import report_digest, core_digest, report_snapshot
        from lesson_journal import validate_history
        with tempfile.TemporaryDirectory() as d:
            p=self.packet()
            self.assertTrue(validate_history(d,p))
            Path(d,'lessons.json').write_text(json.dumps({'schema':1,'lessons':[{'id':'L1','symptom':'x','root_cause':'y','prevention':'z','regression':'check'}]}))
            self.assertFalse(validate_history(d,p))
    def test_save_reviewed_lesson(self):
        from deliberation import report_digest, core_digest, report_snapshot
        from lesson_journal import save, load_journal
        with tempfile.TemporaryDirectory() as d:
            p=self.packet(); Path(d,'numbers.json').write_text(json.dumps(p['numbers'])); p['report_digest']=report_digest(report_snapshot(d,cp.SECTIONS))
            p['deliberation']['core_digest']=core_digest(p)
            c=p['deliberation']['challenges'][0]; c.update(status='fixed',lesson_id='L1')
            p['deliberation']['new_lessons']=[{'id':'L1','symptom':'Omitted fee','root_cause':'Missing row','prevention':'Check cost list','regression':'Recalculate'}]
            p['deliberation']['replays']=[{'id':'L1','by':c['verified_by'],'result':'pass','evidence':'Recalculated fixture'}]
            self.refresh(p); self.assertEqual(save(d,p),1)
            self.assertEqual(len(load_journal(d)['lessons']),1)
            with self.assertRaises(ValueError): save(d,p)
    def test_save_blocked_audit(self):
        from lesson_journal import save
        with tempfile.TemporaryDirectory() as d:
            p=self.packet(); p['reviews'][0]['verdict']='block'
            with self.assertRaises(ValueError): save(d,p)
            self.assertFalse(Path(d,'lessons.json').exists())
    def test_intra_month_cash_gap(self):
        import unit_economics as ue
        p=self.packet(); m=ue.analyse(p['numbers'])
        self.assertEqual(m['cash_needed'],0)
        self.assertEqual(m['cash_needed_conservative'],5000)
        p['cash_budget']=0
        self.assertIn('CASH_SHORTFALL',self.codes(p))
    def test_delayed_payment_blocks_pilot(self):
        p=self.packet(); p['cash_timing']={'mode':'delayed','basis':'30 day terms'}
        self.assertIn('CASH_TIMING_UNVERIFIED',self.codes(p))
    def test_error_owner_cannot_verify_own_lesson(self):
        p=self.packet(); c=p['deliberation']['challenges'][0]; c.update(status='fixed',lesson_id='L1')
        p['deliberation']['new_lessons']=[{'id':'L1','symptom':'x','root_cause':'y','prevention':'z','regression':'check'}]
        p['deliberation']['replays']=[{'id':'L1','by':c['target'],'result':'pass','evidence':'Claimed by owner'}]
        self.assertIn('LESSON_SELF_VERIFIED',self.codes(p))
    def test_journal_rejects_changed_financial_data(self):
        from deliberation import report_digest, core_digest, report_snapshot
        from lesson_journal import save
        with tempfile.TemporaryDirectory() as d:
            p=self.packet(); Path(d,'numbers.json').write_text(json.dumps(dict(p['numbers'],price=100)))
            p['report_digest']=report_digest(report_snapshot(d,cp.SECTIONS)); p['deliberation']['core_digest']=core_digest(p)
            with self.assertRaisesRegex(ValueError,'financial or demand'): save(d,self.refresh(p))
