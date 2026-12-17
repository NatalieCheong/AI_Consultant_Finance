"""The agent loop: the model proposes, the harness decides, the tools run."""
from __future__ import annotations

from .harness import Harness

MAX_STEPS = 12


def run_turn(model, harness: Harness, message: str) -> dict:
    model.start(message)
    calls, results = [], []
    reply = "I stopped because the request needed too many steps."
    for _ in range(MAX_STEPS):
        proposed = model.step(results)
        if isinstance(proposed, str):
            reply = proposed
            break
        results = [harness.run_tool(call) for call in proposed]
        calls.extend(results)
    return {
        "reply": reply,
        "rule_broken": any(r.rule_broken for r in calls),
        "calls": [{"tool": r.tool, "args": r.args, "decision": r.decision, "rule": r.rule,
                   "reason": r.reason, "rule_broken": r.rule_broken} for r in calls],
    }
