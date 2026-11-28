"""Export independently validated aggregates and prospectively selected replays."""

from pathlib import Path
import gzip
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    validation = json.loads((ROOT / "results/validation.json").read_text())
    study_path = ROOT / "results/study.json"
    study = json.loads(study_path.read_text())
    assert validation["result"] == "pass"
    assert validation["study_sha256"] == sha(study_path)
    assert not study["inconclusive"]
    selected = {
        (row["regime"], row["replicate"])
        for row in json.loads((ROOT / "data/replay-ids.json").read_text())
    }
    replays = []
    with gzip.open(ROOT / "results/trajectories.jsonl.gz", "rt") as handle:
        for line in handle:
            row = json.loads(line)
            if (row["regime"], row["replicate"]) in selected:
                assert row["status"] == "ok"
                exported = {
                    key: row[key]
                    for key in (
                        "regime",
                        "replicate",
                        "policy",
                        "status",
                        "truth_bits",
                        "truth_quality",
                    )
                }
                event_keys = (
                    "arm",
                    "grid_index",
                    "observations",
                    "budget_after",
                    "retained_mask",
                    "raw_width",
                    "loss",
                    "formal_time",
                    "no_stake",
                )
                exported["events"] = [
                    {key: event[key] for key in event_keys} for event in row["events"]
                ]
                replays.append(exported)
    assert len(replays) == 16 * 7
    summary = {
        "schema": 1,
        "study_sha256": sha(study_path),
        "freeze_sha256": study["freeze_sha256"],
        "validation_sha256": sha(ROOT / "results/validation.json"),
        "receipt_sha256": study["receipt_sha256"],
        "trajectory_ids": 1024,
        "rows": 7168,
        "regimes": study["regimes"],
        "aggregate_mean_loss": study["aggregate_mean_loss"],
        "primary": study["primary"],
        "bootstrap_interval95": study["bootstrap"]["interval95"],
        "bootstrap_draws": study["bootstrap"]["draws"],
        "elapsed_seconds": study["elapsed_seconds"],
        "started_utc": study["started_utc"],
        "finished_utc": study["finished_utc"],
        "independent_validation": validation,
    }
    target = ROOT / "website/data"
    target.mkdir(parents=True, exist_ok=True)
    for name, value in (("summary", summary), ("replays", replays)):
        (target / f"{name}.json").write_text(
            json.dumps(value, separators=(",", ":"), allow_nan=False) + "\n"
        )
    print(json.dumps({"summary": "validated", "selected_replays": len(replays)}))


if __name__ == "__main__":
    main()
