"""Write IDs and source metadata without generating hidden trajectories."""

import hashlib
import json
from pathlib import Path

from src.data import inventory

BASE = Path(__file__).resolve().parents[1]


def main():
    folder = BASE / "data"
    folder.mkdir(exist_ok=True)
    rows = inventory()
    (folder / "trajectory-ids.json").write_text(json.dumps(rows, indent=2) + "\n")
    selected = [row for row in rows if row["replicate"] < 2]
    (folder / "replay-ids.json").write_text(json.dumps(selected, indent=2) + "\n")
    sources = [
        (
            "https://arxiv.org/pdf/2611.31539v1",
            "papers/agent-evaluation-2611.31539v1.pdf",
        ),
        ("https://arxiv.org/src/2611.31539v1", "sources/arxiv-source-2611.31539v1.bin"),
    ]
    metadata = []
    for url, local in sources:
        value = (BASE / local).read_bytes()
        metadata.append(
            {
                "url": url,
                "bytes": len(value),
                "sha256": hashlib.sha256(value).hexdigest(),
                "redistributed": False,
            }
        )
    (folder / "source-manifest.json").write_text(
        json.dumps(
            {
                "sources": metadata,
                "code_artifact": "No public author experiment code/data acquired; independent mathematical reconstruction",
                "simulation": "Independently authored finite model and seed inventory",
            },
            indent=2,
        )
        + "\n"
    )
    print(
        json.dumps(
            {
                "trajectory_ids": len(rows),
                "replay_ids": len(selected),
                "hidden_trajectories_generated": 0,
            }
        )
    )


if __name__ == "__main__":
    main()
