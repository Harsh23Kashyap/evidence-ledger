import { test } from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import vm from "node:vm";

const source = readFileSync(
  new URL("../website/page-tools.js", import.meta.url),
  "utf8",
);

function boot(storage, getterDenied = false) {
  const styles = {},
    nodes = new Map(),
    events = [];
  const node = (id) => {
    if (!nodes.has(id))
      nodes.set(id, {
        style: {},
        textContent: "",
        addEventListener() {},
        setAttribute() {},
        querySelectorAll() {
          return [];
        },
      });
    return nodes.get(id);
  };
  const context = {
    document: {
      documentElement: {
        style: {
          setProperty(key, value) {
            styles[key] = value;
          },
        },
      },
      getElementById: node,
      querySelectorAll() {
        return [];
      },
      addEventListener() {},
      dispatchEvent(event) {
        events.push(event.type);
      },
    },
    addEventListener() {},
    innerWidth: 1280,
    innerHeight: 720,
    Event: class {
      constructor(type) {
        this.type = type;
      }
    },
    setTimeout,
    clearTimeout,
  };
  if (getterDenied)
    Object.defineProperty(context, "localStorage", {
      get() {
        throw new Error("Authored denial");
      },
    });
  else context.localStorage = storage;
  context.window = context;
  vm.createContext(context);
  vm.runInContext(source, context);
  return { context, styles, node, events };
}

test("actual utility initializes and changes text size when storage access or writes throw", () => {
  for (const getterDenied of [false, true]) {
    const view = boot(
      {
        getItem() {
          throw new Error("Authored read denial");
        },
        setItem() {
          throw new Error("Authored write denial");
        },
      },
      getterDenied,
    );
    assert.equal(view.node("size-label").textContent, "100%");
    view.context.adjSize(0.1);
    assert.equal(view.styles["--font-scale"], 1.1);
    assert.deepEqual(view.events, ["ui-font-scale"]);
  }
});

test("actual utility rejects malformed numbers, JSON and extreme stored positions", () => {
  for (const position of [
    "{broken JSON",
    JSON.stringify({ top: 1e100, bottom: null, left: null, right: 16 }),
    JSON.stringify({ top: true, bottom: null, left: null, right: 16 }),
  ]) {
    const view = boot({
      getItem(key) {
        return key === "ui-font-scale" ? "not-a-number" : position;
      },
      setItem() {},
    });
    assert.equal(view.styles["--font-scale"], 1);
    assert.equal(view.node("size-label").textContent, "100%");
    assert.equal(view.node("ui-toolbar").style.top, undefined);
  }
});

test("actual utility clamps scale and restores only a valid bounded corner", () => {
  const position = JSON.stringify({
    top: null,
    bottom: 16,
    left: null,
    right: 16,
  });
  const high = boot({
    getItem(key) {
      return key === "ui-font-scale" ? "999" : position;
    },
    setItem() {},
  });
  assert.equal(high.styles["--font-scale"], 2.5);
  assert.equal(high.node("ui-toolbar").style.right, "16px");
  assert.equal(high.node("ui-toolbar").style.left, "auto");
  const low = boot({
    getItem(key) {
      return key === "ui-font-scale" ? "-999" : null;
    },
    setItem() {},
  });
  assert.equal(low.styles["--font-scale"], 0.8);
  low.context.adjSize(-0.1);
  assert.equal(low.styles["--font-scale"], 0.8);
});
