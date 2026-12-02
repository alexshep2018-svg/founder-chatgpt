import json
import random
import sys
import unittest
from decimal import Decimal as D
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from launch_engine import target, cash_calendar, funnel, evaluate

class LaunchTests(unittest.TestCase):
    def test_target(self):
        x=target(dict(price=15000,variable_cost=3000,fee_rate=.06,fixed=10000,target_profit=100000,capacity=15))
        self.assertEqual(x['required_orders'],10)
        self.assertEqual(x['profit_at_required'],'101000.00')
        self.assertEqual(x['status'],'WITHIN_CAPACITY')
    def test_capacity(self):
        self.assertEqual(target(dict(price=100,variable_cost=50,fee_rate=0,fixed=0,target_profit=1000,capacity=3))['status'],'CAPACITY_SHORTFALL')
    def test_unknown_capacity(self):
        self.assertEqual(target(dict(price=100,variable_cost=50,fee_rate=0,fixed=0,target_profit=1000,capacity=None))['status'],'CAPACITY_UNKNOWN')
    def test_zero_contribution(self):
        self.assertIsNone(target(dict(price=100,variable_cost=100,fee_rate=0,fixed=0,target_profit=100,capacity=10))['required_orders'])
    def test_zero_target(self):
        self.assertEqual(target(dict(price=100,variable_cost=50,fee_rate=0,fixed=0,target_profit=0,capacity=0))['required_orders'],0)
    def test_target_malformed(self):
        base=dict(price=100,variable_cost=50,fee_rate=0,fixed=0,target_profit=100,capacity=10)
        for k in base:
            for v in (True, [], {}, 'NaN', 'Infinity', -1):
                with self.subTest(k=k,v=v):
                    with self.assertRaises(ValueError): target(dict(base,**{k:v}))
    def test_rounding(self):
        x=target(dict(price='0.03',variable_cost='0.01',fee_rate=0,fixed=0,target_profit='0.07',capacity=10))
        self.assertEqual(x['required_orders'],4)
    def test_cash_delayed(self):
        x=cash_calendar(dict(opening_cash=0,startup=10,months=[dict(sales=100,costs=60),dict(sales=100,costs=60)],receipt_delay=1))
        self.assertEqual(x['additional_cash_required'],'130.00')
        self.assertEqual(x['ending_cash_including_tail'],'70.00')
        self.assertEqual(len(x['periods']),3)
    def test_same_month_conservative(self):
        x=cash_calendar(dict(opening_cash=0,startup=0,months=[dict(sales=100,costs=60)],receipt_delay=0))
        self.assertEqual(x['additional_cash_required'],'60.00')
        self.assertEqual(x['ending_cash_including_tail'],'40.00')
    def test_cash_uses_opening_balance(self):
        x=cash_calendar(dict(opening_cash=100,startup=10,months=[dict(sales=100,costs=60)],receipt_delay=0))
        self.assertEqual(x['additional_cash_required'],'0.00')
    def test_cash_reserve_rounds_up(self):
        x=cash_calendar(dict(opening_cash=0,startup=0,months=[dict(sales=0,costs="0.000001")],receipt_delay=0))
        self.assertEqual(x["additional_cash_required"],"0.01")
    def test_cash_bad_inputs(self):
        b=dict(opening_cash=0,startup=0,months=[dict(sales=100,costs=60)],receipt_delay=0)
        for patch in (dict(receipt_delay=1.5),dict(receipt_delay=13),dict(months=[]),dict(months=[None]),dict(months=[dict(sales=-1,costs=0)]),dict(opening_cash=True)):
            with self.assertRaises(ValueError): cash_calendar(dict(b,**patch))
    def test_funnel(self):
        x=funnel(dict(contacts=10,replies=3,orders=2,refunds=1,acquisition_cost=100,contribution_per_retained_order=200,refund_loss=20,source_type='observed',source_ref='local ledger',observed_on='2020-01-01'))
        self.assertEqual(x['net_orders'],1)
        self.assertEqual(x['net_contribution_after_acquisition'],'80.00')
        self.assertEqual(x['cac'],'100.00')
    def test_funnel_zero(self):
        x=funnel(dict(contacts=0,replies=0,orders=0,refunds=0,acquisition_cost=100,contribution_per_retained_order=200,refund_loss=0,source_type='assumption'))
        self.assertIsNone(x['cac']); self.assertIsNone(x['net_conversion']); self.assertEqual(x['status'],'UNVALIDATED')
    def test_funnel_no_fake_evidence(self):
        b=dict(contacts=10,replies=2,orders=1,refunds=0,acquisition_cost=0,contribution_per_retained_order=100,refund_loss=0,source_type='observed')
        with self.assertRaises(ValueError): funnel(b)
        self.assertEqual(funnel(dict(b,source_type='simulated'))['status'],'UNVALIDATED')
        with self.assertRaises(ValueError): funnel(dict(b,source_type='assumption',orders=3))
    def test_negative_contribution_funnel(self):
        x=funnel(dict(contacts=1,replies=1,orders=1,refunds=0,acquisition_cost=10,contribution_per_retained_order=-20,refund_loss=0,source_type='assumption'))
        self.assertEqual(x['net_contribution_after_acquisition'],'-30.00')
    def test_strict_currency_and_mode(self):
        for x in ({}, {'currency':'RUB','mode':'unknown'},{'currency':'RU','mode':'target'}):
            with self.assertRaises(ValueError): evaluate(x)
    def test_random_target_minimality(self):
        rng=random.Random(301)
        for _ in range(600):
            price=rng.randint(1,10000); variable=rng.randrange(price); fixed=rng.randint(0,10000); goal=rng.randint(0,100000)
            x=target(dict(price=price,variable_cost=variable,fee_rate=0,fixed=fixed,target_profit=goal,capacity=None))
            q=x['required_orders']; c=price-variable
            self.assertGreaterEqual(q*c-fixed,goal)
            if q: self.assertLess((q-1)*c-fixed,goal)
    def test_random_cash_invariants(self):
        rng=random.Random(302)
        for _ in range(600):
            n=rng.randint(1,12); delay=rng.randint(0,12); opening=rng.randint(0,100); startup=rng.randint(0,100)
            m=[dict(sales=rng.randint(0,200),costs=rng.randint(0,200)) for i in range(n)]
            x=cash_calendar(dict(opening_cash=opening,startup=startup,months=m,receipt_delay=delay))
            self.assertEqual(D(x['ending_cash_including_tail']),opening-startup+sum(z['sales']-z['costs'] for z in m))
            self.assertEqual(sum(D(z['receipts']) for z in x['periods']),sum(z['sales'] for z in m))
            self.assertGreaterEqual(D(x['additional_cash_required']),0)
    def test_json_roundtrip(self):
        x=evaluate(dict(currency='rub',mode='target',price=10,variable_cost=1,fee_rate=0,fixed=1,target_profit=10,capacity=10))
        self.assertEqual(json.loads(json.dumps(x,allow_nan=False))['currency'],'RUB')
if __name__=='__main__': unittest.main()
