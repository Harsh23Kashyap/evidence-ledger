"""Build the static opening and keep page editing scoped to its own styles."""

import argparse
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WEB = ROOT / "website"
POLICIES = [
    "exact_per_cost",
    "exact_blind",
    "surrogate_per_cost",
    "surrogate_blind",
    "cyclic",
    "least_spend",
    "entropy_per_cost",
]
NAMES = [
    "Exact gain / cost",
    "Exact gain, cost blind",
    "Paper surrogate / cost",
    "Paper surrogate, cost blind",
    "Cyclic acquisition",
    "Least cumulative spend",
    "Entropy / cost",
]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview", action="store_true")
    args = parser.parse_args()
    html = (WEB / "shell.html").read_text()
    html = html.replace(
        "/* SITE_STYLES */",
        (WEB / "site.css").read_text() + "\n" + (WEB / "page-tools.css").read_text(),
    )
    html = html.replace("<!-- PAGE_TOOLS -->", (WEB / "page-tools.html").read_text())
    strips = "".join(
        f'<div class="decision-strip"><span>Decision {i+1}</span><span class="counts">0+ / 0−<span class="sr-only"> positive and negative observations</span></span><span class="price">{price} / draw</span></div>'
        for i, price in enumerate([1, 2, 4, 8])
    )
    worlds = "".join(
        f'<span class="world"><span class="world-mark" aria-hidden="true">·</span><span>{i:04b}</span><span class="sr-only">retained</span></span>'
        for i in range(16)
    )
    quality = "".join(
        f'<span class="quality-value">{v}<span class="sr-only"> retained</span></span>'
        for v in ["0", "¼", "½", "¾", "1"]
    )
    methods = "".join(
        f'<label class="method-label"><input type="radio" name="method" value="{policy}" {"checked" if i==0 else ""}>{NAMES[i]}</label>'
        for i, policy in enumerate(POLICIES)
    )
    html = (
        html.replace("<!-- HERO_STRIPS -->", strips)
        .replace("<!-- HERO_WORLDS -->", worlds)
        .replace("<!-- HERO_QUALITY -->", quality)
        .replace("<!-- METHODS -->", methods)
    )
    if not args.preview:
        summary = json.loads((WEB / "data/summary.json").read_text())
        assert summary["independent_validation"]["result"] == "pass"
        primary = summary["primary"]
        best = primary["strongest_controls"][0]
        best_name = NAMES[POLICIES.index(best)]
        gain = primary["gain"] * 100
        interval = [v * 100 for v in summary["bootstrap_interval95"]]
        finding = (
            "Frozen target met" if primary["target_met"] else "Frozen target missed"
        )
        means = summary["aggregate_mean_loss"]
        copy = f"Exact gain / cost has mean loss {means[POLICIES[0]]:.3f}; the strongest control, {best_name.lower()}, has {means[best]:.3f}. The frozen target requires at least 5 pp plus uncertainty and coverage gates."
        html = html.replace("Awaiting independent audit", finding).replace(
            "The saved study will be shown after complete receipt validation.", copy
        )
        html = html.replace(
            '<strong id="gain">—</strong>', f'<strong id="gain">{gain:+.2f} pp</strong>'
        ).replace(
            "Paired 95% interval</p>",
            f"Paired 95% interval: {interval[0]:.2f} to {interval[1]:.2f} pp</p>",
        )
    (WEB / "index.html").write_text(html)
    print(
        "Built preview"
        if args.preview
        else "Built opening from independently validated summary"
    )


if __name__ == "__main__":
    main()
