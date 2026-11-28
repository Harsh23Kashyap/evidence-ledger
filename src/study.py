"""Run the sealed complete simulation after the separate launch/absence review."""

import argparse
from datetime import datetime, timezone
import gzip
import json
import math
from pathlib import Path
from time import perf_counter

from src.core import POLICIES
from src.data import make_oracle
from src.evaluate import summarize
from src.experiment import schedule
from src.freeze import digest, git, refuse_existing_outputs, verify

BASE = Path(__file__).resolve().parents[1]


def safe_json(value):
    if isinstance(value, float) and not math.isfinite(value):
        return {"nonfinite": repr(value)}
    if isinstance(value, dict):
        return {key: safe_json(item) for key, item in value.items()}
    if isinstance(value, (tuple, list)):
        return [safe_json(item) for item in value]
    return value


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--gate", type=Path, required=True)
    arguments = parser.parse_args()
    manifest_hash = verify(BASE, arguments.gate)
    refuse_existing_outputs(BASE)
    ids = json.loads((BASE / "data/trajectory-ids.json").read_text())
    if (
        len(ids) != 1024
        or len({(row["regime"], row["replicate"]) for row in ids}) != 1024
    ):
        raise ValueError("Incomplete frozen trajectory inventory")
    (BASE / "analysis/local").mkdir(parents=True, exist_ok=True)
    (BASE / "results").mkdir(exist_ok=True)
    started = datetime.now(timezone.utc).isoformat()
    lock = {
        "started_utc": started,
        "head": git(BASE, "rev-parse", "HEAD").decode().strip(),
        "freeze_sha256": manifest_hash,
        "gate_sha256": digest(arguments.gate),
        "outputs_absent_before_lock": True,
    }
    with (BASE / "analysis/local/study.lock").open("x") as handle:
        handle.write(json.dumps(lock, indent=2) + "\n")
    receipts = BASE / "results/trajectories.jsonl.gz"
    records = []
    clock = perf_counter()
    with receipts.open("xb") as raw, gzip.GzipFile(
        filename="", fileobj=raw, mode="wb", mtime=0
    ) as stream:
        for number, identity in enumerate(ids, 1):
            for policy in POLICIES:
                row = {
                    "regime": identity["regime"],
                    "replicate": identity["replicate"],
                    "policy": policy,
                }
                try:
                    oracle = make_oracle(
                        identity["regime_index"], identity["replicate"]
                    )
                    result = schedule(oracle, policy)
                    row.update(result)
                    row["truth_bits"] = (
                        (oracle.probabilities > 0.5).astype(int).tolist()
                    )
                    row["truth_quality"] = sum(row["truth_bits"]) / 4
                except Exception as exception:
                    row.update(
                        {
                            "status": "error",
                            "error": {
                                "type": type(exception).__name__,
                                "message": str(exception),
                            },
                        }
                    )
                row = safe_json(row)
                stream.write(
                    (
                        json.dumps(row, separators=(",", ":"), allow_nan=False) + "\n"
                    ).encode()
                )
                records.append(row)
            if number % 64 == 0:
                stream.flush()
                print(
                    json.dumps(
                        {
                            "trajectory_ids": number,
                            "of": len(ids),
                            "elapsed_seconds": perf_counter() - clock,
                        }
                    ),
                    flush=True,
                )
    result = summarize(records)
    result.update(
        {
            "freeze_sha256": manifest_hash,
            "started_utc": started,
            "finished_utc": datetime.now(timezone.utc).isoformat(),
            "elapsed_seconds": perf_counter() - clock,
            "receipt_sha256": digest(receipts),
            "receipt_rows": len(records),
            "validation_required": "Independent complete replay, action/oracle checks and exact audit of any near-boundary candidate precede a final research claim",
        }
    )
    with (BASE / "results/study.json").open("x") as handle:
        handle.write(json.dumps(result, indent=2, allow_nan=False) + "\n")
    print(
        json.dumps(
            {
                "finished": True,
                "rows": len(records),
                "inconclusive": result["inconclusive"],
                "elapsed_seconds": result["elapsed_seconds"],
            }
        ),
        flush=True,
    )


if __name__ == "__main__":
    main()
