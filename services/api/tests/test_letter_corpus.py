"""Letter check on the labelled synthetic corpus (tools/letters.py). Labels come from the
generator, so these numbers are about synthetic letters only."""

import json
from collections import Counter
from pathlib import Path

from tools.letters import PHRASES, corpus

from app.pipeline import letter

PARAMS = json.loads(
    (Path(__file__).parents[1] / "app/rules/files/letter_clauses.json").read_text(encoding="utf-8")
)["params"]


def test_corpus_per_clause_accuracy_and_no_false_present() -> None:
    letters = corpus(60)
    assert len(letters) >= 50
    right, total, false_present = Counter[str](), Counter[str](), Counter[str]()
    for item in letters:
        lines = [letter.TextLine(t, 1, 1.0) for t in item.lines]
        found = {c.clause_id: c.state for c in letter.run(lines, PARAMS).clauses}
        for clause, expected in item.labels.items():
            total[clause] += 1
            right[clause] += found[clause] == expected
            # The safety property: a weakened, contradicted or missing clause is never "present".
            false_present[clause] += expected != "present" and found[clause] == "present"
    print({c: f"{right[c]}/{total[c]}" for c in PHRASES})  # counts, synthetic only
    assert sum(false_present.values()) == 0, false_present
    for clause in PHRASES:
        assert right[clause] / total[clause] >= 0.9, (clause, right[clause], total[clause])
