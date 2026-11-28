function pagePreference(key, value) {
  try {
    if (value === undefined) return localStorage.getItem(key);
    localStorage.setItem(key, value);
  } catch {
    // Browser preferences are optional for editing and text size.
  }
  return null;
}
const savedScale = Number(pagePreference("ui-font-scale") || 1);
let fs = Number.isFinite(savedScale)
  ? Math.max(0.8, Math.min(2.5, savedScale))
  : 1;
document.documentElement.style.setProperty("--font-scale", fs);
document.getElementById("size-label").textContent = Math.round(fs * 100) + "%";

function adjSize(d) {
  if (!Number.isFinite(d)) return;
  fs = Math.max(0.8, Math.min(2.5, +(fs + d).toFixed(1)));
  document.documentElement.style.setProperty("--font-scale", fs);
  document.getElementById("size-label").textContent =
    Math.round(fs * 100) + "%";
  pagePreference("ui-font-scale", String(fs));
  document.dispatchEvent(new Event("ui-font-scale"));
}

(function () {
  const el = document.getElementById("ui-toolbar");
  let dragging = false,
    startX,
    startY,
    elX,
    elY;
  const M = 16;
  let saved;
  try {
    saved = JSON.parse(pagePreference("ui-toolbar-pos") || "null");
  } catch {}
  if (
    saved &&
    typeof saved === "object" &&
    !Array.isArray(saved) &&
    ["top", "bottom", "left", "right"].every(
      (key) =>
        saved[key] === null ||
        (typeof saved[key] === "number" &&
          Number.isFinite(saved[key]) &&
          saved[key] >= 0 &&
          saved[key] <= 32),
    ) &&
    (saved.top === null) !== (saved.bottom === null) &&
    (saved.left === null) !== (saved.right === null)
  ) {
    applyPos(
      Object.fromEntries(
        Object.entries(saved).map(([key, value]) => [
          key,
          value === null ? null : Math.min(M, value),
        ]),
      ),
    );
  }
  function applyPos(p) {
    el.style.transition = "none";
    el.style.top = p.top != null ? p.top + "px" : "auto";
    el.style.bottom = p.bottom != null ? p.bottom + "px" : "auto";
    el.style.left = p.left != null ? p.left + "px" : "auto";
    el.style.right = p.right != null ? p.right + "px" : "auto";
    void el.offsetHeight;
    el.style.transition = "";
  }
  function snapToCorner() {
    const r = el.getBoundingClientRect();
    const cx = r.left + r.width / 2,
      cy = r.top + r.height / 2;
    const pos = {};
    if (cy < innerHeight / 2) {
      pos.top = M;
      pos.bottom = null;
    } else {
      pos.bottom = M;
      pos.top = null;
    }
    if (cx < innerWidth / 2) {
      pos.left = M;
      pos.right = null;
    } else {
      pos.right = M;
      pos.left = null;
    }
    el.style.transition =
      "top 0.3s cubic-bezier(0.25,0.46,0.45,0.94), right 0.3s cubic-bezier(0.25,0.46,0.45,0.94), bottom 0.3s cubic-bezier(0.25,0.46,0.45,0.94), left 0.3s cubic-bezier(0.25,0.46,0.45,0.94)";
    applyPos(pos);
    pagePreference("ui-toolbar-pos", JSON.stringify(pos));
  }
  el.addEventListener("pointerdown", function (e) {
    if (e.target.closest("button")) return;
    dragging = true;
    el.style.cursor = "grabbing";
    el.style.transition = "none";
    const r = el.getBoundingClientRect();
    startX = e.clientX;
    startY = e.clientY;
    elX = r.left;
    elY = r.top;
    el.setPointerCapture(e.pointerId);
  });
  window.addEventListener("pointermove", function (e) {
    if (!dragging) return;
    el.style.top = elY + e.clientY - startY + "px";
    el.style.bottom = "auto";
    el.style.left = elX + e.clientX - startX + "px";
    el.style.right = "auto";
  });
  window.addEventListener("pointerup", function () {
    if (!dragging) return;
    dragging = false;
    el.style.cursor = "grab";
    snapToCorner();
  });
})();

let isEditing = false,
  editSnapshot = "",
  editStylesSnapshot = "",
  editControls = [],
  lastFocusedBlock = null;

function restoreEditControls(disable = false) {
  for (const state of editControls) {
    const control = document.getElementById(state.id);
    if (!control) continue;
    control.value = state.value;
    if (state.checked !== undefined) control.checked = state.checked;
    control.disabled = disable || state.disabled;
  }
}

function openEditor() {
  if (isEditing) {
    cancelEdits();
    return;
  }
  isEditing = true;
  const content = document.getElementById("ui-content");
  editSnapshot = content.innerHTML;
  editStylesSnapshot = document.getElementById("ui-page-styles").textContent;
  editControls = [...content.querySelectorAll("input, select, textarea")].map(
    (control) => ({
      id: control.id,
      value: control.value,
      checked: control.checked,
      disabled: control.disabled,
    }),
  );
  restoreEditControls(true);
  content.contentEditable = "true";
  content.style.outline = "2px dashed rgba(166,227,161,0.3)";
  content.style.outlineOffset = "-2px";
  document.getElementById("ui-edit-bar").style.display = "flex";
  document.getElementById("edit-btn").style.background =
    "rgba(166,227,161,0.2)";
  content.addEventListener("click", trackFocusedBlock);
}

function trackFocusedBlock(e) {
  lastFocusedBlock = e.target.closest(
    "div,section,article,li,tr,p,h1,h2,h3,h4,h5,h6",
  );
}

function saveEdits() {
  restoreEditControls();
  const content = document.getElementById("ui-content");
  content.contentEditable = "false";
  content.style.outline = "";
  content.style.outlineOffset = "";
  content.removeEventListener("click", trackFocusedBlock);
  document.getElementById("ui-edit-bar").style.display = "none";
  document.getElementById("edit-btn").style.background = "transparent";
  editSnapshot = "";
  isEditing = false;
  document.dispatchEvent(new Event("ui-content-restored"));
  document.getElementById("edit-btn").focus({ preventScroll: true });
}

function cancelEdits() {
  const content = document.getElementById("ui-content");
  content.innerHTML = editSnapshot;
  document.getElementById("ui-page-styles").textContent = editStylesSnapshot;
  restoreEditControls();
  content.contentEditable = "false";
  content.style.outline = "";
  content.style.outlineOffset = "";
  content.removeEventListener("click", trackFocusedBlock);
  document.getElementById("ui-edit-bar").style.display = "none";
  document.getElementById("edit-btn").style.background = "transparent";
  isEditing = false;
  document.dispatchEvent(new Event("ui-content-restored"));
  document.getElementById("edit-btn").focus({ preventScroll: true });
}

function downloadEdits() {
  const content = document.getElementById("ui-content");
  const styleEl = document.getElementById("ui-page-styles");
  const html =
    '<!DOCTYPE html>\n<html lang="en">\n<head>\n<meta charset="UTF-8">\n<meta name="viewport" content="width=device-width,initial-scale=1">\n<title>' +
    document.title +
    '</title>\n<style id="ui-page-styles">\n' +
    (styleEl ? styleEl.textContent : "") +
    "\n</style>\n</head>\n<body>\n" +
    content.innerHTML +
    "\n</body>\n</html>";
  const blob = new Blob([html], { type: "text/html" });
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download =
    (document.title || "page").replace(/[^a-z0-9-]/gi, "-").toLowerCase() +
    ".html";
  a.click();
  URL.revokeObjectURL(url);
}

function togglePanel(id) {
  const panel = document.getElementById(id);
  const visible = panel.style.display !== "none";
  document
    .querySelectorAll('#ui-edit-bar [id$="-panel"]')
    .forEach((p) => (p.style.display = "none"));
  if (!visible)
    panel.style.display =
      id === "badge-panel" || id === "border-panel" ? "flex" : "grid";
}
document.addEventListener("click", (e) => {
  if (
    !e.target.closest('[id$="-panel"]') &&
    !e.target.closest('[onclick*="togglePanel"]')
  )
    document
      .querySelectorAll('#ui-edit-bar [id$="-panel"]')
      .forEach((p) => (p.style.display = "none"));
});

function applyColor(hex) {
  document.execCommand("foreColor", false, hex);
  togglePanel("text-color-panel");
}
function applyBgColor(hex) {
  document.execCommand("hiliteColor", false, hex);
  togglePanel("bg-color-panel");
}
function applyFont(family) {
  document.execCommand("fontName", false, family);
}
function applyHeading(tag) {
  document.execCommand("formatBlock", false, "<" + tag + ">");
}

function insertLink() {
  const url = prompt("Enter URL:");
  if (url) document.execCommand("createLink", false, url);
}

function cycleTextTransform() {
  const sel = window.getSelection();
  if (!sel.rangeCount || sel.isCollapsed) return;
  const text = sel.toString();
  let transformed;
  if (text === text.toLowerCase()) transformed = text.toUpperCase();
  else if (text === text.toUpperCase())
    transformed = text.charAt(0).toUpperCase() + text.slice(1).toLowerCase();
  else transformed = text.toLowerCase();
  document.execCommand("insertText", false, transformed);
}

function changeFontSize(delta) {
  const sel = window.getSelection();
  if (!sel.rangeCount || sel.isCollapsed) return;
  try {
    const range = sel.getRangeAt(0);
    const span = document.createElement("span");
    const parent = sel.anchorNode.parentElement;
    const current = parseFloat(getComputedStyle(parent).fontSize) || 16;
    span.style.fontSize = Math.max(8, Math.min(120, current + delta)) + "px";
    range.surroundContents(span);
  } catch (e) {
    // Fallback for cross-element selections: use execCommand fontSize
    const size = delta > 0 ? "5" : "2";
    document.execCommand("fontSize", false, size);
  }
}

function insertBadge(text, color) {
  const html =
    '<span style="display:inline-block;font-size:calc(14px * var(--font-scale));font-weight:600;text-transform:uppercase;letter-spacing:0.08em;padding:2px 8px;border-radius:100px;background:' +
    color +
    ';color:#FFFFFF;">' +
    text +
    "</span>&nbsp;";
  document.execCommand("insertHTML", false, html);
  togglePanel("badge-panel");
}

function duplicateBlock() {
  const block =
    lastFocusedBlock || document.getSelection()?.anchorNode?.parentElement;
  if (block && block.closest("#ui-content")) {
    const clone = block.cloneNode(true);
    block.parentNode.insertBefore(clone, block.nextSibling);
  }
}

let deletedBlock = null;
function deleteBlock() {
  const block =
    lastFocusedBlock || document.getSelection()?.anchorNode?.parentElement;
  if (
    block &&
    block.closest("#ui-content") &&
    block !== document.getElementById("ui-content")
  ) {
    deletedBlock = {
      el: block.cloneNode(true),
      parent: block.parentNode,
      next: block.nextSibling,
    };
    block.remove();
  }
}

let borderTarget = null;
document.getElementById("ui-content")?.addEventListener("click", function (e) {
  if (isEditing)
    borderTarget = e.target.closest(
      "div,section,article,span,p,h1,h2,h3,h4,h5,h6,table,li",
    );
});
function adjustBorder(prop, value) {
  const el = borderTarget || lastFocusedBlock;
  if (!el) return;
  if (prop === "width")
    el.style.border = value + "px solid " + (el.style.borderColor || "#D1D5DB");
  if (prop === "radius") el.style.borderRadius = value + "px";
  if (prop === "color") el.style.borderColor = value;
}

let editorTab = "content",
  editorContentCache = "",
  editorStylesCache = "";

function openSourceEditor() {
  const content = document.getElementById("ui-content");
  const styleEl = document.getElementById("ui-page-styles");
  editorContentCache = content.innerHTML;
  editorStylesCache = styleEl ? styleEl.textContent : "";
  editorTab = "content";
  document.getElementById("editor-area").value = editorContentCache;
  updateEditorTabs();
  updateLineNumbers();
  const modal = document.getElementById("ui-editor-modal");
  modal.style.display = "block";
  modal.showModal();
  document.getElementById("editor-area").focus();
}
function closeSourceEditor() {
  const modal = document.getElementById("ui-editor-modal");
  modal.close();
  modal.style.display = "none";
}
function switchEditorTab(tab) {
  const area = document.getElementById("editor-area");
  if (editorTab === "content") editorContentCache = area.value;
  else editorStylesCache = area.value;
  editorTab = tab;
  area.value = tab === "content" ? editorContentCache : editorStylesCache;
  updateEditorTabs();
  updateLineNumbers();
}
function updateEditorTabs() {
  document
    .getElementById("tab-content")
    .setAttribute("aria-pressed", String(editorTab === "content"));
  document
    .getElementById("tab-styles")
    .setAttribute("aria-pressed", String(editorTab === "styles"));
  document.getElementById("tab-content").style.background =
    editorTab === "content" ? "rgba(255,255,255,0.1)" : "transparent";
  document.getElementById("tab-content").style.color =
    editorTab === "content" ? "#CDD6F4" : "#AEB8CE";
  document.getElementById("tab-styles").style.background =
    editorTab === "styles" ? "rgba(255,255,255,0.1)" : "transparent";
  document.getElementById("tab-styles").style.color =
    editorTab === "styles" ? "#CDD6F4" : "#AEB8CE";
}
function updateLineNumbers() {
  const area = document.getElementById("editor-area");
  document.getElementById("editor-lines").innerHTML = Array.from(
    { length: area.value.split("\n").length },
    (_, i) => i + 1,
  ).join("<br>");
}
function saveSource() {
  const area = document.getElementById("editor-area");
  if (editorTab === "content") editorContentCache = area.value;
  else editorStylesCache = area.value;
  document.getElementById("ui-content").innerHTML = editorContentCache;
  const styleEl = document.getElementById("ui-page-styles");
  if (styleEl) styleEl.textContent = editorStylesCache;
  restoreEditControls(isEditing);
  closeSourceEditor();
}
document
  .getElementById("editor-area")
  .addEventListener("keydown", function (e) {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      saveSource();
      return;
    }
    if (e.key === "Tab" && !e.shiftKey) {
      e.preventDefault();
      const s = this.selectionStart;
      this.value =
        this.value.substring(0, s) +
        "  " +
        this.value.substring(this.selectionEnd);
      this.selectionStart = this.selectionEnd = s + 2;
      updateLineNumbers();
    }
  });
document
  .getElementById("editor-area")
  .addEventListener("input", updateLineNumbers);
document.getElementById("editor-area").addEventListener("scroll", function () {
  document.getElementById("editor-lines").scrollTop = this.scrollTop;
});

document.addEventListener("keydown", (e) => {
  if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "e") {
    e.preventDefault();
    openEditor();
  }
  if ((e.ctrlKey || e.metaKey) && e.key === "0") {
    e.preventDefault();
    fs = 1;
    adjSize(0);
  }
  if (e.key === "Escape") {
    if (document.getElementById("ui-editor-modal").style.display !== "none")
      closeSourceEditor();
    else if (isEditing) cancelEdits();
  }
});
document.querySelectorAll("pre[data-copy]").forEach((pre) => {
  const copy = document.createElement("button");
  copy.textContent = "Copy";
  copy.addEventListener("click", async () => {
    await navigator.clipboard.writeText(
      pre.querySelector("code")?.textContent || pre.textContent,
    );
    copy.textContent = "Copied";
    setTimeout(() => {
      copy.textContent = "Copy";
    }, 1500);
  });
  pre.before(copy);
});
