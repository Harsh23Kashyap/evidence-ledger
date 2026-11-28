import { AuthoredLedger, matchesReplay } from "./ledger.js";

export const POLICIES = [
  "exact_per_cost",
  "exact_blind",
  "surrogate_per_cost",
  "surrogate_blind",
  "cyclic",
  "least_spend",
  "entropy_per_cost",
];
export const NAMES = {
  exact_per_cost: "Exact gain / cost",
  exact_blind: "Exact gain, cost blind",
  surrogate_per_cost: "Paper surrogate / cost",
  surrogate_blind: "Paper surrogate, cost blind",
  cyclic: "Cyclic acquisition",
  least_spend: "Least cumulative spend",
  entropy_per_cost: "Entropy / cost",
};
const $ = (id) => document.getElementById(id);
const fraction = (value) => ["0", "¼", "½", "¾", "1"][Math.round(value * 4)];
const percent = (value) =>
  new Intl.NumberFormat("en", {
    style: "percent",
    maximumFractionDigits: 1,
  }).format(value);
const decimal = (value) =>
  new Intl.NumberFormat("en", {
    minimumFractionDigits: 3,
    maximumFractionDigits: 3,
  }).format(value);
const integer = (value) => new Intl.NumberFormat("en").format(value);
const escapeHTML = (value) =>
  String(value).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
const reduced = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
let summary,
  replays,
  loading,
  timer = null;
let state = {
  scale: "half",
  alignment: "cheap",
  dependence: "independent",
  method: POLICIES[0],
  replicate: 0,
  step: 0,
  revealed: false,
};
let hero = new AuthoredLedger(),
  exercise = new AuthoredLedger();

function worldHTML(mask) {
  return Array.from(
    { length: 16 },
    (_, i) =>
      `<span class="world${mask & (1 << i) ? "" : " rejected"}"><span class="world-mark" aria-hidden="true">${mask & (1 << i) ? "·" : "×"}</span><span>${i.toString(2).padStart(4, "0")}</span><span class="sr-only">${mask & (1 << i) ? "retained" : "excluded"}</span></span>`,
  ).join("");
}
function qualityHTML(values) {
  return [0, 0.25, 0.5, 0.75, 1]
    .map(
      (v) =>
        `<span class="quality-value${values.includes(v) ? "" : " removed"}">${fraction(v)}<span class="sr-only"> ${values.includes(v) ? "retained" : "absent"}</span></span>`,
    )
    .join("");
}
function updateWorlds(prefix, mask, qualities) {
  const previous = [...$(prefix + "-worlds").children].map(
    (node) => !node.classList.contains("rejected"),
  );
  $(prefix + "-worlds").innerHTML = worldHTML(mask);
  $(prefix + "-quality").innerHTML = qualityHTML(qualities);
  if (!reduced())
    [...$(prefix + "-worlds").children].forEach((node, index) => {
      if (previous[index] && !(mask & (1 << index)))
        node.animate(
          [
            { transform: "scale(1)", opacity: 1 },
            { transform: "scale(.9)", opacity: 0.45, offset: 0.6 },
            { transform: "scale(.96)", opacity: 1 },
          ],
          { duration: 400, easing: "cubic-bezier(.2,.7,.2,1)" },
        );
    });
  if ($(prefix + "-kept"))
    $(prefix + "-kept").textContent = String(
      mask.toString(2).replaceAll("0", "").length,
    );
}
function strips(prefix, positives, negatives, active = -1) {
  $(prefix + "-strips").innerHTML = [1, 2, 4, 8]
    .map(
      (price, i) =>
        `<div class="decision-strip${i === active ? " current" : ""}"><span>Decision ${i + 1}</span><span class="counts">${positives[i]}+ / ${negatives[i]}−<span class="sr-only"> positive and negative observations</span></span><span class="price">${price} / draw</span></div>`,
    )
    .join("");
}
function heroRender(animate = false) {
  const snap = hero.snapshot();
  updateWorlds("hero", snap.mask, snap.qualities);
  strips(
    "hero",
    [0, 0, 0, 0],
    [hero.events.length * 4, 0, 0, 0],
    hero.events.length ? 0 : -1,
  );
  $("hero-status").textContent =
    hero.events.length === 0
      ? "Neutral declaration: all sixteen worlds remain."
      : hero.events.length === 1
        ? "One authored four-negative block: cost 4, all sixteen worlds remain."
        : "Two authored four-negative blocks: cost 8, eight worlds remain; quality 1 is excluded.";
  $("hero-next").textContent =
    hero.events.length === 2 ? "Reset example" : "Buy four observations";
  if (animate && !reduced()) {
    const bead = $("hero-bead");
    bead.animate(
      [
        { transform: "translate(0,0)", opacity: 0 },
        { transform: "translate(0,12px)", opacity: 1, offset: 0.2 },
        { transform: "translate(240px,20px)", opacity: 1, offset: 0.8 },
        { transform: "translate(240px,48px)", opacity: 0 },
      ],
      { duration: 600, easing: "cubic-bezier(.2,.7,.2,1)" },
    );
  }
}
function stop() {
  if (timer) clearInterval(timer);
  timer = null;
  if ($("pause")) $("pause").disabled = true;
}
function currentRow() {
  if (!replays) return null;
  return replays.find(
    (r) =>
      r.regime === `${state.scale}-${state.alignment}-${state.dependence}` &&
      r.policy === state.method &&
      r.replicate === state.replicate,
  );
}
function currentSnapshot(row) {
  const events = row.events.slice(0, state.step),
    last = events.at(-1);
  const positives = [0, 0, 0, 0],
    negatives = [0, 0, 0, 0];
  for (const event of events) {
    const n = event.observations.reduce((a, b) => a + b, 0);
    positives[event.arm] += n;
    negatives[event.arm] += 4 - n;
  }
  const mask = last ? last.retained_mask : 65535;
  const qualities = [
    ...new Set(
      Array.from({ length: 16 }, (_, i) =>
        mask & (1 << i) ? i.toString(2).replaceAll("0", "").length / 4 : null,
      ).filter((v) => v !== null),
    ),
  ].sort((a, b) => a - b);
  return {
    events,
    last,
    positives,
    negatives,
    mask,
    qualities,
    spent: last ? 256 - last.budget_after : 0,
    loss: last ? last.loss : 1,
    width: last ? last.raw_width : 1,
  };
}
function renderReplay(announce = true) {
  const row = currentRow();
  const query = $("case-search").value.trim().toLowerCase();
  const matches = [0, 1].map(
    (replicate) => !!row && matchesReplay(row.regime, replicate, query),
  );
  $("empty-search").hidden = !row || matches.some(Boolean);
  $("case-0").hidden = !!row && !matches[0];
  $("case-1").hidden = !!row && !matches[1];
  if (!row) return;
  state.step = Math.min(state.step, row.events.length);
  const snap = currentSnapshot(row);
  $("replay-label").textContent =
    `${row.regime} · ${NAMES[row.policy]} · trajectory ${state.replicate === 0 ? "001" : "002"}`;
  $("case-0").setAttribute("aria-pressed", String(state.replicate === 0));
  $("case-1").setAttribute("aria-pressed", String(state.replicate === 1));
  $("step").max = String(row.events.length);
  $("step").value = String(state.step);
  $("step-value").textContent = `${state.step} / ${row.events.length}`;
  $("previous").disabled = state.step === 0;
  $("next").disabled = state.step === row.events.length;
  $("play").disabled = !!timer || state.step === row.events.length;
  $("pause").disabled = !timer;
  strips("replay", snap.positives, snap.negatives, snap.last?.arm ?? -1);
  updateWorlds("replay", snap.mask, snap.qualities);
  $("spent").textContent = `${snap.spent} / 256`;
  $("cost-label").textContent = `${snap.spent} spent`;
  $("replay-cost").style.transform = `scaleX(${snap.spent / 256})`;
  $("qualities").textContent = snap.qualities.length
    ? `{${snap.qualities.map(fraction).join(", ")}}`
    : "∅ (empty)";
  $("loss").textContent = decimal(snap.loss);
  $("raw-width").textContent = decimal(snap.width);
  const finished = state.step === row.events.length;
  const message = !snap.last
    ? "Neutral declarations only: no evidence has been purchased."
    : `Block ${state.step}: decision ${snap.last.arm + 1}, ${snap.last.observations.reduce((a, b) => a + b, 0)} positive / ${4 - snap.last.observations.reduce((a, b) => a + b, 0)} negative, transfer ${snap.last.grid_index}/32; ${snap.spent} cost spent.${finished ? " Replay finished." : ""}`;
  $("step-status").textContent = message;
  $("truth").hidden = !state.revealed;
  $("reveal").textContent = state.revealed
    ? "Hide true labels"
    : "Reveal true labels";
  const covered = snap.qualities.includes(row.truth_quality);
  $("truth").textContent =
    `True labels: ${row.truth_bits.join(" ")}. True quality ${fraction(row.truth_quality)} is ${covered ? "inside" : "outside"} the exact set at this step. This reveal does not affect acquisition.`;
  $("world-table").innerHTML = Array.from(
    { length: 16 },
    (_, i) =>
      `<tr><td>${i.toString(2).padStart(4, "0")}</td><td>${fraction(i.toString(2).replaceAll("0", "").length / 4)}</td><td>${snap.mask & (1 << i) ? "Yes" : "No"}</td></tr>`,
  ).join("");
  if (announce) $("live-status").textContent = message;
}
function averageCurve(policy) {
  const families = Object.values(summary.regimes);
  return families[0][policy].cost_curve.map((v, i) => ({
    cost: v.cost,
    loss:
      families.reduce((s, r) => s + r[policy].cost_curve[i].mean_loss, 0) /
      families.length,
  }));
}
function chart(proposal, control) {
  const x = (v) => (v / 256) * 500,
    y = (v) => 220 - v * 220;
  const path = (values) =>
    values
      .map(
        (v, i) =>
          `${i ? "H " + x(v.cost) + " V" : "M " + x(v.cost)} ${y(v.loss)}`,
      )
      .join(" ");
  return `<div class="cost-plot"><div class="plot-y" aria-hidden="true">${[1, 0.75, 0.5, 0.25, 0].map((v) => `<span>${v}</span>`).join("")}</div><svg class="plot-canvas" viewBox="0 0 500 220" preserveAspectRatio="none" role="img" aria-labelledby="curve-title curve-desc"><title id="curve-title">Equal-cost mean loss curve, 0 to 1 vertically, 0 to 256 cost horizontally</title><desc id="curve-desc">The adjacent table gives every plotted value for the proposal and strongest control. Lower loss means a narrower confidence-set hull, with empty sets assigned loss one.</desc>${[0, 0.25, 0.5, 0.75, 1].map((v) => `<path class="axis" d="M0 ${y(v)}H500"/>`).join("")}<path class="control" d="${path(control)}"/><path class="proposal" d="${path(proposal)}"/></svg><div class="plot-x" aria-hidden="true">${[0, 64, 128, 192, 256].map((v) => `<span>${v}</span>`).join("")}</div><p class="plot-label small">Purchased observation cost</p></div>`;
}
function renderSummary() {
  if (!summary) return;
  const p = summary.primary,
    best = p.strongest_controls[0],
    means = summary.aggregate_mean_loss;
  $("finding-status").textContent = p.target_met
    ? "Frozen target met"
    : "Frozen target missed";
  $("gain").textContent =
    `${p.gain >= 0 ? "+" : ""}${(100 * p.gain).toFixed(2)} pp`;
  $("gain-ci").textContent =
    `Paired 95% interval: ${(100 * summary.bootstrap_interval95[0]).toFixed(2)} to ${(100 * summary.bootstrap_interval95[1]).toFixed(2)} pp`;
  $("finding-copy").textContent =
    `Exact gain / cost has mean loss ${decimal(means[POLICIES[0]])}; the strongest control, ${NAMES[best].toLowerCase()}, has ${decimal(means[best])}. The frozen target requires at least 5 pp plus uncertainty and coverage gates.`;
  const proposal = averageCurve(POLICIES[0]),
    control = averageCurve(best);
  $("cost-chart").innerHTML = chart(proposal, control);
  $("curve-control").innerHTML =
    `<i class="legend-line control"></i>${escapeHTML(NAMES[best])}`;
  $("curve-table-control").textContent = NAMES[best];
  $("curve-table").innerHTML = proposal
    .map(
      (v, i) =>
        `<tr><td>${v.cost}</td><td>${decimal(v.loss)}</td><td>${decimal(control[i].loss)}</td></tr>`,
    )
    .join("");
  $("method-bars").innerHTML = POLICIES.map(
    (method, i) =>
      `<div class="rank-row${i === 0 ? " proposed" : ""}"><span>${escapeHTML(NAMES[method])}</span><span class="bar" aria-hidden="true"><span style="transform:scaleX(${means[method]})"></span></span><strong>${decimal(means[method])}</strong></div>`,
  ).join("");
  $("regime-table").innerHTML = Object.entries(summary.regimes)
    .map(([name, methods]) => {
      const m = methods[POLICIES[0]];
      return `<tr><th scope="row">${name.replaceAll("-", " · ")}</th><td>${decimal(m.mean_loss)}</td><td>${decimal(methods[best].mean_loss)}</td><td>${m.noncoverage} / 128</td><td>${percent(m.noncoverage_upper95)}</td><td>${m.empty_sets} / 128</td></tr>`;
    })
    .join("");
  $("coverage-note").textContent =
    `The proposal’s finite-simulation coverage gate ${p.coverage_gate ? "passes" : "fails"}: every regime must have a one-sided 95% exact-set noncoverage upper bound at most 12.5%. This gate is not a new theoretical coverage guarantee.`;
  $("work-table").innerHTML = POLICIES.map((method) => {
    const ms = Object.values(summary.regimes).map((r) => r[method]);
    const sum = (k) => ms.reduce((s, r) => s + r[k], 0);
    return `<tr><th scope="row">${NAMES[method]}</th><td>${decimal(means[method])}</td><td>${sum("noncoverage")} / 1024</td><td>${sum("empty_sets")} / 1024</td><td>${integer(sum("blocks"))}</td><td>${integer(sum("zero_transfers"))}</td><td>${integer(sum("precision_actions"))}</td><td>${sum("selector_seconds").toFixed(2)}</td></tr>`;
  }).join("");
}
async function fetchJSON(path) {
  const response = await fetch(path, { cache: "no-cache" });
  if (!response.ok)
    throw new Error(
      `Saved ${path.includes("summary") ? "summary" : "replay"} data returned HTTP ${response.status}.`,
    );
  return response.json();
}
async function loadData() {
  if (loading) return loading;
  loading = (async () => {
    $("data-error").hidden = true;
    try {
      const [s, r] = await Promise.all([
        fetchJSON("data/summary.json"),
        fetchJSON("data/replays.json"),
      ]);
      if (s.independent_validation.result !== "pass" || r.length !== 112)
        throw new Error("Saved evidence inventory is incomplete.");
      summary = s;
      replays = r;
      renderSummary();
      renderReplay(false);
    } catch (error) {
      $("data-error-copy").textContent =
        `${error.message} The authored mechanism above remains available. Retry the saved data to load the study.`;
      $("data-error").hidden = false;
      $("step-status").textContent =
        "Saved study data is unavailable. Use Retry saved data.";
    } finally {
      loading = null;
    }
  })();
  return loading;
}
function renderExercise() {
  const s = exercise.snapshot();
  updateWorlds("exercise", s.mask, s.qualities);
  $("exercise-spent").textContent = `${s.spent} / 64 spent`;
  $("exercise-loss").textContent =
    `Loss ${decimal(s.loss)} · raw width ${decimal(s.width)}`;
  $("exercise-log").innerHTML = exercise.events
    .map(
      (e) =>
        `<li>Decision ${e.arm + 1}: ${e.positives}+ / ${4 - e.positives}−, transfer ${e.grid}/32, cost ${e.cost}.</li>`,
    )
    .join("");
  const arm = Number(
    document.querySelector("input[name=exercise-arm]:checked").value,
  );
  const affordable = s.spent + 4 * [1, 2, 4, 8][arm] <= 64;
  $("exercise-buy").disabled = !affordable;
  if (!affordable)
    $("exercise-status").textContent =
      `This decision’s four-draw block exceeds the remaining ${64 - s.spent} units. Choose an affordable decision or reset.`;
  if (s.common >= 10) $("exercise-transfer").value = "0";
}
function fontState() {
  document.documentElement.classList.toggle(
    "large-type",
    parseFloat(
      getComputedStyle(document.documentElement).getPropertyValue(
        "--font-scale",
      ),
    ) > 1.4,
  );
}
function downloadSetting() {
  const row = currentRow();
  if (!row) {
    $("step-status").textContent =
      "Load saved data before downloading this setting.";
    return;
  }
  const snapshot = currentSnapshot(row),
    payload = {
      study_sha256: summary.study_sha256,
      regime: row.regime,
      replicate: row.replicate,
      method: row.policy,
      step: state.step,
      revealed: state.revealed,
      observation_cost: snapshot.spent,
      retained_mask: snapshot.mask,
      quality_values: snapshot.qualities,
      primary_loss: snapshot.loss,
    };
  const href = URL.createObjectURL(
    new Blob([JSON.stringify(payload, null, 2) + "\n"], {
      type: "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = href;
  a.download = "evidence-ledger-setting.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(href), 1000);
}
document.addEventListener("click", (event) => {
  const id = event.target.closest("button")?.id;
  if (!id) return;
  if (id === "hero-next") {
    if (hero.events.length === 2) hero = new AuthoredLedger();
    else hero.buy(0, 16, 0);
    heroRender(true);
  } else if (id === "hero-reset") {
    hero = new AuthoredLedger();
    heroRender();
  } else if (id === "retry") loadData();
  else if (id === "show-strongest") {
    if (!summary) {
      loadData();
      return;
    }
    stop();
    state.method = summary.primary.strongest_controls[0];
    state.step = 0;
    state.revealed = false;
    document.querySelector(
      `input[name="method"][value="${state.method}"]`,
    ).checked = true;
    renderReplay();
  } else if (id === "exercise-reset") {
    exercise = new AuthoredLedger();
    $("exercise-status").textContent =
      "No blocks purchased. All sixteen worlds remain.";
    renderExercise();
  } else if (id === "exercise-buy") {
    try {
      const arm = Number(
        document.querySelector("input[name=exercise-arm]:checked").value,
      );
      const grid = Number($("exercise-transfer").value),
        positives = Number($("exercise-positive").value);
      const snap = exercise.buy(arm, grid, positives);
      $("exercise-status").textContent =
        `Authored block purchased: ${snap.spent} of 64 cost used, ${snap.mask.toString(2).replaceAll("0", "").length} worlds retained.`;
      renderExercise();
    } catch (error) {
      $("exercise-status").textContent = error.message;
    }
  } else if (id === "download-setting") downloadSetting();
  else if (id === "clear-search") {
    $("case-search").value = "";
    renderReplay(false);
    $("case-search").focus();
  } else if (id === "reveal") {
    state.revealed = !state.revealed;
    renderReplay(false);
  } else if (id === "case-0" || id === "case-1") {
    stop();
    state.replicate = Number(id.at(-1));
    state.step = 0;
    state.revealed = false;
    renderReplay();
  } else if (["play", "pause", "previous", "next", "reset"].includes(id)) {
    const row = currentRow();
    if (!row) {
      loadData();
      return;
    }
    if (id === "pause") stop();
    else if (id === "play") {
      stop();
      timer = setInterval(
        () => {
          const active = currentRow();
          if (!active || state.step >= active.events.length) {
            stop();
            renderReplay(false);
            return;
          }
          state.step++;
          if (state.step === active.events.length) stop();
          renderReplay(state.step === active.events.length);
        },
        reduced() ? 600 : 1000,
      );
    } else {
      stop();
      if (id === "reset") state.revealed = false;
      state.step =
        id === "reset"
          ? 0
          : Math.max(
              0,
              Math.min(
                row.events.length,
                state.step + (id === "next" ? 1 : -1),
              ),
            );
    }
    renderReplay(id !== "play");
    if (id === "play")
      $("live-status").textContent =
        "Saved replay started. Use Pause to inspect any step.";
  }
});
document.addEventListener("change", (event) => {
  const el = event.target;
  if (["scale", "alignment", "dependence", "method"].includes(el.name)) {
    stop();
    state[el.name] = el.value;
    state.step = 0;
    state.revealed = false;
    renderReplay();
  }
  if (el.name === "exercise-arm") renderExercise();
});
document.addEventListener("input", (event) => {
  if (event.target.id === "step") {
    stop();
    state.step = Number(event.target.value);
    renderReplay();
  } else if (event.target.id === "case-search") renderReplay(false);
  else if (event.target.id === "exercise-positive")
    $("exercise-count").textContent = `${event.target.value} / 4`;
});
document.addEventListener("ui-font-scale", fontState);
document.addEventListener("ui-content-restored", () => {
  heroRender();
  renderSummary();
  renderReplay(false);
  renderExercise();
  fontState();
});
document.addEventListener("visibilitychange", () => {
  if (document.hidden) {
    stop();
    renderReplay(false);
  }
});
fontState();
heroRender();
renderExercise();
loadData();
