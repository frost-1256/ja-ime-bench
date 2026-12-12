#!/usr/bin/env python3
"""Score predictions for a JSONL benchmark set and report accuracy and speed."""

from __future__ import annotations

import argparse
import json
import math
import sys
from collections import OrderedDict
from pathlib import Path


def load_set(path: Path) -> list[dict]:
    items = []
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        try:
            items.append(json.loads(line))
        except json.JSONDecodeError as error:
            raise SystemExit(f"{path}:{line_number}: {error}") from error
    return items


def load_predictions(path: Path) -> dict[str, tuple[str, float | None]]:
    predictions = {}
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("{"):
            row = json.loads(line)
            item_id = row.get("id")
            output = row.get("output")
            ms = row.get("ms")
        else:
            fields = line.split("\t")
            if len(fields) < 2:
                raise SystemExit(f"{path}:{line_number}: expected id<TAB>output")
            item_id, output = fields[0], fields[1]
            ms = fields[2] if len(fields) > 2 else None
        if not item_id or output is None:
            raise SystemExit(f"{path}:{line_number}: missing id or output")
        if item_id in predictions:
            raise SystemExit(f"{path}:{line_number}: duplicate id {item_id}")
        predictions[item_id] = (output, float(ms) if ms not in (None, "") else None)
    return predictions


def cer(reference: str, output: str) -> float:
    output_chars = list(output)
    row = list(range(len(output_chars) + 1))
    length = 0
    for expected in reference:
        diagonal = row[0]
        length += 1
        row[0] = length
        for index, actual in enumerate(output_chars):
            above = row[index + 1]
            row[index + 1] = min(
                diagonal + (expected != actual),
                1 + row[index],
                1 + above,
            )
            diagonal = above
    return math.inf if length == 0 else row[-1] / length


def wilson(correct: int, n: int) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    z = 1.959963984540054
    p = correct / n
    z2 = z * z
    denominator = 1 + z2 / n
    center = (p + z2 / (2 * n)) / denominator
    margin = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / denominator
    return max(0.0, center - margin), min(1.0, center + margin)


class Score:
    def __init__(self) -> None:
        self.n = 0
        self.strict = 0
        self.accepted = 0
        self.sum_cer = 0.0
        self.times: list[float] = []

    def add(self, strict: bool, accepted: bool, min_cer: float, ms: float | None) -> None:
        self.n += 1
        self.strict += int(strict)
        self.accepted += int(accepted)
        self.sum_cer += min_cer
        if ms is not None:
            self.times.append(ms)

    def mean_ms(self) -> float | None:
        return sum(self.times) / len(self.times) if self.times else None

    def p95_ms(self) -> float | None:
        if not self.times:
            return None
        ordered = sorted(self.times)
        return ordered[math.ceil(0.95 * len(ordered)) - 1]


def pct(value: int, total: int) -> str:
    return f"{value}/{total} ({100 * value / total:.1f}%)" if total else "0/0"


def ms(value: float | None) -> str:
    return "-" if value is None else f"{value:.2f}"


def report(items: list[dict], predictions: dict[str, tuple[str, float | None]]) -> dict:
    expected_ids = {item["id"] for item in items}
    missing = sorted(expected_ids - predictions.keys())
    unknown = sorted(predictions.keys() - expected_ids)
    if missing:
        raise SystemExit(f"missing {len(missing)} predictions, e.g. {missing[:10]}")
    if unknown:
        raise SystemExit(f"unknown {len(unknown)} prediction ids, e.g. {unknown[:10]}")

    total = Score()
    categories: OrderedDict[str, Score] = OrderedDict()
    for item in items:
        output, time = predictions[item["id"]]
        strict = output == item["expected"][0]
        accepted = any(output == reference for reference in item["expected"])
        min_cer = min(cer(reference, output) for reference in item["expected"])
        total.add(strict, accepted, min_cer, time)
        categories.setdefault(item["category"], Score()).add(
            strict, accepted, min_cer, time
        )

    rows = []
    for category, score in categories.items():
        low, high = wilson(score.accepted, score.n)
        rows.append(
            {
                "category": category,
                "items": score.n,
                "strict": score.strict,
                "accepted": score.accepted,
                "accepted_rate": score.accepted / score.n,
                "ci_low": low,
                "ci_high": high,
                "min_cer": score.sum_cer / score.n,
                "mean_ms": score.mean_ms(),
                "p95_ms": score.p95_ms(),
            }
        )
    low, high = wilson(total.accepted, total.n)
    overall = {
        "category": "all",
        "items": total.n,
        "strict": total.strict,
        "accepted": total.accepted,
        "accepted_rate": total.accepted / total.n,
        "ci_low": low,
        "ci_high": high,
        "min_cer": total.sum_cer / total.n,
        "mean_ms": total.mean_ms(),
        "p95_ms": total.p95_ms(),
    }

    print("| Category | Items | Strict | Accepted | MinCER | Mean ms | p95 ms |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for row in rows + [overall]:
        label = f"**{row['category']}**" if row["category"] == "all" else row["category"]
        print(
            f"| {label} | {row['items']} | {pct(row['strict'], row['items'])} | "
            f"{pct(row['accepted'], row['items'])} | {100 * row['min_cer']:.2f}% | "
            f"{ms(row['mean_ms'])} | {ms(row['p95_ms'])} |"
        )
    print()
    print(
        f"all: strict {pct(overall['strict'], overall['items'])}, "
        f"accepted {pct(overall['accepted'], overall['items'])} "
        f"(95% CI {100 * overall['ci_low']:.1f}-{100 * overall['ci_high']:.1f}%), "
        f"MinCER {100 * overall['min_cer']:.2f}%, "
        f"mean {ms(overall['mean_ms'])} ms, p95 {ms(overall['p95_ms'])} ms"
    )
    return {"overall": overall, "categories": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--set", type=Path, required=True)
    parser.add_argument("--predictions", type=Path, required=True)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()

    items = load_set(args.set)
    predictions = load_predictions(args.predictions)
    result = report(items, predictions)
    if args.json:
        args.json.write_text(
            json.dumps(result, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
