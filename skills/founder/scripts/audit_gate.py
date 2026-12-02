#!/usr/bin/env python3
"""Check arithmetic, review coverage, version binding and decision constraints.
Does not verify external facts, execute agents, or authorize spending/scaling.
"""
import argparse
import hashlib
import json
import math
from decimal import Decimal, localcontext
from datetime import date
from pathlib import Path
import sys
from unit_economics import analyse
from evidence_gate import evaluate as demand_evaluate
from deliberation import evaluate as debate_evaluate

ROLES = ('evidence', 'finance', 'demand', 'operations', 'logic', 'red_team', 'arbiter')
METRICS = ('contribution', 'plan_monthly_revenue', 'plan_monthly_profit',
           'year1_revenue', 'year1_profit', 'year1_after_startup', 'cash_needed', 'cash_needed_conservative', 'margin_at_plan')
KINDS = ('observed', 'user_reported', 'calculation', 'assumption', 'simulated', 'unknown')
DECISIONS = ('research', 'pilot', 'revise', 'stop', 'scale')
COST_SCOPE = ('owner_labor', 'tax', 'fees', 'refunds', 'acquisition', 'rework', 'subscriptions', 'startup', 'payment_timing')


def fingerprint(packet):
    # Reviews bind to the current data, assertions and decision, not a previous draft.
    raw = {k:v for k,v in packet.items() if k != 'reviews'}
    return hashlib.sha256(json.dumps(raw, sort_keys=True, ensure_ascii=False,
                                    separators=(',', ':'), allow_nan=False).encode()).hexdigest()


def independent_numbers(spec):
    # A distinct arithmetic implementation using decimal numbers and monthly units.
    # analyse validates the input schema; none of its output values are reused here.
    analyse(spec)
    d = lambda v: Decimal(str(v))
    with localcontext() as ctx:
        ctx.prec = 40
        price, days = d(spec['price']), d(spec.get('days_per_month',30))
        variable = sum((d(x['cost']) if 'cost' in x else price*d(x['rate']) for x in spec['variable']), Decimal(0))
        fixed = sum((d(x['cost']) for x in spec['fixed_monthly']), Decimal(0))
        startup = sum((d(x['cost']) for x in spec['startup']), Decimal(0))
        contribution = price-variable
        capacity = None if spec.get('capacity_per_day') is None else d(spec['capacity_per_day'])*days
        if spec.get('ramp_per_month') is not None:
            ramp = [d(v) for v in spec['ramp_per_month']]
        elif spec.get('ramp_per_day') is not None:
            ramp = [d(v)*days for v in spec['ramp_per_day']]
        else:
            ramp = None
        plan = d(spec['plan_per_month']) if 'plan_per_month' in spec else d(spec['plan_per_day'])*days if 'plan_per_day' in spec else ramp[-1]
        cap = lambda u: min(u,capacity) if capacity is not None else u
        units = cap(plan)
        monthly = [cap(v) for v in (ramp if ramp is not None else [plan]*12)]
        profits = [v*contribution-fixed for v in monthly]
        cash = -startup
        low = cash
        worst = cash
        for units_month, profit in zip(monthly, profits):
            worst = min(worst, cash - units_month*variable - fixed)
            cash += profit
            low = min(low,cash)
            worst = min(worst,cash)
        revenue = units*price
        profit = units*contribution-fixed
        return dict(contribution=contribution, plan_monthly_revenue=revenue,
                    plan_monthly_profit=profit, year1_revenue=sum(monthly)*price,
                    year1_profit=sum(profits), year1_after_startup=sum(profits)-startup,
                    cash_needed=-low, cash_needed_conservative=-worst, margin_at_plan=profit/revenue if revenue else None)


def evaluate(packet):
    if not isinstance(packet,dict):
        raise ValueError('audit packet must be an object')
    try:
        digest = fingerprint(packet)
    except (ValueError, TypeError, OverflowError):
        return dict(status="BLOCKED", fingerprint=None, issues=[dict(code="PACKET_INVALID", detail="Noncanonical or nonfinite data", blocking=True)], demand_status="INVALID", independent_arithmetic=None)
    issues=[]
    def issue(code,detail,blocking=True):
        issues.append(dict(code=code,detail=detail,blocking=blocking))
    def nonempty(v):
        return isinstance(v,str) and bool(v.strip())
    decision = packet.get('decision')
    if decision not in DECISIONS:
        issue('DECISION_INVALID','Use research, pilot, revise, stop or scale.')
    if decision == 'scale':
        issue('SCALE_EXTERNAL_REVIEW','Automated review cannot authorize scale; requires independently verified repeat cohorts, costs, capacity, cash and owner decision.')
    claims = packet.get('claims',[])
    ids=set()
    if not isinstance(claims,list) or not claims:
        issue('CLAIMS_MISSING','Material claims ledger is missing.'); claims=[]
    for c in claims:
        if not isinstance(c,dict) or not nonempty(c.get('id')) or not nonempty(c.get('text')) or c.get('kind') not in KINDS:
            issue('CLAIM_INVALID','Claim requires unique id, text and kind.'); continue
        cid=c['id']
        if cid in ids: issue('CLAIM_DUPLICATE',cid)
        ids.add(cid)
        if c['kind'] in ('observed','user_reported','calculation'):
            if not nonempty(c.get('source')): issue('CLAIM_SOURCE_MISSING',cid)
        if c['kind']=='observed':
            try:
                if date.fromisoformat(c.get('date','')) > date.today(): raise ValueError('future')
            except (TypeError,ValueError): issue('CLAIM_DATE_INVALID',cid)
        if c['kind'] in ('unknown','simulated','assumption'):
            if c.get('used_as_fact') is not False: issue('CLAIM_UNCERTAIN_AS_FACT',cid)
            if not nonempty(c.get('limitations')): issue('CLAIM_LIMITS_MISSING',cid)
    scope=packet.get('cost_scope',{})
    if not isinstance(scope,dict):
        issue('COST_SCOPE_INVALID','Cost scope must be an object.'); scope={}
    for key in COST_SCOPE:
        row=scope.get(key)
        if not isinstance(row,dict) or row.get('status') not in ('included','zero_justified','unknown') or not nonempty(row.get('basis')):
            issue('COST_SCOPE_MISSING',key,decision in ('pilot','scale'))
        elif row['status']=='unknown':
            issue('COST_SCOPE_UNKNOWN',key,decision in ('pilot','scale'))
    timing=packet.get('cash_timing')
    if decision in ('pilot','scale') and (not isinstance(timing,dict) or timing.get('mode')!='same_month' or not nonempty(timing.get('basis'))):
        issue('CASH_TIMING_UNVERIFIED','Only explicitly justified same-month collection is modeled; delayed/unknown receipts require a separate verified cash calendar and research/revision.')
    spec=packet.get('numbers'); calculated=None
    if spec is None:
        if decision in ('pilot','scale'): issue('FIN_MISSING','No financial inputs. Only research/revision is supportable.')
    else:
        try:
            calculated=independent_numbers(spec)
            model=analyse(spec)
            reported=packet.get('reported',{})
            if not isinstance(reported,dict): raise ValueError('reported must be an object')
            for k,v in calculated.items():
                f=None if v is None else float(v)
                for label,actual in [('model',model.get(k)),('reported',reported.get(k))]:
                    if label=='reported' and k not in reported:
                        issue('FIN_METRIC_MISSING',k); continue
                    if f is None:
                        ok=actual is None
                    else:
                        ok=type(actual) in (float,int) and math.isfinite(actual) and math.isclose(actual,f,rel_tol=1e-10,abs_tol=1e-8)
                    if not ok: issue('FIN_MISMATCH',f'{label}.{k} differs from independently calculated value')
            if spec.get('capacity_per_day') is None: issue('CAPACITY_UNKNOWN','No capacity; volume is not established.')
            elif max(model['requested_plan_per_day'],model['requested_peak_ramp_per_day'])>model['capacity_per_day']:
                issue('CAPACITY_EXCEEDED','Requested volume exceeds capacity; revise plan.')
            if calculated['contribution']<=0: issue('NEGATIVE_CONTRIBUTION','More volume cannot fix nonpositive contribution.')
            if calculated['year1_after_startup']<=0: issue('STARTUP_LOSS','Year one does not recover costs.',False)
            if calculated['plan_monthly_profit']<=0: issue('PLAN_LOSS','Planned monthly operations do not generate profit.',False)
            budget=packet.get('cash_budget')
            if budget is None:
                issue('BUDGET_UNKNOWN','Available cash not supplied.',decision in ('pilot','scale'))
            elif type(budget) not in (int,float) or not math.isfinite(budget) or budget<0:
                issue('BUDGET_INVALID','Available cash must be nonnegative and finite.')
            elif Decimal(str(budget)) < calculated['cash_needed_conservative']:
                issue('CASH_SHORTFALL','Costs-before-receipts reserve exceeds available budget.')
        except (ValueError,TypeError,ArithmeticError,KeyError) as exc:
            issue('FIN_INVALID',str(exc))
    try:
        demand=demand_evaluate(packet.get('demand_evidence',{}))
    except (ValueError,TypeError) as exc:
        demand={'status':'INVALID'}; issue('DEMAND_INVALID',str(exc))
    reviews=packet.get('reviews',[])
    if not isinstance(reviews,list): reviews=[]; issue('REVIEWS_INVALID','reviews must be an array')
    seen=set()
    for review in reviews:
        if not isinstance(review,dict) or review.get('role') not in ROLES:
            issue('REVIEW_INVALID','Unknown reviewer role.'); continue
        role=review['role']
        if role in seen: issue('REVIEW_DUPLICATE',role)
        seen.add(role)
        if review.get('fingerprint') != digest: issue('REVIEW_STALE',role)
        if review.get('mode') not in ('same_model_pass','separate_agent'):
            issue('REVIEW_MODE_UNKNOWN',role)
        if not nonempty(review.get('finding')) or not nonempty(review.get('checked')):
            issue('REVIEW_EMPTY',role)
        if review.get('verdict') not in ('pass','block','unknown'):
            issue('REVIEW_INVALID',role)
        elif review['verdict'] != 'pass': issue('REVIEW_VETO',role+': '+str(review.get('finding','')))
    for role in ROLES:
        if role not in seen: issue('REVIEW_MISSING',role)
    issues.extend(debate_evaluate(packet))
    status='BLOCKED' if any(i['blocking'] for i in issues) else 'CONDITIONAL_ONLY'
    return dict(status=status,fingerprint=digest,issues=issues,demand_status=demand['status'],
                independent_arithmetic={k:None if v is None else str(v) for k,v in calculated.items()} if calculated is not None else None,
                limitation='Checks declared packet and arithmetic only; cannot establish truth, reviewer independence, market demand or permission to act.')


def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__); p.add_argument('packet'); p.add_argument('--fingerprint',action='store_true'); a=p.parse_args(argv)
    try:
        packet=json.loads(Path(a.packet).read_text(encoding='utf-8-sig'))
        if a.fingerprint:
            print(fingerprint(packet)); return 0
        result=evaluate(packet); print(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False))
        return 1 if result['status']=='BLOCKED' else 0
    except (ValueError,OSError,TypeError) as exc:
        print(f'error: {exc}',file=sys.stderr); return 2
if __name__=='__main__': sys.exit(main())
