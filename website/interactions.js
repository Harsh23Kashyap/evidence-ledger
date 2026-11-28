function attachCopyButtons() {
  document.querySelectorAll("#ui-content pre").forEach((pre) => {
    if (pre.parentElement.classList.contains("code-wrapper")) return;
    const wrapper = document.createElement("div");
    wrapper.className = "code-wrapper";
    pre.before(wrapper);
    const button = document.createElement("button");
    button.className = "copy-btn";
    button.type = "button";
    button.textContent = "Copy audit commands";
    wrapper.append(button, pre);
  });
}
document.addEventListener("click", async (event) => {
  const button = event.target.closest(".copy-btn");
  if (!button) return;
  const pre = button.closest(".code-wrapper").querySelector("pre");
  try {
    await navigator.clipboard.writeText(pre.textContent);
    button.textContent = "Commands copied";
    setTimeout(() => {
      button.textContent = "Copy audit commands";
    }, 2000);
  } catch {
    button.textContent = "Select and copy the commands below";
  }
});

if (matchMedia("(pointer:fine)").matches) {
  const dot = document.createElement("div"),
    ring = document.createElement("div");
  dot.className = "cur-dot";
  ring.className = "cur-ring";
  dot.setAttribute("aria-hidden", "true");
  ring.setAttribute("aria-hidden", "true");
  document.body.append(dot, ring);
  let targetX = 0,
    targetY = 0,
    ringX = 0,
    ringY = 0,
    frame = 0,
    idle;
  const noLag = matchMedia("(prefers-reduced-motion:reduce)");
  function placeRing() {
    ringX += (targetX - ringX) * 0.25;
    ringY += (targetY - ringY) * 0.25;
    ring.style.transform = `translate(${ringX}px,${ringY}px) translate(-50%,-50%)`;
    frame =
      Math.abs(targetX - ringX) + Math.abs(targetY - ringY) > 0.2
        ? requestAnimationFrame(placeRing)
        : 0;
  }
  document.addEventListener(
    "pointermove",
    (event) => {
      if (event.pointerType !== "mouse") return;
      const inPage = event.target.closest("#ui-content");
      document.body.classList.toggle("cur-on", !!inPage);
      if (!inPage) return;
      document.body.classList.add("cursor-ready");
      targetX = event.clientX;
      targetY = event.clientY;
      dot.style.transform = `translate(${targetX}px,${targetY}px) translate(-50%,-50%)`;
      ring.classList.toggle(
        "hot",
        !!event.target.closest("a,button,input,select,summary"),
      );
      if (noLag.matches) {
        ringX = targetX;
        ringY = targetY;
        ring.style.transform = dot.style.transform;
      } else if (!frame) frame = requestAnimationFrame(placeRing);
      clearTimeout(idle);
      idle = setTimeout(() => document.body.classList.remove("cur-on"), 2500);
    },
    { passive: true },
  );
  document.addEventListener("pointerleave", () =>
    document.body.classList.remove("cur-on"),
  );
}
attachCopyButtons();
document.addEventListener("ui-content-restored", attachCopyButtons);
