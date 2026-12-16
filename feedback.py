"""Summarize voluntarily shared ScopeCheck exercises offline. No file contents in errors."""
import argparse
import json
from collections import Counter
from pathlib import Path

from policy import ROLES

FIELDS = {"format", "synthetic", "setting", "answers", "feedback", "aggregate_consent"}
DECISIONS = {"group": "pause", "repair": "continue", "old": "evidence"}
OPTIONS = {
    "manages": {"yes", "sometimes", "no"},
    "assistant": {"yes", "no", "unknown"},
    "experience": {"yes", "no", "unknown"},
    "clarity": {"labels", "proof", "steps", "none", "other"},
    "followup": {"yes", "maybe", "no"},
}


def reject_duplicates(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError("Duplicate fields")
    return obj


def decode(raw):
    """Only accept the small, fixed-choice export. Reject names, notes and unknown keys."""
    if len(raw) > 4096:
        raise ValueError("File too large")
    item = json.loads(raw, object_pairs_hook=reject_duplicates)
    if not (isinstance(item, dict) and set(item) == FIELDS and
            item["format"] == "scopecheck/feedback-1" and item["synthetic"] is True and
            isinstance(item["setting"], str) and item["setting"] in ROLES and
            type(item["aggregate_consent"]) is bool):
        raise ValueError("Unexpected format")
    answers, feedback = item["answers"], item["feedback"]
    if not (isinstance(answers, dict) and set(answers) == set(DECISIONS)
            and all(v in DECISIONS.values() for v in answers.values())):
        raise ValueError("Unexpected decisions")
    if not (isinstance(feedback, dict) and set(feedback) == set(OPTIONS) and
            all(isinstance(v, str) and v in OPTIONS[k] | {"skip"} for k, v in feedback.items())):
        raise ValueError("Unexpected feedback")
    return item


def summarize(paths):
    """Count files, never infer participants, customers or permission to contact."""
    counts = {k: Counter() for k in OPTIONS}
    matched = Counter({key: 0 for key in DECISIONS})
    seen = set()
    included = invalid = excluded = repeated = 0
    for path in paths:
        try:
            identity = path.resolve()
            if identity in seen:
                repeated += 1
                continue
            seen.add(identity)
            if not path.is_file() or path.suffix.lower() != ".json":
                raise ValueError("Expected a JSON file")
            with path.open("rb") as stream:
                item = decode(stream.read(4097))
        except (ValueError, OSError, RecursionError, RuntimeError):
            invalid += 1
            continue
        if not item["aggregate_consent"]:
            excluded += 1
            continue
        included += 1
        for case, answer in item["answers"].items():
            matched[case] += int(answer == DECISIONS[case])
        for key, response in item["feedback"].items():
            counts[key][response] += 1
    return {"consented_files": included, "excluded_no_consent": excluded, "invalid": invalid,
            "repeated_path": repeated, "decisions_matching_rule": dict(matched),
            "response_counts": {k: dict(v) for k, v in counts.items()},
            "scope": "Fictional exercises only. Counts represent files. No identity or deployment verified."}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs="+", type=Path)
    result = summarize(parser.parse_args().files)
    print(json.dumps(result, indent=2, sort_keys=True))
    if result["invalid"]:
        raise SystemExit(1)
