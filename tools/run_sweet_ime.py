#!/usr/bin/env python3
"""Run the Sweet IME CLI on a benchmark set and report accuracy and speed."""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from score import load_predictions, load_set, report


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cli", type=Path, required=True, help="path to sweet-cli")
    parser.add_argument("--dict", type=Path, required=True, help="path to a .dict file")
    parser.add_argument(
        "--set",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "sets" / "bench500.jsonl",
    )
    parser.add_argument("--zenz", type=Path, help="optional zenz model (.swz)")
    parser.add_argument("--json", type=Path, help="write the summary as JSON")
    parser.add_argument("--dump", type=Path, help="keep the raw per-item dump here")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory(prefix="ja-ime-bench-") as temp_dir:
        dump = Path(temp_dir) / "dump.jsonl"
        env = os.environ.copy()
        env["SWEET_DUMP"] = str(dump)
        if args.zenz:
            env["SWEET_ZENZ"] = str(args.zenz)

        command = [
            str(args.cli),
            str(args.dict),
            "eval-practical",
            str(args.set),
        ]
        process = subprocess.run(
            command,
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        if process.stdout:
            print(process.stdout, end="")
        if process.stderr:
            print(process.stderr, end="", file=sys.stderr)
        if process.returncode != 0:
            print(
                "sweet-cli failed. This runner needs the `eval-practical` command "
                "from the Sweet IME benchmark-runner changes.",
                file=sys.stderr,
            )
            raise SystemExit(process.returncode)
        if not dump.exists():
            print("sweet-cli did not write SWEET_DUMP", file=sys.stderr)
            raise SystemExit(1)

        if args.dump:
            args.dump.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(dump, args.dump)

        items = load_set(args.set)
        predictions = load_predictions(dump)
        result = report(items, predictions)
        if args.json:
            import json

            args.json.write_text(
                json.dumps(result, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )


if __name__ == "__main__":
    try:
        main()
    except BrokenPipeError:
        sys.exit(0)
