#!/usr/bin/env python3
"""Validate the checked-in benchmark sets without running an IME."""

from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

HOLDOUT_COUNTS = {
    "wikipedia-new": 48,
    "wikipedia-edit": 19,
    "github": 17,
}

BENCH_COUNTS = {
    "chat": 37,
    "email": 36,
    "schedule": 36,
    "life": 36,
    "work": 36,
    "tech": 36,
    "news": 36,
    "study": 37,
    "numbers": 50,
    "proper": 50,
    "idioms": 30,
    "names": 50,
    "classical": 30,
}

STANDARD_COUNTS = {
    "chat": 50,
    "email": 50,
    "schedule": 50,
    "life": 50,
    "work": 50,
    "tech": 50,
    "news": 50,
    "study": 50,
}


def load(path: Path) -> list[dict]:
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


def is_reading_char(ch: str) -> bool:
    return (
        "\u3041" <= ch <= "\u3096"
        or ch == "ー"
        or ch in "、。！？%％＝・"
        or ch.isascii() and ch.isdigit()
    )


def check_common(path: Path, items: list[dict], *, variants: bool) -> None:
    ids = set()
    readings = set()
    expected_sentences = set()
    for item in items:
        item_id = item.get("id")
        category = item.get("category")
        reading = item.get("reading")
        expected = item.get("expected")
        if not item_id or not category or not reading or not expected:
            raise SystemExit(f"{path}: incomplete item: {item}")
        if item_id in ids:
            raise SystemExit(f"{path}: duplicate id {item_id}")
        ids.add(item_id)
        if reading in readings:
            raise SystemExit(f"{path}: duplicate reading in {item_id}")
        readings.add(reading)
        if not all(is_reading_char(ch) for ch in reading):
            raise SystemExit(f"{path}: non-kana reading in {item_id}: {reading}")
        if not item_id.startswith(category + "-"):
            raise SystemExit(f"{path}: id/category mismatch in {item_id}")
        if not variants and len(expected) != 1:
            raise SystemExit(f"{path}: {item_id} must have exactly one reference")
        if variants and len(expected) > 2:
            raise SystemExit(f"{path}: {item_id} has too many references")
        if len(set(expected)) != len(expected):
            raise SystemExit(f"{path}: duplicate reference in {item_id}")
        for reference in expected:
            if not reference or any(ch.isspace() for ch in reference):
                raise SystemExit(f"{path}: bad reference in {item_id}")
            if reference in expected_sentences:
                raise SystemExit(f"{path}: duplicate reference in {item_id}")
            expected_sentences.add(reference)


def check_holdout(path: Path, items: list[dict]) -> None:
    ids = set()
    readings = set()
    expected_sentences = set()
    for item in items:
        item_id = item.get("id")
        category = item.get("category")
        reading = item.get("reading")
        expected = item.get("expected")
        source = item.get("source")
        if not item_id or not category or not reading or not expected or not source:
            raise SystemExit(f"{path}: incomplete item: {item}")
        if item_id in ids:
            raise SystemExit(f"{path}: duplicate id {item_id}")
        ids.add(item_id)
        if reading in readings:
            raise SystemExit(f"{path}: duplicate reading in {item_id}")
        readings.add(reading)
        if not all(is_reading_char(ch) for ch in reading):
            raise SystemExit(f"{path}: non-kana reading in {item_id}: {reading}")
        if len(expected) != 1:
            raise SystemExit(f"{path}: {item_id} must have exactly one reference")
        sentence = expected[0]
        if not sentence or any(ch.isspace() for ch in sentence):
            raise SystemExit(f"{path}: bad reference in {item_id}")
        if sentence in expected_sentences:
            raise SystemExit(f"{path}: duplicate reference in {item_id}")
        expected_sentences.add(sentence)
        if not source.get("license"):
            raise SystemExit(f"{path}: {item_id} has no source license")
        if not source.get("url"):
            raise SystemExit(f"{path}: {item_id} has no source URL")
    check_counts(path, items, HOLDOUT_COUNTS)


def check_counts(path: Path, items: list[dict], counts: dict[str, int]) -> None:
    actual = Counter(item["category"] for item in items)
    if actual != Counter(counts):
        raise SystemExit(f"{path}: category counts {dict(actual)} != {counts}")
    if len(items) != sum(counts.values()):
        raise SystemExit(f"{path}: {len(items)} items, expected {sum(counts.values())}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()

    bench_path = args.root / "sets" / "bench500.jsonl"
    standard_path = args.root / "sets" / "standard.jsonl"
    holdout_path = args.root / "sets" / "holdout-2026-12.jsonl"

    bench = load(bench_path)
    check_common(bench_path, bench, variants=False)
    check_counts(bench_path, bench, BENCH_COUNTS)

    standard = load(standard_path)
    check_common(standard_path, standard, variants=True)
    check_counts(standard_path, standard, STANDARD_COUNTS)

    holdout = load(holdout_path)
    check_holdout(holdout_path, holdout)

    print(f"{bench_path.name}: {len(bench)} items, {len(BENCH_COUNTS)} categories")
    print(f"{standard_path.name}: {len(standard)} items, {len(STANDARD_COUNTS)} categories")
    print(f"{holdout_path.name}: {len(holdout)} items, {len(HOLDOUT_COUNTS)} categories")
    print("ok")


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
