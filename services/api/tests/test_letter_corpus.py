"""Test the bank letter verification against the deterministic labelled synthetic corpus."""

import json
from pathlib import Path

import pytest

from app.pipeline import letter
from app.rules.loader import RuleView
from tools.letters import corpus

RULES = Path(__file__).parents[1] / "app" / "rules" / "files"


def _rule(name: str) -> RuleView:
    f = json.loads((RULES / f"{name}.json").read_text(encoding="utf-8"))
    return RuleView(
        f["id"], f["name"], f["version"], f["edition"], None, f["source"]["clause"], None,
        f["status"], f["params"],
    )  # fmt: skip


def test_letter_corpus_matches_ground_truth() -> None:
    rule = _rule("letter_clauses")
    letters = corpus(count=60, seed=26265)
    assert len(letters) == 60

    for idx, sample in enumerate(letters):
        text_lines = [letter.TextLine(line, 1, 1.0) for line in sample.lines]
        result = letter.run(text_lines, rule.params)
        for cl in result.clauses:
            expected_state = sample.labels.get(cl.clause_id)
            assert cl.state == expected_state, (
                f"Letter {idx} clause '{cl.clause_id}' expected '{expected_state}', got '{cl.state}'"
            )


def test_letter_corpus_empty_or_low_confidence() -> None:
    rule = _rule("letter_clauses")
    result_empty = letter.run([], rule.params)
    assert result_empty.overall == "needs_review"
    assert all(c.state == "absent" for c in result_empty.clauses)

    # Low confidence triggers cannot_tell on negation clauses
    lines = [
        letter.TextLine("We confirm that FDR No SB0000012345 for Rs. 35,00,000/- is held in favour of AICTE.", 1, 0.4),
        letter.TextLine("No credit facility has been or will be allowed against the deposit.", 1, 0.4),
    ]
    res_low = letter.run(lines, rule.params)
    clause_map = {c.clause_id: c.state for c in res_low.clauses}
    assert clause_map["no_facility"] == "cannot_tell"
