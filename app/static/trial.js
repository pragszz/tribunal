// Keeps a running trial up to date. Only the parts that changed are replaced,
// so that a speech does not move while someone is reading it.
const WAIT = 1500;

async function update() {
  try {
    const response = await fetch(location.href, { cache: "no-store" });
    if (!response.ok) {
      location.reload();
      return;
    }
    const page = new DOMParser().parseFromString(await response.text(), "text/html");
    if (page.getElementById("status").dataset.status !== "running") {
      location.reload();
      return;
    }
    for (const fresh of page.querySelectorAll("[data-live]")) {
      const shown = document.getElementById(fresh.id);
      if (shown.innerHTML !== fresh.innerHTML) shown.innerHTML = fresh.innerHTML;
    }
  } catch {
    // The server cannot be reached. The next attempt may work.
  }
  setTimeout(update, WAIT);
}

setTimeout(update, WAIT);
