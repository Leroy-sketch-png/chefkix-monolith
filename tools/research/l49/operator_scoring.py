"""Bind local operator responses to the frozen H4 schedule before scoring."""
from __future__ import annotations

from collections import defaultdict
from dataclasses import replace
from pathlib import Path
from typing import Sequence

if __package__:
    from . import h4_counterbalance_schedule as schedule, h4_response_evaluator as evaluator
    from .operator_flow import AssignedCase, FlowStore
else:
    import h4_counterbalance_schedule as schedule
    import h4_response_evaluator as evaluator
    from operator_flow import AssignedCase, FlowStore


def assigned_store(
    cases: Sequence[AssignedCase], seed: int, expected_schedule_sha256: str,
    persist_path: str | None = None,
) -> FlowStore:
    frozen = schedule.generate_schedule(seed)
    if frozen.schedule_sha256 != expected_schedule_sha256:
        raise ValueError("schedule_pin_mismatch")
    if (len(cases) != 12 or len({item.case_id for item in cases}) != 12
            or any(not item.case_id or ":" in item.case_id or not item.record for item in cases)):
        raise ValueError("expected_12_distinct_complete_cases")
    assignments = {}
    for trial in frozen.trials:
        item = cases[trial.case_index]
        assignments[f"{trial.participant_id}:{item.case_id}"] = replace(
            item, condition=trial.condition.lower()
        )
    return FlowStore(assignments, persist_path)


def score_saved(
    cases: Sequence[AssignedCase], seed: int, expected_schedule_sha256: str, persist_path: str,
) -> evaluator.H4EvaluationResult:
    if not Path(persist_path).is_file():
        raise ValueError("response_ledger_missing")
    store = assigned_store(cases, seed, expected_schedule_sha256, persist_path)
    trial_rows = defaultdict(list)
    slots = {}
    for trial in schedule.generate_schedule(seed).trials:
        pid = trial.participant_id
        answer = store.answers.get((pid, cases[trial.case_index].case_id), {})
        option = answer.get("answer")
        code = None if option is None else evaluator.H4ResponseCode(schedule.OPTION_TO_CODE[int(option)])
        trial_rows[pid].append(evaluator.SingleTrialResponse(
            trial.position, evaluator.StimulusCondition(trial.condition), code,
            confidence_rating=answer.get("confidence"), usefulness_rating=answer.get("usefulness"),
        ))
        slots[pid] = (trial.pair_index, trial.role)
    return evaluator.evaluate_cohort_responses([
        evaluator.score_participant(pid, *slots[pid], trials) for pid, trials in trial_rows.items()
    ])
