"""Measure handoffs between permit processing stages from timestamped CSV rows."""

import argparse
import csv
import json
from pathlib import Path
from statistics import mean

STAGES = ("intake", "review", "issue")


def collect(path):
    """Retain the first and last timestamp observed for each application stage."""
    permits = {}
    with path.open(encoding="utf-8", newline="") as stream:
        rows = csv.DictReader(stream)
        if rows.fieldnames != ["permit", "stage", "milliseconds"]:
            raise ValueError("expected permit,stage,milliseconds CSV header")
        for line, row in enumerate(rows, start=2):
            permit, stage, stamp = row["permit"], row["stage"], row["milliseconds"]
            if None in row or not permit or stage not in STAGES or not stamp:
                raise ValueError(f"line {line}: invalid permit, stage, or timestamp")
            try:
                instant = int(stamp)
            except ValueError as error:
                raise ValueError(f"line {line}: timestamp must be integer milliseconds") from error
            stages = permits.setdefault(permit, {})
            first, last = stages.get(stage, (instant, instant))
            stages[stage] = (min(first, instant), max(last, instant))
    return permits


def duration(stages, sender, receiver):
    """Return a measured duration or a reason the handoff cannot be used."""
    if sender not in stages or receiver not in stages:
        return {"reason": "missing timestamp"}
    elapsed = stages[receiver][0] - stages[sender][1]
    if elapsed < 0:
        return {"reason": "negative interval"}
    return {"ms": elapsed}


def report(permits):
    """Summarize every configured handoff and count unusable measurements."""
    result = {}
    for sender, receiver in zip(STAGES, STAGES[1:]):
        details = {permit: duration(stages, sender, receiver)
                   for permit, stages in permits.items()}
        valid = [item["ms"] for item in details.values() if "ms" in item]
        result[f"{sender}->{receiver}"] = {
            "by_permit": details, "valid": len(valid), "excluded": len(details) - len(valid),
            "min_ms": min(valid) if valid else None, "max_ms": max(valid) if valid else None,
            "mean_ms": mean(valid) if valid else None,
        }
    return result


def main():
    """Read synthetic permit timelines and print the handoff report."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("timestamps", type=Path)
    args = parser.parse_args()
    try:
        data = report(collect(args.timestamps))
    except (OSError, ValueError, csv.Error) as error:
        parser.error(str(error))
    print(json.dumps(data, sort_keys=True))


if __name__ == "__main__":
    main()
