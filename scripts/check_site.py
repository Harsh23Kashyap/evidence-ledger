"""Check the public projection against the complete local study receipts."""

from fractions import Fraction
from html.parser import HTMLParser
from pathlib import Path
import gzip
import hashlib
import json
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]


class Markup(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = []
        self.references = []
        self.resources = []

    def handle_starttag(self, tag, attributes):
        values = dict(attributes)
        if values.get("id"):
            self.ids.append(values["id"])
        for attribute in ("aria-labelledby", "aria-describedby", "for"):
            self.references.extend(values.get(attribute, "").split())
        for attribute in ("href", "src"):
            if values.get(attribute):
                self.resources.append(values[attribute])


def check_markup():
    parsed = Markup()
    parsed.feed((ROOT / "website/index.html").read_text())
    assert len(parsed.ids) == len(set(parsed.ids)), "Duplicated static HTML ID"
    assert set(parsed.references).issubset(
        parsed.ids
    ), "Missing static label/help reference"
    for value in parsed.resources:
        url = urlparse(value)
        if url.scheme or url.netloc:
            continue
        if url.path:
            assert (ROOT / "website" / url.path).is_file(), value
        elif url.fragment:
            assert url.fragment in parsed.ids, value
    return len(parsed.ids)


def main():
    static_ids = check_markup()
    summary = json.loads((ROOT / "website/data/summary.json").read_text())
    study = json.loads((ROOT / "results/study.json").read_text())
    assert (
        summary["study_sha256"]
        == hashlib.sha256((ROOT / "results/study.json").read_bytes()).hexdigest()
    )
    assert summary["independent_validation"] == json.loads(
        (ROOT / "results/validation.json").read_text()
    )
    assert summary["independent_validation"]["result"] == "pass"
    for key in (
        "regimes",
        "aggregate_mean_loss",
        "primary",
        "elapsed_seconds",
        "freeze_sha256",
        "receipt_sha256",
    ):
        assert summary[key] == study[key], key
    assert summary["bootstrap_interval95"] == study["bootstrap"]["interval95"]
    assert summary["bootstrap_draws"] == 2000
    selected = {
        (row["regime"], row["replicate"])
        for row in json.loads((ROOT / "data/replay-ids.json").read_text())
    }
    exported = json.loads((ROOT / "website/data/replays.json").read_text())
    keys = [(row["regime"], row["replicate"], row["policy"]) for row in exported]
    policies = set(summary["aggregate_mean_loss"])
    assert len(keys) == len(set(keys)) == 112
    assert set(keys) == {
        (regime, replicate, policy)
        for regime, replicate in selected
        for policy in policies
    }
    with gzip.open(ROOT / "results/trajectories.jsonl.gz", "rt") as handle:
        source = {
            (r["regime"], r["replicate"], r["policy"]): r
            for r in map(json.loads, handle)
            if r["replicate"] < 2
        }
    checked_events = 0
    for row in exported:
        original = source[row["regime"], row["replicate"], row["policy"]]
        for key, value in row.items():
            if key != "events":
                assert value == original[key], key
        assert len(row["events"]) == len(original["events"])
        common = Fraction(1)
        first, second = [Fraction(0)] * 4, [Fraction(0)] * 4
        spent = 0
        for event, native in zip(row["events"], original["events"]):
            assert all(value == native[key] for key, value in event.items())
            arm, grid = event["arm"], event["grid_index"]
            count = sum(event["observations"])
            transfer = common * Fraction(grid, 32)
            a = (
                (first[arm] + transfer)
                * Fraction(1, 5) ** count
                * Fraction(9, 5) ** (4 - count)
            )
            b = (
                (second[arm] + transfer)
                * Fraction(9, 5) ** count
                * Fraction(1, 5) ** (4 - count)
            )
            recovered = min(a, b)
            common = common - transfer + recovered
            first[arm], second[arm] = a - recovered, b - recovered
            mask = 0
            qualities = []
            for world in range(16):
                wealth = common + sum(
                    first[i] if world & (1 << (3 - i)) else second[i] for i in range(4)
                )
                if wealth < 10:
                    mask |= 1 << world
                    qualities.append(world.bit_count() / 4)
            spent += 4 * [1, 2, 4, 8][arm]
            width = max(qualities) - min(qualities) if qualities else 0
            assert event["retained_mask"] == mask
            assert event["raw_width"] == width
            assert event["loss"] == (width if qualities else 1)
            assert event["budget_after"] == 256 - spent
            checked_events += 1
    report = {
        "result": "pass",
        "summary_fields": "equal to validated study",
        "replays": len(exported),
        "events_independently_recounted": checked_events,
        "static_unique_ids": static_ids,
        "static_label_references_and_local_links": "pass",
        "scope": "Shipping projection and exact displayed-world replay; not another source acquisition or a replacement for the complete scientific audit",
    }
    (ROOT / "results/site-validation.json").write_text(
        json.dumps(report, indent=2) + "\n"
    )
    print(json.dumps(report))


if __name__ == "__main__":
    main()
