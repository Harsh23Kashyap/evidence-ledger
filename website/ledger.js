const abs = (n) => (n < 0n ? -n : n);
export function matchesReplay(regime, replicate, query) {
  return `${regime} trajectory ${String(replicate + 1).padStart(3, "0")}`
    .toLowerCase()
    .includes(query.trim().toLowerCase());
}
function gcd(a, b) {
  while (b) [a, b] = [b, a % b];
  return abs(a);
}

export class Rational {
  constructor(n, d = 1n) {
    n = BigInt(n);
    d = BigInt(d);
    if (!d) throw new RangeError("Zero denominator");
    if (d < 0n) {
      n = -n;
      d = -d;
    }
    const factor = gcd(n, d);
    this.n = n / factor;
    this.d = d / factor;
  }
  add(b) {
    return new Rational(this.n * b.d + b.n * this.d, this.d * b.d);
  }
  sub(b) {
    return new Rational(this.n * b.d - b.n * this.d, this.d * b.d);
  }
  mul(b) {
    return new Rational(this.n * b.n, this.d * b.d);
  }
  less(b) {
    return this.n * b.d < b.n * this.d;
  }
  number() {
    return Number(this.n) / Number(this.d);
  }
}
const q = (n, d = 1) => new Rational(n, d);
const power = (base, exponent) => {
  let result = q(1);
  for (let i = 0; i < exponent; i++) result = result.mul(base);
  return result;
};

export class AuthoredLedger {
  constructor() {
    this.common = q(1);
    this.excess = Array.from({ length: 4 }, () => q(0));
    this.reverse = Array.from({ length: 4 }, () => q(0));
    this.spent = 0;
    this.events = [];
  }
  buy(arm, grid, positives) {
    if (
      ![arm, grid, positives].every(Number.isInteger) ||
      arm < 0 ||
      arm > 3 ||
      grid < 0 ||
      grid > 32 ||
      positives < 0 ||
      positives > 4
    )
      throw new RangeError("Invalid authored block");
    const cost = 4 * [1, 2, 4, 8][arm];
    if (this.spent + cost > 64)
      throw new RangeError("The authored example has a 64-unit budget");
    if (!this.common.less(q(10)) && grid !== 0)
      throw new RangeError(
        "At common wealth 10 or higher, the declared branch requires zero transfer",
      );
    const transfer = this.common.mul(q(grid, 32));
    const first = this.excess[arm]
      .add(transfer)
      .mul(power(q(1, 5), positives))
      .mul(power(q(9, 5), 4 - positives));
    const second = this.reverse[arm]
      .add(transfer)
      .mul(power(q(9, 5), positives))
      .mul(power(q(1, 5), 4 - positives));
    const recovered = first.less(second) ? first : second;
    this.common = this.common.sub(transfer).add(recovered);
    this.excess[arm] = first.sub(recovered);
    this.reverse[arm] = second.sub(recovered);
    this.spent += cost;
    this.events.push({ arm, grid, positives, cost });
    return this.snapshot();
  }
  snapshot() {
    let mask = 0;
    const values = [];
    for (let world = 0; world < 16; world++) {
      let wealth = this.common;
      for (let arm = 0; arm < 4; arm++)
        wealth = wealth.add(
          world & (1 << (3 - arm)) ? this.excess[arm] : this.reverse[arm],
        );
      if (wealth.less(q(10))) {
        mask |= 1 << world;
        values.push(
          world
            .toString(2)
            .split("")
            .filter((bit) => bit === "1").length / 4,
        );
      }
    }
    const qualities = [...new Set(values)].sort((a, b) => a - b);
    return {
      mask,
      qualities,
      spent: this.spent,
      width: qualities.length ? qualities.at(-1) - qualities[0] : 0,
      loss: qualities.length ? qualities.at(-1) - qualities[0] : 1,
      common: this.common.number(),
    };
  }
}
