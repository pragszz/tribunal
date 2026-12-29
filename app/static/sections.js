// Shows 1 section of a page at a time. The address says which one, so the back
// button works. Without this script, every section is shown on 1 long page.
document.documentElement.classList.add("js");

function mark(open, single) {
  for (const link of document.querySelectorAll("[data-nav] a")) {
    const id = link.hash.slice(1);
    if (id === open.id || (single && id === single.id)) link.setAttribute("aria-current", "true");
    else link.removeAttribute("aria-current");
  }
  // On a phone the tabs do not all fit, so bring the current one into view.
  const tab = document.querySelector(".tabs [aria-current]");
  if (tab) tab.closest("ol").scrollLeft = tab.offsetLeft - 40;
}

function show(moved) {
  const main = document.querySelector("main");
  const name = location.hash.slice(1) || main.dataset.open;
  const target = name && document.getElementById(name);
  const panels = [...document.querySelectorAll("[data-section]")];
  const open = target?.closest("[data-section]") || panels[0];
  if (!open) return;
  for (const panel of panels) panel.classList.toggle("open", panel === open);
  document.body.dataset.at = open.id;

  // The arguments show 1 speech at a time.
  const speeches = [...open.querySelectorAll("[data-single]")];
  const single = target?.closest("[data-single]") || speeches[0];
  for (const speech of speeches) speech.classList.toggle("open", speech === single);
  mark(open, single);

  if (!moved) return;
  if (target && target !== open && target !== single) {
    target.scrollIntoView();
    if (target.matches("input, textarea")) target.focus();
    return;
  }
  const top = document.querySelector("[data-top]");
  if (top?.offsetParent) top.scrollIntoView();
  else scrollTo(0, 0);
  const heading = (single || open).querySelector("h1, h2, h3");
  heading.tabIndex = -1;
  heading.focus({ preventScroll: true });
}

document.addEventListener("DOMContentLoaded", () => show(false));
addEventListener("hashchange", () => show(true));
document.addEventListener("trial-updated", () => {
  const open = document.querySelector("[data-section].open");
  if (open) mark(open, open.querySelector("[data-single].open"));
});
