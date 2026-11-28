"""Authored regimes and an oracle that exposes only purchased fresh blocks."""

from dataclasses import dataclass
import hashlib
import json

import numpy as np

from src.core import ARMS, BLOCK, BUDGET

MASTER_SEED = 20261128
REPLICATES = 128
REGIMES = tuple(
    {
        "id": f"{scale}-{alignment}-{labels}",
        "scale": scale,
        "alignment": alignment,
        "labels": labels,
    }
    for scale in ("half", "full")
    for alignment in ("cheap", "expensive")
    for labels in ("independent", "shared")
)


def inventory():
    return [
        {
            "regime": regime["id"],
            "regime_index": index,
            "replicate": replicate,
            "seed": [MASTER_SEED, index, replicate],
        }
        for index, regime in enumerate(REGIMES)
        for replicate in range(REPLICATES)
    ]


@dataclass
class Oracle:
    probabilities: np.ndarray
    uniforms: np.ndarray
    costs: tuple = (1, 2, 4, 8)
    epoch: int = 0
    remaining: int = BUDGET

    def __post_init__(self):
        if (
            self.probabilities.shape != (ARMS,)
            or not np.isfinite(self.probabilities).all()
        ):
            raise ValueError("Invalid hidden probability vector")
        if np.any((self.probabilities < 0) | (self.probabilities > 1)):
            raise ValueError("Probabilities are outside [0,1]")
        if self.uniforms.ndim != 2 or self.uniforms.shape[1] != BLOCK:
            raise ValueError("Invalid future observation matrix")
        if not np.isfinite(self.uniforms).all() or np.any(
            (self.uniforms < 0) | (self.uniforms >= 1)
        ):
            raise ValueError("Invalid future uniform value")
        if len(self.costs) != ARMS or any(
            type(value) is not int or value <= 0 for value in self.costs
        ):
            raise ValueError("Costs must be positive integers")
        if type(self.remaining) is not int or self.remaining < 0:
            raise ValueError("Budget must be a nonnegative integer")
        if type(self.epoch) is not int or self.epoch < 0:
            raise ValueError("Invalid oracle epoch")

    def request(self, arm):
        if type(arm) is not int or arm not in range(ARMS):
            raise ValueError("Invalid arm")
        price = BLOCK * self.costs[arm]
        if price > self.remaining:
            raise ValueError("Unaffordable block")
        if self.epoch >= len(self.uniforms):
            raise ValueError("Oracle horizon exhausted")
        draws = self.uniforms[self.epoch]
        outcomes = (draws < self.probabilities[arm]).astype(int)
        self.epoch += 1
        self.remaining -= price
        return outcomes.tolist()


def make_oracle(regime_index, replicate):
    regime = REGIMES[regime_index]
    setup = np.random.Generator(
        np.random.PCG64(
            np.random.SeedSequence([MASTER_SEED, regime_index, replicate, 0])
        )
    )
    if regime["labels"] == "shared":
        common = int(setup.integers(0, 2))
        signs = np.bitwise_xor(common, setup.random(ARMS) < 1 / 5).astype(int)
    else:
        signs = setup.integers(0, 2, size=ARMS)
    effects = np.array([0.4, 0.3, 0.2, 0.1])
    if regime["scale"] == "half":
        effects *= 0.5
    if regime["alignment"] == "expensive":
        effects = effects[::-1]
    probabilities = 0.5 + (2 * signs - 1) * effects
    future = np.random.Generator(
        np.random.PCG64(
            np.random.SeedSequence([MASTER_SEED, regime_index, replicate, 1])
        )
    )
    uniforms = future.random((BUDGET // BLOCK, BLOCK))
    return Oracle(probabilities, uniforms)


def identity(record):
    return hashlib.sha256(
        json.dumps(record, sort_keys=True, separators=(",", ":")).encode()
    ).hexdigest()
