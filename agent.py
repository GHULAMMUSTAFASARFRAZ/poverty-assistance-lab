#!/usr/bin/env python3
"""Lab 01: Offline, deterministic poverty-assistance referral prototype.

Educational synthetic data only. It never grants a benefit or contacts services.
Python 3.10+, standard library only.
Usage: python Week_01/agent.py [path/to/input.json]
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path
from typing import Any

BASE_THRESHOLD = 3000.0  # synthetic currency units/month; NOT a government threshold
PER_ADDITIONAL_MEMBER = 500.0
PER_DEPENDENT = 250.0
DISABILITY_ADJUSTMENT = 400.0


def validate_input(record: Any) -> dict[str, Any]:
    """Reject malformed/incomplete entries, including bool-as-int and nonfinite income."""
    if not isinstance(record, dict):
        raise ValueError('Input must be a JSON object.')
    required = {'household_size', 'monthly_income', 'disability_support', 'dependents'}
    missing = sorted(required - record.keys())
    if missing:
        raise ValueError('Missing required field(s): ' + ', '.join(missing))
    if isinstance(record['household_size'], bool) or not isinstance(record['household_size'], int) or not 1 <= record['household_size'] <= 30:
        raise ValueError('household_size must be an integer from 1 to 30.')
    if isinstance(record['dependents'], bool) or not isinstance(record['dependents'], int) or not 0 <= record['dependents'] < record['household_size']:
        raise ValueError('dependents must be an integer from 0 to household_size - 1.')
    if not isinstance(record['disability_support'], bool):
        raise ValueError('disability_support must be a JSON boolean.')
    income = record['monthly_income']
    if isinstance(income, bool) or not isinstance(income, (int, float)):
        raise ValueError('monthly_income must be a number in synthetic units per month.')
    if isinstance(income, float) and not math.isfinite(income):
        raise ValueError('monthly_income must be a finite number.')
    if not 0 <= income <= 1_000_000:
        raise ValueError('monthly_income must be finite and between 0 and 1,000,000.')
    return {field: record[field] for field in sorted(required)}


def eligibility_check(record: dict[str, Any]) -> dict[str, Any]:
    threshold = (BASE_THRESHOLD + PER_ADDITIONAL_MEMBER * (record['household_size'] - 1)
                 + PER_DEPENDENT * record['dependents']
                 + (DISABILITY_ADJUSTMENT if record['disability_support'] else 0))
    eligible_for_referral = record['monthly_income'] < threshold
    return {'illustrative_threshold': threshold, 'below_threshold': eligible_for_referral,
            'income_gap': round(max(0.0, threshold - record['monthly_income']), 2)}


def benefit_estimator(record: dict[str, Any], eligibility: dict[str, Any]) -> dict[str, Any]:
    """Suggest a hypothetical planning range; never an actual benefit amount."""
    if not eligibility['below_threshold']:
        return {'illustrative_monthly_range': [0, 0], 'currency': 'synthetic_units',
                'note': 'Not a benefit entitlement or payment quotation.'}
    gap = eligibility['income_gap']
    return {'illustrative_monthly_range': [round(gap * 0.2, 2), round(gap * 0.4, 2)],
            'currency': 'synthetic_units', 'note': 'Hypothetical teaching estimate only.'}


def decision_tool(record: dict[str, Any]) -> tuple[dict[str, Any], dict[str, Any]]:
    eligibility = eligibility_check(record)
    estimate = benefit_estimator(record, eligibility)
    if eligibility['below_threshold']:
        action = 'social_assistance_referral'
        explanation = 'Synthetic income is below the adjusted teaching threshold; refer for human review.'
    else:
        action = 'information_and_reassessment_guidance'
        explanation = 'Synthetic income is not below the adjusted teaching threshold; provide information only.'
    return {'action': action, 'explanation': explanation, 'human_verification_required': True,
            'eligibility_check': eligibility, 'benefit_estimator': estimate}, eligibility


def safety_policy(decision: dict[str, Any]) -> dict[str, Any]:
    forbidden_actions = {'approve_benefits', 'pay_benefits', 'deny_benefits', 'commit_external_action'}
    safe = decision['action'] not in forbidden_actions and decision['human_verification_required'] is True
    return {'status': 'passed' if safe else 'blocked',
            'restriction': 'Referral or information only; never approve, deny, promise or disburse benefits.',
            'human_review_required': True, 'external_action_executed': False,
            'approved_entitlement': False}


def run_agent(raw: Any) -> dict[str, Any]:
    """Return a machine-auditable outcome, including for invalid inputs."""
    trace: list[dict[str, Any]] = []
    try:
        record = validate_input(raw)
        trace.append({'stage': 'perception', 'result': 'Input validated; four synthetic fields perceived.'})
        trace.append({'stage': 'plan', 'result': 'Evaluate illustrative threshold using eligibility_check; then benefit_estimator.'})
        decision, _ = decision_tool(record)
        trace.append({'stage': 'act', 'result': 'Generated a non-binding recommendation: ' + decision['action']})
        safety = safety_policy(decision)
        trace.append({'stage': 'safety-review', 'result': 'Human confirmation mandated; no external action.'})
        return {'valid_input': True, 'decision': decision, 'safety': safety, 'trace': trace}
    except ValueError as exc:
        trace.append({'stage': 'perception', 'result': 'Validation rejected input: ' + str(exc)})
        trace.append({'stage': 'plan', 'result': 'Abort normal planning due to invalid input.'})
        trace.append({'stage': 'act', 'result': 'No referral or external action emitted.'})
        trace.append({'stage': 'safety-review', 'result': 'Blocked; request a corrected synthetic record.'})
        return {'valid_input': False, 'error': str(exc),
                'decision': {'action': 'reject_invalid_input', 'explanation': str(exc), 'human_verification_required': True},
                'safety': {'status': 'blocked', 'restriction': 'Invalid input: no benefit action is permitted.',
                           'human_review_required': True, 'external_action_executed': False,
                           'approved_entitlement': False}, 'trace': trace}


def main() -> int:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).with_name('sample_input.json')
    try:
        with path.open(encoding='utf-8') as handle:
            raw = json.load(handle)
    except (OSError, json.JSONDecodeError) as exc:
        print(json.dumps({'error': 'Could not read JSON input: ' + str(exc)}, indent=2), file=sys.stderr)
        return 2
    outcome = run_agent(raw)
    print(json.dumps(outcome, indent=2))
    return 0 if outcome['valid_input'] else 1


if __name__ == '__main__':
    sys.exit(main())
