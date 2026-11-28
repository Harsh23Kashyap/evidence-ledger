import { test } from "node:test";
import assert from "node:assert/strict";
import { AuthoredLedger, Rational, matchesReplay } from "../website/ledger.js";

test("replay filtering checks each prospective ID rather than only the displayed trace", () => {
  assert.equal(
    matchesReplay("half-cheap-independent", 0, "Trajectory 002"),
    false,
  );
  assert.equal(
    matchesReplay("half-cheap-independent", 1, "Trajectory 002"),
    true,
  );
  assert.equal(
    matchesReplay("half-cheap-independent", 0, " HALF-CHEAP "),
    true,
  );
  assert.equal(matchesReplay("half-cheap-independent", 1, "unmatched"), false);
});

test("authored two-block example retains exactly the declared worlds", () => {
  const ledger = new AuthoredLedger();
  assert.deepEqual(ledger.snapshot().qualities, [0, 0.25, 0.5, 0.75, 1]);
  assert.equal(ledger.buy(0, 16, 0).mask, 65535);
  assert.deepEqual(ledger.buy(0, 16, 0), {
    mask: 255,
    qualities: [0, 0.25, 0.5, 0.75],
    spent: 8,
    width: 0.75,
    loss: 0.75,
    common: 0.25080064,
  });
});
test("exact comparisons preserve strict wealth boundary", () => {
  assert.equal(new Rational(10).less(new Rational(10)), false);
  assert.equal(
    new Rational(99999999999999999999n, 10000000000000000000n).less(
      new Rational(10),
    ),
    true,
  );
});
test("authored inputs, budget and post-threshold branch are enforced", () => {
  const ledger = new AuthoredLedger();
  assert.throws(() => ledger.buy(0, 33, 2));
  assert.throws(() => ledger.buy(1, 16, 2.5));
  ledger.buy(3, 0, 2);
  ledger.buy(3, 0, 2);
  assert.throws(() => ledger.buy(0, 0, 2), /64-unit/);
  const threshold = new AuthoredLedger();
  threshold.common = new Rational(10);
  assert.throws(() => threshold.buy(0, 1, 2), /zero transfer/);
  assert.equal(threshold.snapshot().mask, 0);
  assert.equal(threshold.snapshot().width, 0);
  assert.equal(threshold.snapshot().loss, 1);
});
