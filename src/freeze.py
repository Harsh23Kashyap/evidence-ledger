"""Prospective Git/input verification and a separate coordinating-agent launch gate."""

from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import platform
import subprocess


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def environment():
    return {
        "python": platform.python_version(),
        "packages": {
            name: importlib.metadata.version(name) for name in ("numpy", "scipy")
        },
    }


def git(base, *arguments):
    return subprocess.check_output(["git", *arguments], cwd=base)


def input_paths(base):
    names = (base / "FREEZE_INPUTS.txt").read_text().splitlines()
    if not names or len(names) != len(set(names)):
        raise ValueError("Empty or duplicated scientific input list")
    for name in names:
        path = base / name
        if (
            not name
            or Path(name).is_absolute()
            or ".." in Path(name).parts
            or path.is_symlink()
        ):
            raise ValueError("Unsafe scientific input path")
        if (
            not path.is_file()
            or path.resolve().parent.is_relative_to(base.resolve()) is False
        ):
            raise ValueError("Missing or external scientific input")
    return names


def seal(base):
    commit = git(base, "rev-parse", "HEAD").decode().strip()
    names = input_paths(base)
    hashes = {}
    for name in names:
        data = (base / name).read_bytes()
        if git(base, "show", commit + ":" + name) != data:
            raise ValueError(f"Uncommitted scientific input: {name}")
        hashes[name] = hashlib.sha256(data).hexdigest()
    record = {"input_commit": commit, "files": hashes, "environment": environment()}
    with (base / "freeze.json").open("x") as handle:
        handle.write(json.dumps(record, indent=2) + "\n")
    return digest(base / "freeze.json")


def verify(base, gate=None):
    record = json.loads((base / "freeze.json").read_text())
    names = input_paths(base)
    if set(names) != set(record["files"]):
        raise ValueError("Scientific input manifest changed")
    for name in names:
        if digest(base / name) != record["files"][name]:
            raise ValueError(f"Changed scientific input: {name}")
        if (
            hashlib.sha256(
                git(base, "show", record["input_commit"] + ":" + name)
            ).hexdigest()
            != record["files"][name]
        ):
            raise ValueError(f"Original Git input differs: {name}")
    if environment() != record["environment"]:
        raise ValueError("Frozen Python/dependency environment changed")
    manifest_hash = digest(base / "freeze.json")
    if gate is not None:
        approval = json.loads(Path(gate).read_text())
        if (
            approval.get("authorized") is not True
            or approval.get("outcomes_absent") is not True
        ):
            raise ValueError("Missing current launch and absence approval")
        if approval.get("freeze_sha256") != manifest_hash:
            raise ValueError("Launch approval belongs to a different manifest")
        head = git(base, "rev-parse", "HEAD").decode().strip()
        if approval.get("head") != head:
            raise ValueError("Launch approval belongs to a different Git head")
        if git(base, "show", "HEAD:freeze.json") != (base / "freeze.json").read_bytes():
            raise ValueError("Manifest must be committed before launch")
        observed = datetime.fromisoformat(
            approval["observed_utc"].replace("Z", "+00:00")
        )
        if observed.tzinfo is None or observed > datetime.now(timezone.utc):
            raise ValueError("Invalid approval timestamp")
    return manifest_hash


def refuse_existing_outputs(base):
    for name in (
        "results/study.json",
        "results/trajectories.jsonl.gz",
        "analysis/local/study.lock",
    ):
        if (base / name).exists():
            raise FileExistsError(f"Existing scientific execution path: {name}")
